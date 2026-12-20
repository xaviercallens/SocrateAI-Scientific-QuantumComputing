"""Test of the hypothesis that the per-coset SER asymmetry of the integer S=4 decoder is caused by
half-up tie rounding on the 1/4 grid (vs symmetric tie handling). sigma=0.20 iid, per coset.
Run: /tmp/vnoise/bin/python verification/ext_noise_halfup_test.py"""
import json, sys
import numpy as np
sys.path.insert(0, "verification")
from ext_noise_verifier import dec_e8, DIM

rng = np.random.default_rng(2718281)
N, SIG = 40000, 0.20

def d8(y, rnd):
    f = rnd(y)
    par = (f.sum(1).astype(np.int64) % 2) != 0
    r = y - f
    j = np.argmax(np.abs(r), axis=1)
    rows = np.nonzero(par)[0]
    f[rows, j[rows]] += np.where(r[rows, j[rows]] >= 0, 1.0, -1.0)
    return f

def dec(y, rnd):
    a = d8(y, rnd); b = d8(y - 0.5, rnd) + 0.5
    da = ((y - a) ** 2).sum(1); db = ((y - b) ** 2).sum(1)
    return np.where((db < da)[:, None], b, a)

def pts(coset, n):
    out = np.empty((n, 8)); done = np.zeros(n, bool)
    while not done.all():
        idx = np.nonzero(~done)[0]; k = len(idx)
        c = (rng.integers(-2, 3, (k, 8)).astype(float) if coset == "int" else rng.integers(-2, 2, (k, 8)) + 0.5)
        s = c.sum(1); ok = (np.abs(s - np.round(s)) < 1e-9) & (np.round(s).astype(int) % 2 == 0)
        out[idx[ok]] = c[ok]; done[idx[ok]] = True
    return out

halfup = lambda v: np.floor(v + 0.5)
out = {}
for coset in ("int", "half"):
    x = pts(coset, N); y = x + rng.normal(0, SIG, x.shape)
    yq = halfup(4 * y) / 4.0
    ser = lambda d: float((np.abs(d - x) > 1e-9).any(1).mean())
    out[coset] = {"quantised_halfup_decoder": ser(dec(yq, halfup)), "quantised_halfeven_decoder": ser(dec(yq, np.round)),
                  "unquantised_float": ser(dec(y, np.round))}
print(json.dumps(out, indent=1))
