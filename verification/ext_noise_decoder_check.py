"""Sanity check of the verifier's float E8 decoder: local optimality against all 240 roots
(+ Z8 sample points lie in E8 only if even sum).  Run: /tmp/vnoise/bin/python verification/ext_noise_decoder_check.py"""
import itertools, sys
import numpy as np
sys.path.insert(0, "verification")
from ext_noise_verifier import dec_e8, sample_e8

roots = []
for i, j in itertools.combinations(range(8), 2):
    for si in (-1, 1):
        for sj in (-1, 1):
            v = [0.0] * 8; v[i] = si; v[j] = sj; roots.append(v)
for signs in itertools.product((-0.5, 0.5), repeat=8):
    if sum(1 for s in signs if s < 0) % 2 == 0:
        roots.append(list(signs))
roots = np.array(roots); assert len(roots) == 240
rng = np.random.default_rng(424242)
y = rng.uniform(-2.5, 2.5, size=(200000, 8))
d = dec_e8(y)
# decoded must be an E8 point
isint = np.all(np.abs(d - np.round(d)) < 1e-9, axis=1)
ishalf = np.all(np.abs(d - np.round(d) - 0.0) > 0.4999, axis=1)
s = d.sum(axis=1)
assert np.all(isint | ishalf); assert np.all(np.abs(s - np.round(s)) < 1e-9) and np.all(np.round(s) % 2 == 0)
d0 = ((y - d) ** 2).sum(1)
worst = 0
for r in roots:
    d1 = ((y - (d + r)) ** 2).sum(1)
    worst = max(worst, float((d0 - d1).max()))
print("E8 membership OK; max (d0 - d_neighbour) over 240 roots =", worst, "(<=0 => locally optimal; E8 Voronoi is root-determined)")
# also: decoded no farther than the transmitted point
x = sample_e8(rng, 200000); yy = x + rng.normal(0, 0.25, x.shape)
assert np.all(((yy - dec_e8(yy)) ** 2).sum(1) <= ((yy - x) ** 2).sum(1) + 1e-9)
print("ML check vs transmitted point OK")
