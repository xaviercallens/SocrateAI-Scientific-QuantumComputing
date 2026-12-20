"""Diagnostic: dependence of the integer S=4 decoder SER on the transmitted coset (sigma=0.20 iid).
Explains the verifier-vs-producer integer-SER gap (coset mixture 85.6/14.4 'uniform over points' vs 50/50).
Run: /tmp/vnoise/bin/python verification/ext_noise_coset_diag.py [seed]"""
import sys, json
import numpy as np
sys.path.insert(0, "verification"); sys.path.insert(0, "external_brief")
from ext_noise_verifier import dec_e8, wilson
import reproduce_2_results as m

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 5551212
rng = np.random.default_rng(seed)
N = 40000
SIG = 0.20

def pts(coset, n):
    out = np.empty((n, 8)); done = np.zeros(n, bool)
    while not done.all():
        idx = np.nonzero(~done)[0]; k = len(idx)
        c = (rng.integers(-2, 3, (k, 8)).astype(float) if coset == "int" else rng.integers(-2, 2, (k, 8)) + 0.5)
        s = c.sum(1); ok = (np.abs(s - np.round(s)) < 1e-9) & (np.round(s).astype(int) % 2 == 0)
        out[idx[ok]] = c[ok]; done[idx[ok]] = True
    return out

def halfup(a):
    return np.floor(a + 0.5)

res = {}
for coset in ("int", "half"):
    x = pts(coset, N)
    y = x + rng.normal(0, SIG, x.shape)
    k_float = int((np.abs(dec_e8(y) - x) > 1e-9).any(1).sum())
    yq = halfup(4 * y).astype(np.int64)
    k_int = 0
    for i in range(N):
        c, _ = m.decode_e8_multiplier_free(tuple(int(v) for v in yq[i]))
        if (np.asarray(c) != np.rint(4 * x[i]).astype(int)).any(): k_int += 1
    # symmetric-quantiser float reference (np.round half-even on quantised input) and mean per-coordinate offset
    k_fq = int((np.abs(dec_e8(yq / 4.0) - x) > 1e-9).any(1).sum())
    res[coset] = {"n": N, "ser_float_fullprec": k_float / N, "ser_int_S4": k_int / N, "ci_int": wilson(k_int, N),
                  "ser_float_on_quantised_halfeven": k_fq / N}
mix = lambda key, w: w * res["int"][key] + (1 - w) * res["half"][key]
res["mixture_uniform_over_points_(0.8566 int)"] = {"ser_int_S4": mix("ser_int_S4", 195313 / 228081)}
res["mixture_50_50"] = {"ser_int_S4": mix("ser_int_S4", 0.5)}
res["seed"] = seed
print(json.dumps(res, indent=1))
