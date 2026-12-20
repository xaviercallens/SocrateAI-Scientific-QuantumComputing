#!/usr/bin/env python3
"""Independent exact-rational re-derivation of the A2 part of solvers/frustration_bridge/out_qc_bridge_1_report.json
(T1-Verifier, 2026-12-20). Stated claim (euler_and_frustration_mobius_defects.eigenform_lattices.A2):
  a_hat(n) = (#A2 shell vectors of norm n) / 6 is Dirichlet-invertible with a_hat(1)=1, is exactly multiplicative on coprime
  pairs (Euler defect = 0 and Moebius defect = 0 for n<=256, coprime factors <=64) and mu_first_6 = [1,0,-1,-1,0,0].
Independent path: brute-force lattice-point counting of x^2+xy+y^2 = n over Z^2 (A2 Gram [[2,1],[1,2]] in half-norm n),
exact `fractions.Fraction` Dirichlet inverse written here; no code shared with the producer.
Also E8 (a_hat = sigma_3 from the independent brute-force relation  r_E8(n)/240 = sigma_3(n) is NOT re-counted here;
only the A2 claim is replayed)."""
import json, math, sys
from fractions import Fraction

N = 256
cnt = [0] * (N + 1)
B = 40  # x^2+xy+y^2 <= 256 forces |x|,|y| <= 2*sqrt(256/3) < 40
for x in range(-B, B + 1):
    for y in range(-B, B + 1):
        v = x * x + x * y + y * y
        if v <= N:
            cnt[v] += 1
assert cnt[0] == 1 and cnt[1] == 6 and cnt[3] == 6 and cnt[2] == 0 and cnt[4] == 6 and cnt[7] == 12
a = [Fraction(0)] * (N + 1)
for n in range(1, N + 1):
    assert cnt[n] % 6 == 0
    a[n] = Fraction(cnt[n], 6)
assert a[1] == 1
# Dirichlet inverse: sum_{d|n} a(d) mu(n/d) = [n==1]
mu = [Fraction(0)] * (N + 1)
mu[1] = Fraction(1)
for n in range(2, N + 1):
    s = Fraction(0)
    for d in range(2, n + 1):
        if n % d == 0:
            s += a[d] * mu[n // d]
    mu[n] = -s
for n in range(1, N + 1):
    conv = sum(a[d] * mu[n // d] for d in range(1, n + 1) if n % d == 0)
    assert conv == (1 if n == 1 else 0), n


def defect(seq, maxpair):
    worst = Fraction(0)
    for m in range(1, maxpair + 1):
        for n in range(m, maxpair + 1):
            if m * n <= N and math.gcd(m, n) == 1:
                worst = max(worst, abs(seq[m * n] - seq[m] * seq[n]))
    return worst


res = {"a_first_12": [str(a[k]) for k in range(1, 13)],
       "mu_first_6": [str(mu[k]) for k in range(1, 7)],
       "euler_defect": str(defect(a, 64)), "mobius_defect": str(defect(mu, 64))}
rep = json.load(open(sys.argv[1]))["euler_and_frustration_mobius_defects"]["eigenform_lattices"]["A2"]
res["archived_mu_first_6"] = rep["mu_first_6"]
res["archived_euler_defect"] = rep["euler_defect_delta"]
res["archived_mobius_defect"] = rep["mobius_defect_mu"]
res["match"] = (res["mu_first_6"] == rep["mu_first_6"] and defect(a, 64) == 0 and defect(mu, 64) == 0
                and rep["euler_defect_delta"] == 0.0 and rep["mobius_defect_mu"] == 0.0)
print(json.dumps(res, indent=1))
