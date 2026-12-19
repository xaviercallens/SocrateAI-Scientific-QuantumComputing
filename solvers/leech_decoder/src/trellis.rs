//! Minimal (Forney / Kschischang-Sorokine) bit-level trellis of a binary linear block code
//! and a generic Viterbi with a parity bit (used for the Leech sum-mod-8 constraint).
//! Deviation from the request (declared in the prereg): this is NOT Vardy-Be'ery.

use std::ops::Add;

/// Coordinate order found by seeded simulated annealing (search_trellis_order.py, seed 20261219): max 2^9 states.
pub const TRELLIS_ORDER: [usize; 24] = [9, 13, 14, 15, 0, 1, 3, 4, 19, 17, 23, 18, 22, 11, 20, 8, 6, 7, 12, 16, 2, 5, 21, 10];

#[derive(Clone, Copy, Debug)]
pub struct Edge {
    pub from: u16,
    pub to: u16,
    pub c: u8,
}

pub struct Trellis {
    pub states: Vec<Vec<u16>>, // masks at boundaries 0..=24
    pub edges: Vec<Vec<Edge>>, // per section
    /// Section t processes code coordinate `order[t]` (chosen to keep the state complexity low).
    pub order: [usize; 24],
}

fn start(r: u32) -> u32 {
    r.trailing_zeros()
}
fn end(r: u32) -> u32 {
    31 - r.leading_zeros()
}

/// Trellis-oriented generator matrix: distinct start positions and distinct end positions.
pub fn togm(rows: &[u32; 12]) -> [u32; 12] {
    let mut r = *rows;
    loop {
        let mut changed = false;
        for a in 0..12 {
            for b in 0..12 {
                if a != b && start(r[a]) == start(r[b]) {
                    r[b] ^= r[a];
                    changed = true;
                }
            }
        }
        if !changed {
            break;
        }
    }
    loop {
        let mut changed = false;
        for a in 0..12 {
            for b in (a + 1)..12 {
                if end(r[a]) == end(r[b]) {
                    let (lo, hi) = if start(r[a]) < start(r[b]) { (a, b) } else { (b, a) };
                    r[lo] ^= r[hi];
                    changed = true;
                }
            }
        }
        if !changed {
            break;
        }
    }
    r
}

impl Trellis {
    pub fn build(rows: &[u32; 12], order: &[usize; 24]) -> Self {
        let mut prow = [0u32; 12];
        for (k, r) in rows.iter().enumerate() {
            for t in 0..24 {
                if (r >> order[t]) & 1 == 1 {
                    prow[k] |= 1 << t;
                }
            }
        }
        let g = togm(&prow);
        let mut colmask = [0u16; 24];
        let mut starts_at = [None::<usize>; 24];
        let mut ends_at = [0u16; 24];
        for (k, r) in g.iter().enumerate() {
            for (t, cm) in colmask.iter_mut().enumerate() {
                if (r >> t) & 1 == 1 {
                    *cm |= 1 << k;
                }
            }
            let s = start(*r) as usize;
            assert!(starts_at[s].is_none());
            starts_at[s] = Some(k);
            ends_at[end(*r) as usize] |= 1 << k;
        }
        let mut states: Vec<Vec<u16>> = vec![vec![0u16]];
        let mut edges: Vec<Vec<Edge>> = Vec::new();
        for t in 0..24 {
            let mut next_masks: Vec<u16> = Vec::new();
            let mut raw: Vec<(u16, u16, u8)> = Vec::new(); // (from_idx, to_mask, c)
            for (fi, &mask) in states[t].iter().enumerate() {
                let choices: &[u16] = if starts_at[t].is_some() { &[0, 1] } else { &[0] };
                for &coef in choices {
                    let mut m2 = mask;
                    if let Some(k) = starts_at[t] {
                        m2 |= coef << k;
                    }
                    let c = ((m2 & colmask[t]).count_ones() & 1) as u8;
                    let m3 = m2 & !ends_at[t];
                    raw.push((fi as u16, m3, c));
                    next_masks.push(m3);
                }
            }
            next_masks.sort_unstable();
            next_masks.dedup();
            let es: Vec<Edge> = raw
                .iter()
                .map(|&(fi, m3, c)| Edge {
                    from: fi,
                    to: next_masks.binary_search(&m3).unwrap() as u16,
                    c,
                })
                .collect();
            edges.push(es);
            states.push(next_masks);
        }
        assert_eq!(states[24], vec![0u16]);
        Trellis { states, edges, order: *order }
    }

    pub fn max_states(&self) -> usize {
        self.states.iter().map(|s| s.len()).max().unwrap()
    }
    pub fn total_edges(&self) -> usize {
        self.edges.iter().map(|e| e.len()).sum()
    }
}

#[derive(Clone)]
pub struct Branch<T> {
    pub cost: [[[T; 2]; 2]; 24], // [section][c][b]
    pub x: [[[i32; 2]; 2]; 24],
}

#[derive(Clone, Copy)]
struct Node<T> {
    cost: T,
    edge: u16,
    b: u8,
    pp: u8,
}

pub struct Decoded<T> {
    pub cost: T,
    pub c: [u8; 24],
    pub b: [u8; 24],
    pub ops: u64,
}

/// Viterbi over (trellis state, parity of sum of b). Each branch evaluation = 1 add + 1 compare (2 ops).
pub fn viterbi<T: Copy + PartialOrd + Add<Output = T>>(
    tr: &Trellis,
    br: &Branch<T>,
    zero: T,
    inf: T,
    target: usize,
) -> Option<Decoded<T>> {
    let dummy = Node { cost: inf, edge: 0, b: 0, pp: 0 };
    let mut layers: Vec<Vec<[Node<T>; 2]>> = Vec::with_capacity(25);
    layers.push(vec![[Node { cost: zero, edge: 0, b: 0, pp: 0 }, dummy]]);
    let mut ops = 0u64;
    for t in 0..24 {
        let mut next = vec![[dummy; 2]; tr.states[t + 1].len()];
        for (ei, e) in tr.edges[t].iter().enumerate() {
            for p in 0..2usize {
                let prev = layers[t][e.from as usize][p];
                if !(prev.cost < inf) {
                    continue;
                }
                for b in 0..2usize {
                    let cst = prev.cost + br.cost[t][e.c as usize][b];
                    ops += 2;
                    let slot = &mut next[e.to as usize][p ^ b];
                    if cst < slot.cost {
                        *slot = Node { cost: cst, edge: ei as u16, b: b as u8, pp: p as u8 };
                    }
                }
            }
        }
        layers.push(next);
    }
    let fin = layers[24][0][target];
    if !(fin.cost < inf) {
        return None;
    }
    let mut c = [0u8; 24];
    let mut b = [0u8; 24];
    let mut si = 0usize;
    let mut p = target;
    for t in (0..24).rev() {
        let nd = layers[t + 1][si][p];
        let e = tr.edges[t][nd.edge as usize];
        c[t] = e.c;
        b[t] = nd.b;
        si = e.from as usize;
        p = nd.pp as usize;
    }
    debug_assert!(si == 0 && p == 0);
    Some(Decoded { cost: fin.cost, c, b, ops })
}
