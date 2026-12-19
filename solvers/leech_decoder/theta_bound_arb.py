#!/usr/bin/env python3
"""Q5-05: certified theta-series union bounds on the block error probability (isotropic Gaussian, ML decoding).

Unit cell volume 1 for all lattices. Leech: norms 2k, N_{2k} = (65520/691)(sigma_11(k) - tau(k)).
E8^3: theta = E4^3 = E12 + (432000/691) Delta, coefficient of q^k (norm 2k) = (65520/691) sigma_11(k) + (432000/691) tau(k).
Z^24: exact (independent coordinates): P = 1 - (1 - 2Q(1/(2 sigma)))^24.

Union bound: P <= sum_{k>=kmin} N_{2k} Q( sqrt(2k) / (2 sigma) ), Q(x) = erfc(x/sqrt 2)/2.
Tail (k > K): N_{2k} <= A k^11 with Deligne |tau(k)| <= d(k) k^{11/2} <= 2 k^6, sigma_11(k) <= zeta(11) k^11 <= 1.0005 k^11,
Q(x) <= exp(-x^2/2)/2 and, for aK >= 11 (a = 1/(4 sigma^2)), sum_{k>K} k^11 e^{-ak} <= Gamma(12, aK)/a^12.
Arithmetic: python-flint arb balls, so the printed upper bounds are rigorous given the cited coefficient identities
(verified here exactly for k <= K against N_4 = 196560, 720 and the A-bound).
"""
import json
import sys
from fractions import Fraction

from flint import arb, ctx, fmpz, fmpq

ctx.prec = 200
K = 400
A_L = fmpq(65520, 691) * 3          # sigma_11 + 2 <= 3 k^11 (zeta(11) < 1.0005 < 1+... ) -> constant 3 is a safe cover
A_E = fmpq(65520, 691) * fmpq(10005, 10000) + fmpq(432000, 691) * 2


def tau_list(n):
    # Delta = q prod (1-q^m)^24, exact integer coefficients up to q^n
    coeffs = [0] * (n + 1)
    coeffs[0] = 1
    for m in range(1, n + 1):
        for _ in range(24):
            for i in range(n, m - 1, -1):
                coeffs[i] -= coeffs[i - m]
    # coeffs now prod(1-q^m)^24 ; Delta = q * that
    tau = [0] * (n + 1)
    for i in range(0, n):
        tau[i + 1] = coeffs[i]
    return tau


