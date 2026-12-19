#!/usr/bin/env python3
"""Q5-02b independent Leech decoder (exhaustive, vectorised numpy).

Independent of the Rust code in: language, Golay generator (reciprocal
polynomial, exponents {0,1,5,6,7,9,11}, coordinates reversed back), and
search strategy (full 4096-codeword enumeration, no trellis).
Reads a dump produced by `leech_decoder dump` and compares decoded vectors.
Usage: independent_decoder.py dump.txt
"""
import sys
import numpy as np

REC = [0, 1, 5, 6, 7, 9, 11]


def golay_rows():
    rows = []
    for i in range(12):
        v = 0
        for e in REC:
            v |= 1 << (e + i)
        # reverse the 23 cyclic coordinates -> original code; parity at 23
        r = 0
        for j in range(23):
            if (v >> j) & 1:
                r |= 1 << (22 - j)
        if bin(r).count("1") & 1:
            r |= 1 << 23
        rows.append(r)
    return rows


def codewords():
    rows = golay_rows()
    cw = np.zeros(4096, dtype=np.uint32)
    for m in range(4096):
        c = 0
        for i in range(12):
            if (m >> i) & 1:
                c ^= rows[i]
        cw[m] = c
    wts = np.bincount([bin(int(c)).count("1") for c in cw])
    assert list(wts[[0, 8, 12, 16, 24]]) == [1, 759, 2576, 759, 1], wts
    bits = ((cw[:, None] >> np.arange(24)) & 1).astype(bool)
    return bits


def best_in_class(y, res):
    """nearest integer x with x = res mod 4 per coordinate; returns (x, cost, alt_extra)."""
    k = np.round((y - res) / 4.0)
    x = res + 4 * k
    d = y - x
    c1 = d * d
    # second best: neighbour on the other side
    x2 = np.where(d >= 0, x + 4, x - 4)
    c2 = (y - x2) ** 2
    return x, c1, c2 - c1, x2


def decode(y, bits):
    best = (np.inf, None)
    for m in (0, 1):
        rA, rB = (0, 2) if m == 0 else (1, 3)
        xa, ca, ea, x2a = best_in_class(y, rA)
        xb, cb, eb, x2b = best_in_class(y, rB)
        X = np.where(bits, xb, xa)
        C = np.where(bits, cb, ca)
        E = np.where(bits, eb, ea)
        X2 = np.where(bits, x2b, x2a)
        tot = C.sum(1)
        s = X.sum(1).astype(np.int64)
        bad = ((s - 4 * m) % 8) != 0
        j = np.argmin(E, axis=1)
        idx = np.arange(len(bits))
        tot = tot + np.where(bad, E[idx, j], 0.0)
        X = X.copy()
        X[idx[bad], j[bad]] = X2[idx[bad], j[bad]]
        k = int(np.argmin(tot))
        if tot[k] < best[0]:
            best = (tot[k], X[k].astype(int))
    return best


def main(path):
    bits = codewords()
    n = bad = ties = 0
    for line in open(path):
        ys, xs = line.split("|")
        y = np.array([float(t) for t in ys.split()])
        xr = np.array([int(t) for t in xs.split()])
        c, x = decode(y, bits)
        n += 1
        if not np.array_equal(x, xr):
            cr = float(((y - xr) ** 2).sum())
            if abs(cr - c) < 1e-9:
                ties += 1
            else:
                bad += 1
    print({"n": n, "mismatch_nontie": bad, "exact_cost_ties": ties})
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
