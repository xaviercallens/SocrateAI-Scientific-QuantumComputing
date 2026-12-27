#!/usr/bin/env python3
"""Tests for the command line of power_calc.py: a bad --n gives a clean error, not a traceback (stdlib unittest).

    python3 scripts/test_power_calc_cli.py
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


power = _load("power_calc")


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = power.main(argv)
    return rc, out.getvalue(), err.getvalue()


class PowerCalcCliTests(unittest.TestCase):
    def test_zero_n_is_a_clean_error(self) -> None:
        rc, _out, err = _run(["--p1", "0.02", "--p2", "0.04", "--n", "0"])
        self.assertEqual(rc, 2)
        self.assertIn("error:", err)

    def test_negative_n_is_a_clean_error(self) -> None:
        rc, _out, err = _run(["--p1", "0.02", "--p2", "0.04", "--n", "-5"])
        self.assertEqual(rc, 2)
        self.assertIn("error:", err)

    def test_valid_n_still_reports_the_power(self) -> None:
        rc, out, _err = _run(["--p1", "0.02", "--p2", "0.04", "--n", "10000"])
        self.assertEqual(rc, 0)
        self.assertIn("power at n=10000", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
