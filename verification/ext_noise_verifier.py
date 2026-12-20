#!/usr/bin/env python3
"""Independent verifier for prereg/EXT-NOISE-ROBUSTNESS-01 (+ amendment a1).

Written from the prereg ONLY (producer's study script not read beforehand).
Float path: Z^8 rounding baseline vs Conway-Sloane nearest-E8-point decoder
(D8 and D8+1/2 cosets), numpy-vectorised.  Optional integer path
(--integer) imports the producer's S=4 decoder as a black box AFTER the
float path exists; see verification/EXT-NOISE-ROBUSTNESS-01_verifier_report.md.

Usage:  /tmp/vnoise/bin/python verification/ext_noise_verifier.py [--trials N] [--seed S] [--integer]
Tier: N (proposed, awaiting H-TIER).
"""
import argparse, json, math, sys, time, hashlib
import numpy as np

DIM = 8
P_INT_OVERRIDE = None  # None => uniform over lattice points (prereg literal); 0.5 => 50/50 coset mixture
Z95 = 1.959963984540054


def wilson(k, n, z=Z95):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


# ---------------------------------------------------------------- lattices
def sample_e8(rng, n):
    """Uniform over E8 points with all coords in [-2,2].
    Integer coset (D8): coords in {-2..2}, even sum: 195313 points.
    Half-integer coset (D8+1/2): coords in {-1.5,-.5,.5,1.5}, sum even integer: 32768 points.
    """
    n_int, n_half = 195313, 32768
    out = np.empty((n, DIM))
    p_int = n_int / (n_int + n_half) if P_INT_OVERRIDE is None else P_INT_OVERRIDE
    is_int = rng.random(n) < p_int
    filled = np.zeros(n, bool)
    while not filled.all():
        idx = np.nonzero(~filled)[0]
        m = len(idx)
        ci = rng.integers(-2, 3, size=(m, DIM)).astype(float)
        ch = rng.integers(-2, 2, size=(m, DIM)) + 0.5      # -1.5..1.5
        cand = np.where(is_int[idx, None], ci, ch)
        s = cand.sum(axis=1)
        ok = np.abs(s - np.round(s)) < 1e-9
        ok &= (np.round(s).astype(np.int64) % 2 == 0)
        out[idx[ok]] = cand[ok]
        filled[idx[ok]] = True
    return out


def sample_z8(rng, n):
    return rng.integers(-2, 3, size=(n, DIM)).astype(float)


def dec_z8(y):
    return np.round(y)


def _d8(y):
    """Nearest D8 point (Conway-Sloane): round, fix parity at worst coordinate."""
    f = np.round(y)
    par = (f.sum(axis=1).astype(np.int64) % 2) != 0
    if par.any():
        r = y - f
        j = np.argmax(np.abs(r), axis=1)
        rows = np.nonzero(par)[0]
        jj = j[rows]
        rr = r[rows, jj]
        f[rows, jj] += np.where(rr >= 0, 1.0, -1.0)
    return f


def dec_e8(y):
    a = _d8(y)
    b = _d8(y - 0.5) + 0.5
    da = ((y - a) ** 2).sum(axis=1)
    db = ((y - b) ** 2).sum(axis=1)
    return np.where((db < da)[:, None], b, a)


def ser(x, xhat):
    return int((np.abs(x - xhat) > 1e-9).any(axis=1).sum())


# ---------------------------------------------------------------- channels
def ch_iid(rng, x, sigma):
    return x + rng.normal(0, sigma, x.shape)


def ch_common(rng, x, sigma, delta):
    return x + delta + rng.normal(0, sigma, x.shape)


def ch_randdir(rng, x, sigma, delta):
    v = rng.normal(size=x.shape)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return x + v * delta * math.sqrt(DIM) + rng.normal(0, sigma, x.shape)


def ch_ar1(rng, x, sigma, rho):
    n = np.empty_like(x)
    n[:, 0] = rng.normal(0, sigma, len(x))
    s = sigma * math.sqrt(1 - rho * rho)
    for k in range(1, DIM):
        n[:, k] = rho * n[:, k - 1] + rng.normal(0, s, len(x))
    return x + n


def ch_leak(rng, x, sigma, p):
    ex = rng.uniform(-1.5, 1.5, x.shape) * (rng.random(x.shape) < p)
    return x + ex + rng.normal(0, sigma, x.shape)


