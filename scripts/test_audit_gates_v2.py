#!/usr/bin/env python3
"""Tests for the second batch of audit gates: power_calc, pr_state_check, lean_axioms_gate,
prereg auto-strict selection (stdlib unittest).

    python3 scripts/test_audit_gates_v2.py
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


power = _load("power_calc")
prstate = _load("pr_state_check")
lean = _load("lean_axioms_gate")
gpu = _load("gpu_receipt_check")


class PowerCalcTests(unittest.TestCase):
    def test_known_value(self) -> None:
        # classic textbook: 0.10 vs 0.15, 80 % power, alpha 0.05 -> about 686 per arm
        self.assertTrue(670 <= power.required_n(0.10, 0.15) <= 700)

    def test_harder_effect_needs_more_trials(self) -> None:
        self.assertGreater(power.required_n(0.10, 0.11), power.required_n(0.10, 0.20))

    def test_power_monotonic_in_n(self) -> None:
        self.assertLess(power.power_at(0.1, 0.15, 200), power.power_at(0.1, 0.15, 2000))

    def test_power_at_required_n_is_about_target(self) -> None:
        n = power.required_n(0.02, 0.04)
        self.assertAlmostEqual(power.power_at(0.02, 0.04, n), 0.80, delta=0.02)

    def test_equal_rates_rejected(self) -> None:
        with self.assertRaises(ValueError):
            power.required_n(0.1, 0.1)

    def test_bad_probability_rejected(self) -> None:
        with self.assertRaises(ValueError):
            power.required_n(-0.1, 0.2)

    def test_min_expected_errors(self) -> None:
        self.assertEqual(power.min_trials_for_errors(0.01, 20), 2000)

    def test_h1_ex_ante_case_is_flagged_underpowered(self) -> None:
        # EXT-NOISE H-1 at sigma=0.15: both SER ~ 0.001-0.003 with n = 10000 -> must be flagged
        self.assertEqual(power.main(["--p1", "0.001", "--p2", "0.003", "--n", "10000"]), 1)

    def test_well_powered_case_passes(self) -> None:
        self.assertEqual(power.main(["--p1", "0.05", "--p2", "0.10", "--n", "5000"]), 0)


def _pr(state: str = "OPEN", **kw):
    base = {"number": 31, "state": state, "mergedAt": None, "baseRefName": "main", "headRefName": "feat/x",
            "isDraft": False, "mergeable": "MERGEABLE", "statusCheckRollup": [], "comments": []}
    base.update(kw)
    return base


class PrStateTests(unittest.TestCase):
    def test_open_up_to_date_ok(self) -> None:
        rc, lines = prstate.evaluate(_pr(), 0)
        self.assertEqual(rc, 0)
        self.assertIn("OK", lines[-1])

    def test_merged_stops(self) -> None:
        rc, lines = prstate.evaluate(_pr("MERGED", mergedAt="2026-12-20T00:00:00Z"), 0)
        self.assertEqual(rc, 1)
        self.assertTrue(any("MERGED" in line for line in lines))

    def test_merged_allowed_for_reporting(self) -> None:
        rc, _ = prstate.evaluate(_pr("MERGED"), 0, allow_merged=True)
        self.assertEqual(rc, 0)

    def test_behind_stops(self) -> None:
        rc, lines = prstate.evaluate(_pr(), 2)
        self.assertEqual(rc, 1)
        self.assertTrue(any("behind" in line for line in lines))

    def test_unknown_behind_is_noted_not_fatal(self) -> None:
        rc, lines = prstate.evaluate(_pr(), None)
        self.assertEqual(rc, 0)
        self.assertTrue(any("could not compare" in line for line in lines))

    def test_failing_check_warned(self) -> None:
        rc, lines = prstate.evaluate(_pr(statusCheckRollup=[{"name": "ci", "conclusion": "FAILURE"}]), 0)
        self.assertEqual(rc, 0)
        self.assertTrue(any("failing checks: ci" in line for line in lines))

    def test_fetch_pr_uses_runner_and_parses(self) -> None:
        calls = []

        def runner(cmd):
            calls.append(cmd)
            return SimpleNamespace(returncode=0, stdout=json.dumps(_pr()), stderr="")

        self.assertEqual(prstate.fetch_pr(31, "o/r", runner)["state"], "OPEN")
        self.assertEqual(calls[0][:3], ["gh", "pr", "view"])
        self.assertNotIn("comment", calls[0])  # read-only

    def test_fetch_pr_gh_error(self) -> None:
        def runner(cmd):
            return SimpleNamespace(returncode=1, stdout="", stderr="no auth")

        with self.assertRaises(RuntimeError):
            prstate.fetch_pr(31, "o/r", runner)

    def test_branch_behind_counts(self) -> None:
        def runner(cmd):
            return SimpleNamespace(returncode=0, stdout="3\n" if cmd[1] == "rev-list" else "", stderr="")

        self.assertEqual(prstate.branch_behind("feat/x", runner), 3)

    def test_branch_behind_fetch_failure_is_none(self) -> None:
        def runner(cmd):
            return SimpleNamespace(returncode=1, stdout="", stderr="offline")

        self.assertIsNone(prstate.branch_behind("feat/x", runner))


class LeanGateTests(unittest.TestCase):
    def test_static_flags_sorry_but_not_in_comments(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "A.lean"
            p.write_text("-- sorry in a line comment\n/- sorry in /- nested -/ block -/\n"
                         'def s := "sorry in a string"\ntheorem t : True := by sorry\n', encoding="utf-8")
            probs = lean.static_scan([p])
            self.assertEqual(len(probs), 1)
            self.assertIn(":4: sorry", probs[0])

    def test_static_flags_axiom_and_native_decide(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "B.lean"
            p.write_text("axiom magic : False\ntheorem u : 1 = 1 := by native_decide\n", encoding="utf-8")
            labels = " ".join(lean.static_scan([p]))
            self.assertIn("axiom declaration", labels)
            self.assertIn("native_decide", labels)

    def test_static_ignores_lake_dir(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            lakedir = Path(d) / ".lake"
            lakedir.mkdir()
            (lakedir / "X.lean").write_text("theorem x : True := sorry\n", encoding="utf-8")
            self.assertEqual(lean.static_scan([Path(d)]), [])

    def test_log_allowed_axioms_pass(self) -> None:
        log = "'foo' depends on axioms: [propext, Classical.choice, Quot.sound]\n'bar' does not depend on any axioms\n"
        probs, parsed = lean.check_log(log)
        self.assertEqual(probs, [])
        self.assertEqual(parsed["bar"], set())

    def test_log_sorryAx_and_ofReduceBool_rejected(self) -> None:
        log = "'a' depends on axioms: [sorryAx]\n'b' depends on axioms: [propext, Lean.ofReduceBool]\n"
        probs, _ = lean.check_log(log)
        self.assertEqual(len(probs), 2)

    def test_log_multiline_axiom_list(self) -> None:
        log = "'t' depends on axioms: [propext,\n Classical.choice,\n Quot.sound]\n"
        probs, parsed = lean.check_log(log)
        self.assertEqual(probs, [])
        self.assertEqual(len(parsed["t"]), 3)

    def test_constructive_mode_rejects_classical_choice(self) -> None:
        probs, _ = lean.check_log("'t' depends on axioms: [propext, Classical.choice]\n", constructive=True)
        self.assertEqual(len(probs), 1)

    def test_empty_log_is_a_failure(self) -> None:
        probs, _ = lean.check_log("")
        self.assertTrue(probs)

    def test_cli_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            good = Path(d) / "good.log"
            good.write_text("'x' does not depend on any axioms\n", encoding="utf-8")
            bad = Path(d) / "bad.log"
            bad.write_text("'x' depends on axioms: [sorryAx]\n", encoding="utf-8")
            ok = subprocess.run([sys.executable, str(SCRIPTS / "lean_axioms_gate.py"), "--log", str(good)],
                                capture_output=True, text=True)
            ko = subprocess.run([sys.executable, str(SCRIPTS / "lean_axioms_gate.py"), "--log", str(bad)],
                                capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0)
            self.assertEqual(ko.returncode, 1)

    def test_repo_lean_sources_have_no_sorry_or_axiom(self) -> None:
        lean_dir = ROOT / "lean"
        if lean_dir.exists():
            self.assertEqual(lean.static_scan([lean_dir]), [])


class GpuReceiptV2Tests(unittest.TestCase):
    """LL-46: false negatives found by the independent certificate replay."""

    def test_dry_run_smoke_mode_rejected_even_with_plan_vram_and_t4_text(self) -> None:
        rec = {"mode": "dry_run_cpu_smoke_verified", "t4_hardware_profile_checked": {"vram_ceiling_gb": 13.5, "device": "Tesla T4"}}
        probs = gpu.check(rec)
        self.assertTrue(any("dry-run" in p for p in probs))
        self.assertTrue(any("no VRAM" in p for p in probs))  # the ceiling no longer counts as usage

    def test_cuda_active_false_rejected(self) -> None:
        self.assertTrue(any("cuda_active" in p for p in gpu.check({"device": "cuda", "peak_vram_mib": 100, "cuda_active": False})))

    def test_real_receipt_still_accepted(self) -> None:
        self.assertEqual(gpu.check({"device": "cuda:0 Tesla T4", "peak_vram_mib": 4096, "cuda_active": True, "mode": "train"}), [])

    def test_repo_smoke_receipts_are_rejected(self) -> None:
        for name in ("out_t4_overnight_smoke_receipt.json", "out_agora_t4_quantum_gpu_receipt.json"):
            f = ROOT / "solvers" / "quantumlm_loop" / name
            if f.exists():
                self.assertTrue(gpu.check(json.loads(f.read_text(encoding="utf-8"))), name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
