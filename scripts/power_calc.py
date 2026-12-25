#!/usr/bin/env python3
"""Sample-size helper for pre-registered two-proportion comparisons (born from LL-42 c / P2).

In EXT-NOISE-ROBUSTNESS-01 hypothesis H-1 ("non-overlapping Wilson intervals at sigma = 0.15") failed
because both error rates were close to 0 and the cell was too easy: the power was never computed.
This helper makes the computation a one-liner so it can be written into the prereg *before* any code.

Usage:
    python3 scripts/power_calc.py --p1 0.02 --p2 0.04            # trials per arm for 80 % power, alpha 0.05
    python3 scripts/power_calc.py --p1 0.02 --p2 0.04 --n 10000  # power at a fixed n
    python3 scripts/power_calc.py --p1 0.0001 --p2 0.0002 --min-expected-errors 20

Method: normal approximation for two independent proportions (two-sided z test), plus the rule of
thumb that each arm must be expected to show at least ``--min-expected-errors`` errors (default 20),
otherwise the Wilson intervals are too wide to separate the arms. Heuristic planning tool, not a proof.
"""
from __future__ import annotations

import argparse
import math
import sys
from statistics import NormalDist


def required_n(p1: float, p2: float, alpha: float = 0.05, power: float = 0.80) -> int:
    """Trials per arm so that a two-sided z test detects p1 != p2 with the requested power."""
    _check_probs(p1, p2)
    if p1 == p2:
        raise ValueError("p1 == p2: no effect to detect")
    nd = NormalDist()
    za = nd.inv_cdf(1 - alpha / 2)
    zb = nd.inv_cdf(power)
    pbar = (p1 + p2) / 2
    num = (za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return math.ceil(num / (p1 - p2) ** 2)


def power_at(p1: float, p2: float, n: int, alpha: float = 0.05) -> float:
    """Power of the two-sided z test at ``n`` trials per arm."""
    _check_probs(p1, p2)
    if n <= 0:
        raise ValueError("n must be positive")
    nd = NormalDist()
    za = nd.inv_cdf(1 - alpha / 2)
    pbar = (p1 + p2) / 2
    se0 = math.sqrt(2 * pbar * (1 - pbar) / n)
    se1 = math.sqrt((p1 * (1 - p1) + p2 * (1 - p2)) / n)
    if se1 == 0:
        return 1.0 if p1 != p2 else alpha
    z = (abs(p1 - p2) - za * se0) / se1
    return nd.cdf(z)


def min_trials_for_errors(p: float, min_errors: int = 20) -> int:
    """Trials needed so that ``min_errors`` errors are expected at error rate ``p``."""
    if not 0 < p <= 1:
        raise ValueError("p must be in (0, 1]")
    return math.ceil(min_errors / p)


def _check_probs(*ps: float) -> None:
    for p in ps:
        if not 0 <= p <= 1:
            raise ValueError(f"probability out of range: {p}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--p1", type=float, required=True, help="expected error rate, arm 1")
    ap.add_argument("--p2", type=float, required=True, help="expected error rate, arm 2")
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--power", type=float, default=0.80)
    ap.add_argument("--n", type=int, default=None, help="planned trials per arm (reports achieved power)")
    ap.add_argument("--min-expected-errors", type=int, default=20)
    args = ap.parse_args(argv)

    try:
        need = required_n(args.p1, args.p2, args.alpha, args.power)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    floor = max(min_trials_for_errors(p, args.min_expected_errors) for p in (args.p1, args.p2) if p > 0)
    print(f"trials per arm for power {args.power:.0%} at alpha {args.alpha}: {need}")
    print(f"trials per arm for >= {args.min_expected_errors} expected errors in each arm: {floor}")
    print(f"recommended planned n (max of both): {max(need, floor)}")
    rc = 0
    if args.n is not None:
        try:
            pw = power_at(args.p1, args.p2, args.n, args.alpha)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        print(f"power at n={args.n}: {pw:.3f}")
        if pw < args.power or args.n < floor:
            print("UNDERPOWERED: change the cell (expected error >= ~2 %), raise n, or drop the hypothesis", file=sys.stderr)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