def ch_xtalk(rng, x, sigma, eps):
    left = np.zeros_like(x); left[:, 1:] = x[:, :-1]
    right = np.zeros_like(x); right[:, :-1] = x[:, 1:]
    return x + eps * (left + right) + rng.normal(0, sigma, x.shape)


def ch_xtalk_periodic(rng, x, sigma, eps):
    return x + eps * (np.roll(x, 1, axis=1) + np.roll(x, -1, axis=1)) + rng.normal(0, sigma, x.shape)


# ---------------------------------------------------------------- runner
def cell(rng, n, channel, decs_extra=None, **kw):
    xe = sample_e8(rng, n)
    xz = sample_z8(rng, n)
    ye = channel(rng, xe, **kw)
    yz = channel(rng, xz, **kw)
    ke = ser(xe, dec_e8(ye))
    kz = ser(xz, dec_z8(yz))
    r = {"n": n, "k_e8": ke, "k_z8": kz,
         "ser_e8": ke / n, "ser_z8": kz / n,
         "ci_e8": wilson(ke, n), "ci_z8": wilson(kz, n),
         "ratio": (kz / ke) if ke else None,
         "overlap": not (wilson(ke, n)[1] < wilson(kz, n)[0] or wilson(kz, n)[1] < wilson(ke, n)[0]),
         "e_e8": float((xe ** 2).sum(1).mean()), "e_z8": float((xz ** 2).sum(1).mean())}
    if decs_extra is not None:
        h = decs_extra(rng, xe, ye)
        ki = h["k_int"]
        r["k_e8_int"] = ki
        r["ser_e8_int"] = ki / n
        r["ci_e8_int"] = wilson(ki, n)
        r["k_e8_floatq"] = h["k_floatq"]
        r["ser_e8_floatq"] = h["k_floatq"] / n
        r["mismatch_int_vs_float_on_quantised"] = h["mismatch_int_vs_float_on_quantised"]  # strictly farther (true suboptimality)
        r["equal_distance_ties_int_vs_float"] = h["different_point_equal_distance_ties"]
    return r


def run(n, seed, integer_hook=None):
    rng = np.random.default_rng(seed)
    R = {}
    ih = integer_hook
    sm = {}
    def go(name, ch, **kw):
        R[name] = cell(rng, n, ch, decs_extra=ih, **kw)
    for s in (0.15, 0.20, 0.25):
        go(f"H1_sigma{s}", ch_iid, sigma=s)
    for d in (0.05, 0.10, 0.15):
        go(f"H2_common_delta{d}", ch_common, sigma=0.15, delta=d)
        go(f"H2_randdir_delta{d}", ch_randdir, sigma=0.15, delta=d)
    for rho in (0.0, 0.5, 0.9):
        go(f"H3_ar1_rho{rho}", ch_ar1, sigma=0.20, rho=rho)
    for p in (0.01, 0.03):
        go(f"H4_leak_p{p}", ch_leak, sigma=0.15, p=p)
    for e in (0.02, 0.05):
        go(f"H5_xtalk_eps{e}", ch_xtalk, sigma=0.15, eps=e)
        go(f"H5p_xtalk_periodic_eps{e}", ch_xtalk_periodic, sigma=0.15, eps=e)  # sensitivity (boundary convention)
    # H-6: float reference at sigma=0.20 already in H1_sigma0.2 (k_e8) ; integer in k_e8_int
    # negative controls
    go("NC1_sigma0", ch_iid, sigma=0.0)
    go("NC2_sigma0.60", ch_iid, sigma=0.60)
    # NC-3: Z^8 points through the E8 decoder, sigma = 0.15
    xz = sample_z8(rng, n)
    yz = ch_iid(rng, xz, 0.15)
    k = ser(xz, dec_e8(yz))
    R["NC3_z8_through_e8dec"] = {"n": n, "k": k, "ser": k / n, "ci": wilson(k, n)}
    return R


