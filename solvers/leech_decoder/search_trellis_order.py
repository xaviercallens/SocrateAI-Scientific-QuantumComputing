#!/usr/bin/env python3
"""Search a coordinate order of the extended Golay code with small trellis state complexity.
s_t = rank(G[:, t:]) + rank(G[:, :t]) - 12 ; state count = 2^{s_t}. Deterministic (seeded simulated annealing)."""
import json
import random

G_POLY = (1 << 0) | (1 << 2) | (1 << 4) | (1 << 5) | (1 << 6) | (1 << 10) | (1 << 11)


def rows():
    out = []
    for i in range(12):
        c = G_POLY << i
        c |= (bin(c).count("1") & 1) << 23
        out.append(c)
    return out


R = rows()


def rank_cols(order, lo, hi):
    mask = 0
    for p in order[lo:hi]:
        mask |= 1 << p
    vecs = [r & mask for r in R]
    rk = 0
    basis = []
    for v in vecs:
        for b in basis:
            v = min(v, v ^ b)
        if v:
            basis.append(v)
            rk += 1
    return rk


def profile(order):
    return [rank_cols(order, t, 24) + rank_cols(order, 0, t) - 12 for t in range(25)]


def score(order):
    p = profile(order)
    return (max(p), sum(1 << s for s in p))


def main():
    rng = random.Random(20261219)
    best = None
    for _restart in range(6):
        order = list(range(24))
        rng.shuffle(order)
        cur = score(order)
        temp = 3.0
        for _it in range(6000):
            i, j = rng.sample(range(24), 2)
            order[i], order[j] = order[j], order[i]
            new = score(order)
            d = (new[0] - cur[0]) * 100 + (new[1] - cur[1]) / 50.0
            if d <= 0 or rng.random() < pow(2.718281828, -d / temp):
                cur = new
            else:
                order[i], order[j] = order[j], order[i]
            temp = max(0.05, temp * 0.9993)
        if best is None or cur < best[0]:
            best = (cur, list(order))
    cur, order = best
    print(json.dumps({"order": order, "max_s": cur[0], "sum_states": cur[1], "profile": profile(order)}))


if __name__ == "__main__":
    main()
