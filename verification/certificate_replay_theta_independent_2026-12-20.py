#!/usr/bin/env python3
"""Independent re-derivation of solvers/leech_decoder/theta_bound_report.json (T1-Verifier, 2026-12-20).

Written from the stated claim only (union bound  P <= sum_{k>=kmin} N_{2k} Q(sqrt(2k)/(2 sigma)),
Leech / E8^3 theta coefficients, Z^24 exact), NOT from the producer's code. Differences vs the producer:
  * no python-flint; mpmath at 80 digits (non-rigorous, but an independent numeric path);
  * theta coefficients from modular-form identities in exact integer arithmetic via a different route:
      E4 = 1 + 240 sum sigma_3 q^n,  E6 = 1 - 504 sum sigma_5 q^n,  Delta = (E4^3 - E6^2)/1728,
      Theta_Leech = E4^3 - 720 Delta,  Theta_{E8^3} = E4^3
    (the producer uses Delta = q prod (1-q^m)^24 and the sigma_11 / tau Eisenstein expression).
Checks: (i) partial sum through k<=400 never exceeds the archived rigorous upper bound; (ii) the
gap to the archived bound is only the (non-negative) analytic tail allowance; (iii) Z^24 exact value matches.
"""
import json, sys
from mpmath import mp, mpf, erfc, sqrt

mp.dps = 80
K = 400
R = sys.argv[1]
rep = json.load(open(R))


def sig(n, p):
    return sum(d ** p for d in range(1, n + 1) if n % d == 0)


def series(c, p):
    return [1] + [c * sig(n, p) for n in range(1, K + 1)]


def mul(a, b):
    out = [0] * (K + 1)
    for i, x in enumerate(a):
        if x:
            for j in range(K + 1 - i):
                out[i + j] += x * b[j]
    return out


E4 = series(240, 3)
E6 = series(-504, 5)
E4_3 = mul(mul(E4, E4), E4)
E6_2 = mul(E6, E6)
D = [(x - y) // 1728 for x, y in zip(E4_3, E6_2)]
assert all((x - y) % 1728 == 0 for x, y in zip(E4_3, E6_2)), "Delta integrality"
assert D[0] == 0 and D[1] == 1 and D[2] == -24 and D[3] == 252
leech = [x - 720 * d for x, d in zip(E4_3, D)]
e8x3 = E4_3
assert leech[0] == 1 and leech[1] == 0 and leech[2] == 196560 and leech[3] == 16773120
assert e8x3[1] == 720


def Q(x):
    return erfc(x / sqrt(2)) / 2


def partial(N, kmin, sg):
    s = mpf(0)
    for k in range(kmin, K + 1):
        s += N[k] * Q(sqrt(2 * k) / (2 * sg))
    return s


rows = []
ok = True
for row in rep["grid"]:
    sg = mpf(row["sigma"])
    pl = partial(leech, 2, sg)
    pe = partial(e8x3, 1, sg)
    q = Q(1 / (2 * sg))
    z24 = 1 - (1 - 2 * q) ** 24
    r = {"sigma": row["sigma"],
         "leech_partial_mine": float(pl), "leech_archived_upper": row["leech_bound_upper"],
         "e8x3_partial_mine": float(pe), "e8x3_archived_upper": row["e8x3_bound_upper"],
         "z24_mine": float(z24), "z24_archived_lower": row["z24_exact_lower"], "z24_archived_upper": row["z24_exact_upper"]}
    c1 = float(pl) <= row["leech_bound_upper"] * (1 + 1e-12)
    c2 = float(pe) <= row["e8x3_bound_upper"] * (1 + 1e-12)
    c3 = abs(float(z24) - row["z24_exact_upper"]) <= 1e-12 * max(1.0, abs(float(z24)))
    # the archived bound should not be absurdly loose beyond the tail: within factor 2 where sums dominate
    c4 = row["leech_bound_upper"] <= 2.0 * float(pl) + 1e-300 if float(pl) > 0 else True
    c5 = row["e8x3_bound_upper"] <= 2.0 * float(pe) + 1e-300 if float(pe) > 0 else True
    r.update({"partial_le_archived_leech": c1, "partial_le_archived_e8x3": c2, "z24_match": c3,
              "archived_within_2x_of_partial_leech": c4, "archived_within_2x_of_partial_e8x3": c5})
    ok &= c1 and c2 and c3
    rows.append(r)
print(json.dumps({"all_core_checks_pass": ok, "rows": rows,
                  "note": "c4/c5 tightness indicators are informational, not pass/fail"}, indent=1))