def verdicts(R):
    V = {}
    for s in (0.15, 0.20, 0.25):
        c = R[f"H1_sigma{s}"]
        V[f"H1_sigma{s}_pass"] = (c["ser_e8"] < c["ser_z8"]) and not c["overlap"]
    V["H1_sigma0.15_overlap"] = R["H1_sigma0.15"]["overlap"]
    rc = [R[f"H2_common_delta{d}"]["ratio"] for d in (0.05, 0.10, 0.15)]
    V["H2_ratios"] = rc
    V["H2_monotone_decreasing"] = all(rc[i] > rc[i + 1] for i in range(2))
    V["H2_inverts_at_ge_0.10"] = rc[1] < 1 or rc[2] < 1
    rr = [R[f"H2_randdir_delta{d}"]["ratio"] for d in (0.05, 0.10, 0.15)]
    V["H2_randdir_ratios"] = rr
    V["H2_randdir_milder"] = all(a >= b for a, b in zip(rr, rc))
    r3 = [R[f"H3_ar1_rho{r}"]["ratio"] for r in (0.0, 0.5, 0.9)]
    V["H3_ratios"] = r3
    V["H3_decreasing"] = r3[0] > r3[1] > r3[2]
    V["H3_inverts_rho0.9"] = r3[2] < 1
    V["H4_pass"] = all(R[f"H4_leak_p{p}"]["ser_e8"] <= R[f"H4_leak_p{p}"]["ser_z8"] for p in (0.01, 0.03))
    V["H5_pass"] = all(R[f"H5_xtalk_eps{e}"]["ser_e8"] <= R[f"H5_xtalk_eps{e}"]["ser_z8"] for e in (0.02, 0.05))
    V["H5_periodic_pass"] = all(R[f"H5p_xtalk_periodic_eps{e}"]["ser_e8"] <= R[f"H5p_xtalk_periodic_eps{e}"]["ser_z8"] for e in (0.02, 0.05))
    c = R["NC1_sigma0"]; V["NC1_pass"] = c["k_e8"] == 0 and c["k_z8"] == 0
    c = R["NC2_sigma0.60"]
    V["NC2_pass"] = c["ser_e8"] > 0.9 and c["ser_z8"] > 0.9 and 0.9 <= c["ser_z8"] / c["ser_e8"] <= 1.1
    V["NC3_pass_amended_ge0.45"] = R["NC3_z8_through_e8dec"]["ser"] >= 0.45
    if "ser_e8_int" in R["H1_sigma0.2"]:
        c = R["H1_sigma0.2"]
        V["H6_gap_pp"] = 100 * (c["ser_e8_int"] - c["ser_e8"])
        V["H6_pass_le_0.5pp"] = abs(V["H6_gap_pp"]) <= 0.5
    return V


def make_integer_hook():
    """Black-box adapter around the producer's integer S=4 decoder (loaded AFTER the float path)."""
    sys.path.insert(0, "external_brief")
    import importlib
    m = importlib.import_module("reproduce_2_results")
    return m


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=40000)
    ap.add_argument("--seed", type=int, default=77031415)
    ap.add_argument("--integer", action="store_true")
    ap.add_argument("--coset-mix", type=float, default=None, help="P(integer coset); default uniform over points")
    ap.add_argument("--out", default="verification/ext_noise_verifier_receipt.json")
    a = ap.parse_args()
    P_INT_OVERRIDE = a.coset_mix
    hook = None
    if a.integer:
        try:
            from ext_noise_integer_adapter import make_hook
            hook = make_hook()
        except Exception as e:  # pragma: no cover
            print("integer adapter unavailable:", e); raise
    t0 = time.time()
    R = run(a.trials, a.seed, hook)
    V = verdicts(R)
    out = {"id": "EXT-NOISE-ROBUSTNESS-01", "role": "T1-Verifier (independent path)", "seed": a.seed,
           "trials_per_cell": a.trials, "coset_mix_int": a.coset_mix, "numpy": np.__version__, "runtime_s": round(time.time() - t0, 2),
           "tier": "proposed tier N (awaiting H-TIER)", "cells": R, "verdicts": V,
           "independence_note": "verifier is same model family as producer: independence partial"}
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else str(o))
    h = hashlib.sha256(open(a.out, "rb").read()).hexdigest()
    open(a.out + ".sha256", "w").write(f"{h}  {a.out.split('/')[-1]}\n")
    print(json.dumps(V, indent=1, default=str))
    print("runtime", out["runtime_s"], "sha256", h)
