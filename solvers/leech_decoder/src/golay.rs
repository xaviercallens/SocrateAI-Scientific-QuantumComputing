//! Extended binary Golay code [24,12,8]. Bit j of a `u32` is coordinate j.
//! Construction: cyclic [23,12,7] code with g(x)=x^11+x^10+x^6+x^5+x^4+x^2+1,
//! extended by an overall parity bit placed at coordinate 23.

use std::collections::HashSet;

pub const G_POLY: u32 = (1 << 0) | (1 << 2) | (1 << 4) | (1 << 5) | (1 << 6) | (1 << 10) | (1 << 11);

pub struct Golay {
    pub cw: Vec<u32>,
    pub rows: [u32; 12],
    set: HashSet<u32>,
}

fn extend(c23: u32) -> u32 {
    c23 | ((c23.count_ones() & 1) << 23)
}

impl Golay {
    pub fn standard() -> Self {
        let mut rows = [0u32; 12];
        for (i, r) in rows.iter_mut().enumerate() {
            *r = extend(G_POLY << i);
        }
        Self::from_rows(rows)
    }

    pub fn from_rows(rows: [u32; 12]) -> Self {
        let mut cw = Vec::with_capacity(4096);
        for m in 0..4096u32 {
            let mut c = 0u32;
            for (i, r) in rows.iter().enumerate() {
                if (m >> i) & 1 == 1 {
                    c ^= *r;
                }
            }
            cw.push(c);
        }
        let set = cw.iter().copied().collect();
        Golay { cw, rows, set }
    }

    /// Coordinate permutation: old coordinate j moves to position perm[j].
    pub fn permuted(&self, perm: &[usize; 24]) -> Self {
        let mut rows = [0u32; 12];
        for (k, r) in self.rows.iter().enumerate() {
            let mut nr = 0u32;
            for j in 0..24 {
                if (r >> j) & 1 == 1 {
                    nr |= 1 << perm[j];
                }
            }
            rows[k] = nr;
        }
        Self::from_rows(rows)
    }

    pub fn contains(&self, mask: u32) -> bool {
        self.set.contains(&mask)
    }

    pub fn weight_distribution(&self) -> [usize; 25] {
        let mut d = [0usize; 25];
        for c in &self.cw {
            d[c.count_ones() as usize] += 1;
        }
        d
    }

    pub fn octads(&self) -> Vec<u32> {
        self.cw.iter().copied().filter(|c| c.count_ones() == 8).collect()
    }
}
