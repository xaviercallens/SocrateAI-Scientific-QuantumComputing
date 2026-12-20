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


prereg = _load("prereg_lint")
scope = _load("external_scope_lint")
hyg = _load("receipt_hygiene_check")


class PrStateCurrentBranchTests(unittest.TestCase):
    def test_open_pr_for_branch_ok(self) -> None:
        rc, lines = prstate.evaluate_branch_prs("feat/x", [_pr("OPEN")], 0, 0)
        self.assertEqual(rc, 0)
        self.assertTrue(any("OK" in line for line in lines))

    def test_merged_pr_for_branch_stops(self) -> None:
        rc, lines = prstate.evaluate_branch_prs("feat/x", [_pr("MERGED", mergedAt="2026-12-20T16:08:54Z")], 0, 0)
        self.assertEqual(rc, 1)
        self.assertTrue(any("MERGED" in line and "new branch" in line for line in lines))

    def test_no_pr_yet_is_ok_with_stale_base_warning(self) -> None:
        rc, lines = prstate.evaluate_branch_prs("feat/new", [], None, 2)
        self.assertEqual(rc, 0)
        self.assertTrue(any("no PR yet" in line for line in lines))
        self.assertTrue(any("behind origin/" in line for line in lines))


class PreregInputDistributionTests(unittest.TestCase):
    def _base(self, setup_extra: dict | None = None) -> dict:
        setup = {"trials_per_cell": 1000, "seed": 42, "sample_size_justification": "power 80% via power_calc"}
        if setup_extra:
            setup.update(setup_extra)
        return {
            "id": "T-DIST-1",
            "hypotheses": {"H-1": "rate <= 0.1"},
            "negative_controls": {"NC-1": "sigma=0 gives 0 errors"},
            "kill_criterion": "Stop immediately and publish negative results.",
            "limits": "emulation only",
            "tier": "N (proposed, awaiting review)",
            "declared": "committed before code",
            "setup": setup,
        }

    def test_missing_distribution_strict_error_nonstrict_warning(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "p.json"
            p.write_text(json.dumps(self._base()), encoding="utf-8")
            errs, warns = prereg.lint(p, strict=False)
            self.assertEqual(errs, [])
            self.assertTrue(any("input/sampling distribution" in w for w in warns))
            errs_s, _ = prereg.lint(p, strict=True)
            self.assertTrue(any("input/sampling distribution" in e for e in errs_s))

    def test_vague_prose_distribution_warns(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "p.json"
            p.write_text(json.dumps(self._base({"input_distribution": "standard points"})), encoding="utf-8")
            errs, warns = prereg.lint(p, strict=True)
            self.assertEqual(errs, [])
            self.assertTrue(any("quantitative/executable" in w for w in warns))

    def test_ext_quant_scale_passes_strict_cleanly(self) -> None:
        errs, warns = prereg.lint(ROOT / "prereg" / "EXT-QUANT-SCALE-01.json", strict=True)
        self.assertEqual(errs, [])
        self.assertEqual(warns, [])

    def test_legacy_summary_reports_counts(self) -> None:
        files = sorted((ROOT / "prereg").glob("*.json"))
        sem = prereg.legacy_semantic_summary(files)
        self.assertGreaterEqual(sem["canonical_ok"], 4)
        self.assertGreater(sem["legacy_alias_core_ok"], sem["canonical_ok"])
        self.assertEqual(sem["invalid_json"], 1)


class CausalLintTests(unittest.TestCase):
    def test_warn_causal_exits_zero_and_strict_exits_one(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "doc.md"
            p.write_text("The loss occurred because of quantisation.\n", encoding="utf-8")
            warn_cp = subprocess.run(
                [sys.executable, str(SCRIPTS / "external_scope_lint.py"), str(p), "--warn-causal"],
                capture_output=True, text=True,
            )
            strict_cp = subprocess.run(
                [sys.executable, str(SCRIPTS / "external_scope_lint.py"), str(p), "--strict-causal"],
                capture_output=True, text=True,
            )
            self.assertEqual(warn_cp.returncode, 0)
            self.assertIn("[CAUSAL-CHECK]", warn_cp.stdout)
            self.assertEqual(strict_cp.returncode, 1)


class ReceiptHygieneTests(unittest.TestCase):
    def test_autostop_rejects_unarmed_and_accepts_armed(self) -> None:
        armed = {"vm_role": "cpu", "autostop_armed": True, "start_utc": "2026-12-20T00:00:00Z", "end_utc": "2026-12-20T00:05:00Z", "job_exit_code": 0}
        self.assertEqual(hyg.check_autostop(armed), [])
        for rel in (
            "verification/loop_2h/latest_vm_autostop_cpu_receipt.json",
            "solvers/astrolabe_qec/bench_alice_bob/vm_autostop_cpu_receipt.json",
            "verification/daily/2026-12-15_vm_autostop_cpu_receipt.json",
        ):
            p = ROOT / rel
            if p.exists():
                probs = hyg.check_autostop(json.loads(p.read_text(encoding="utf-8")))
                self.assertTrue(any("autostop_armed" in x for x in probs), rel)

    def test_tier_b_requires_exact_or_interval_source(self) -> None:
        rec_b = {"tier": "proposed tier B / N (awaiting review)"}
        rec_n = {"tier": "proposed tier N (awaiting review)"}
        self.assertTrue(hyg.check_tier_b(rec_b, ["import random\nx = 1.5\n"]))
        self.assertEqual(hyg.check_tier_b(rec_b, ["from flint import arb\n"]), [])
        self.assertEqual(hyg.check_tier_b(rec_n, ["import random\n"]), [])

    def test_self_seal_variants(self) -> None:
        import hashlib
        base = {"a": 1, "b": 2}
        digest = hashlib.sha256(json.dumps(base, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        status, _ = hyg.check_self_seal({**base, "receipt_sha256": digest})
        self.assertEqual(status, "OK")
        status_bad, _ = hyg.check_self_seal({**base, "receipt_sha256": "0" * 64})
        self.assertEqual(status_bad, "FAIL")
        t4 = ROOT / "solvers" / "quantumlm_loop" / "out_agora_t4_quantum_gpu_receipt.json"
        if t4.exists():
            status_t4, _ = hyg.check_self_seal(json.loads(t4.read_text(encoding="utf-8")))
            self.assertEqual(status_t4, "WARN_ELAPSED_UNSEALED")

    def test_zenodo_consistency_passes_on_repo(self) -> None:
        errs, _ = hyg.check_zenodo_consistency(ROOT, strict_daily=False)
        self.assertEqual(errs, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