def sigma11(k):
    s = 0
    d = 1
    while d * d <= k:
        if k % d == 0:
            s += d ** 11
            if d * d != k:
                s += (k // d) ** 11
        d += 1
    return s


TAU = tau_list(K + 1)
S11 = [0] + [sigma11(k) for k in range(1, K + 1)]
assert TAU[1] == 1 and TAU[2] == -24 and TAU[3] == 252 and TAU[4] == -1472


MUT = __import__("os").environ.get("THETA_MUTANT") == "1"  # negative control: shift N_4 by +1


def leech_N(k):
    v = fmpq(65520, 691) * (S11[k] - TAU[k])
    assert v.q == 1, "Leech coefficient must be an integer"
    return int(v.p) + (1 if MUT and k == 4 else 0)


def e8x3_N(k):
    v = fmpq(65520, 691) * S11[k] + fmpq(432000, 691) * TAU[k]
    assert v.q == 1
    return int(v.p) + (1 if MUT and k == 4 else 0)


assert leech_N(1) == 0 and leech_N(2) == 196560 and leech_N(3) == 16773120 and leech_N(4) == 398034000
assert e8x3_N(1) == 720 and e8x3_N(2) == 179_280
# E8 theta^3 check by direct convolution of 240*sigma_3
def e8_theta(n):
    a = [0] * (n + 1)
    a[0] = 1
    for k in range(1, n + 1):
        s3 = sum(d ** 3 for d in range(1, k + 1) if k % d == 0)
        a[k] = 240 * s3
    return a


E8T = e8_theta(K)
def cube(a):
    n = len(a) - 1
    sq = [0] * (n + 1)
    for i in range(n + 1):
        if a[i]:
            for j in range(n + 1 - i):
                sq[i + j] += a[i] * a[j]
    cb = [0] * (n + 1)
    for i in range(n + 1):
        if sq[i]:
            for j in range(n + 1 - i):
                cb[i + j] += sq[i] * a[j]
    return cb


E8T3 = cube(E8T[:61])  # check identity on a short prefix
for k in range(1, 61):
    assert E8T3[k] == e8x3_N(k), f"E4^3 identity fails at k={k}"

# A-bound check for all k <= K
for k in range(1, K + 1):
    assert leech_N(k) <= A_L * fmpz(k) ** 11
    assert fmpq(leech_N(k)) <= A_L * fmpq(k) ** 11
    assert fmpq(e8x3_N(k)) <= A_E * fmpq(k) ** 11


def Qb(x):
    return arb(x).erfc() if False else (x / arb(2).sqrt()).erfc() / 2


def gamma_upper_12(z):
    # Gamma(12, z) = 11! e^{-z} sum_{j=0}^{11} z^j / j!
    s = arb(0)
    term = arb(1)
    for j in range(12):
        if j > 0:
            term = term * z / j
        s += term
    return arb(39916800) * (-z).exp() * s


def bound(N, kmin, A, sigma):
    sg = arb(sigma)
    tot = arb(0)
    for k in range(kmin, K + 1):
        nk = N(k)
        if nk:
            x = arb(2 * k).sqrt() / (2 * sg)
            tot += arb(nk) * Qb(x)
    a = 1 / (4 * sg * sg)
    assert (a * K).lower() >= 11
    tail = arb(A.p) / arb(A.q) * gamma_upper_12(a * K) / a ** 12 / 2
    return tot + tail


def z24_exact(sigma):
    sg = arb(sigma)
    q = Qb(1 / (2 * sg))
    return 1 - (1 - 2 * q) ** 24


def solve_sigma(f, target, lo=0.05, hi=0.4):
    # largest sigma with certified upper bound f(sigma).upper() <= target (monotone in sigma)
    for _ in range(60):
        mid = (lo + hi) / 2
        if f(mid).upper() <= arb(target).lower():
            lo = mid
        else:
            hi = mid
    return lo


def main():
    out = {"K": K, "target": 1e-3, "grid": []}
    for sg in [0.10, 0.12, 0.1217, 0.14, 0.1523, 0.16, 0.1781, 0.19, 0.20]:
        out["grid"].append({
            "sigma": sg,
            "leech_bound_upper": float(bound(leech_N, 2, A_L, sg).upper()),
            "e8x3_bound_upper": float(bound(e8x3_N, 1, A_E, sg).upper()),
            "z24_exact_upper": float(z24_exact(sg).upper()),
            "z24_exact_lower": float(z24_exact(sg).lower()),
        })
    t = 1e-3
    s_l = solve_sigma(lambda s: bound(leech_N, 2, A_L, s), t)
    s_e = solve_sigma(lambda s: bound(e8x3_N, 1, A_E, s), t)
    s_z_hi = solve_sigma(lambda s: z24_exact(s), t)  # P<=t certified
    # sigma where Z24 exact crosses t from above (lower side): the largest sigma with P_Z <= t
    out["sigma_cert_P_le_1e-3"] = {"leech": s_l, "e8x3": s_e, "z24_exact": s_z_hi}
    import math
    out["certified_gain_lower_bounds_dB_over_Z24"] = {
        "leech": 20 * math.log10(s_l / s_z_hi),
        "e8x3": 20 * math.log10(s_e / s_z_hi),
    }
    out["note"] = ("Union bound upper-bounds ML error. sigma_cert is a certified sigma with P<=1e-3; "
                   "the true sigma at 1e-3 is larger, so gains over Z24 are certified LOWER bounds.")
    json.dump(out, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
