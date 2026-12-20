#!/usr/bin/env python3
"""Tests for the hygiene/audit gate scripts (stdlib unittest).

    python3 -m unittest scripts.test_audit_gates -v
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


prereg_lint = _load("prereg_lint")
scope_lint = _load("external_scope_lint")
pdf_count = _load("pdf_page_count")
hygiene = _load("repo_hygiene_check")
gpu = _load("gpu_receipt_check")

GOOD_PREREG = {
    "id": "X-1",
    "hypotheses": {"H-1": "SER(E8) < SER(Z8) at sigma=0.2 with 10000 trials"},
    "negative_controls": {"NC-1": "sigma=0 gives 0 errors"},
    "kill_criterion": "If NC-1 fails the study is stopped; inversions and negative results are published.",
    "limits": "emulation only",
    "setup": {
        "trials": 10000,
        "seed": 1,
        "input_distribution": "uniform over [-2, 2]^8 (exact rejection)",
        "tier": "N (proposed, awaiting review)",
    },
    "declared": "tagged before code",
}


def _write(d: Path, name: str, obj) -> Path:
    p = d / name
    p.write_text(json.dumps(obj), encoding="utf-8")
    return p


class PreregLintTests(unittest.TestCase):
    def test_good_prereg_has_no_errors(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            errs, _ = prereg_lint.lint(_write(Path(t), "a.json", GOOD_PREREG))
            self.assertEqual(errs, [])

    def test_missing_sections_are_errors(self) -> None:
        for key in ("hypotheses", "negative_controls", "kill_criterion", "limits", "declared", "id"):
            bad = {k: v for k, v in GOOD_PREREG.items() if k != key}
            with tempfile.TemporaryDirectory() as t:
                errs, _ = prereg_lint.lint(_write(Path(t), "a.json", bad))
                self.assertTrue(any(key.split("_")[0] in e for e in errs), (key, errs))

    def test_chance_level_threshold_is_flagged(self) -> None:
        bad = dict(GOOD_PREREG, negative_controls={"NC-3": "decoder SER > 0.5 on wrong lattice"})
        with tempfile.TemporaryDirectory() as t:
            _, warns = prereg_lint.lint(_write(Path(t), "a.json", bad))
            self.assertTrue(any("chance level" in w for w in warns))

    def test_margin_threshold_not_flagged(self) -> None:
        ok = dict(GOOD_PREREG, negative_controls={"NC-3": "SER >= 0.45"})
        with tempfile.TemporaryDirectory() as t:
            _, warns = prereg_lint.lint(_write(Path(t), "a.json", ok))
            self.assertFalse(any("chance level" in w for w in warns))

    def test_amendment_must_precede_code(self) -> None:
        bad = dict(GOOD_PREREG, amendments=[{"tag": "x-a1", "made_before_any_code": False}])
        with tempfile.TemporaryDirectory() as t:
            errs, _ = prereg_lint.lint(_write(Path(t), "a.json", bad))
            self.assertTrue(any("amendment" in e for e in errs))

    def test_numeric_study_requires_seed(self) -> None:
        bad = dict(GOOD_PREREG, setup={"trials": 10, "tier": "N proposed"})
        with tempfile.TemporaryDirectory() as t:
            errs, _ = prereg_lint.lint(_write(Path(t), "a.json", bad))
            self.assertTrue(any("seed" in e for e in errs))

    def test_invalid_json(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "a.json"
            p.write_text("{nope", encoding="utf-8")
            errs, _ = prereg_lint.lint(p)
            self.assertTrue(errs)

    def test_published_noise_prereg_is_valid_but_lacks_power_note(self) -> None:
        f = ROOT / "prereg/EXT-NOISE-ROBUSTNESS-01.json"
        errs, _ = prereg_lint.lint(f)
        self.assertEqual(errs, [])
        errs_strict, _ = prereg_lint.lint(f, strict=True)
        self.assertTrue(any("power" in e for e in errs_strict))  # grandfathered in prereg_strict_exempt.txt

    def test_quant_scale_prereg_passes_strict(self) -> None:
        errs, _ = prereg_lint.lint(ROOT / "prereg/EXT-QUANT-SCALE-01.json", strict=True)
        self.assertEqual(errs, [])

    def test_power_rule_only_fatal_in_strict(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            f = _write(Path(t), "a.json", GOOD_PREREG)
            errs, warns = prereg_lint.lint(f)
            self.assertEqual(errs, [])
            self.assertTrue(any("power" in w for w in warns))
            errs_strict, _ = prereg_lint.lint(f, strict=True)
            self.assertTrue(any("power" in e for e in errs_strict))

    def test_power_statement_satisfies_strict(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            ok = dict(GOOD_PREREG, setup=dict(GOOD_PREREG["setup"], sample_size_justification="power 80% via power_calc"))
            errs, _ = prereg_lint.lint(_write(Path(t), "a.json", ok), strict=True)
            self.assertEqual(errs, [])

    def test_exempt_list_has_reasons(self) -> None:
        for line in (SCRIPTS / "prereg_strict_exempt.txt").read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith("#"):
                self.assertIn("#", line, f"exemption without reason: {line}")


class ScopeLintTests(unittest.TestCase):
    def test_brief_documents_are_clean(self) -> None:
        proc = subprocess.run([sys.executable, str(SCRIPTS / "external_scope_lint.py")], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_detects_hits_and_extra_patterns(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "d.md"
            f.write_text("See PR #32 and CryptoShield. Codename Zebra.\n", encoding="utf-8")
            hits = scope_lint.scan([f], ["zebra"])
            matches = {h[2].lower() for h in hits}
            self.assertTrue({"pr #32", "cryptoshield", "zebra"} <= matches, matches)


class PdfCountTests(unittest.TestCase):
    def test_brief_pdfs(self) -> None:
        b = ROOT / "external_brief"
        self.assertEqual(pdf_count.pdf_pages(b / "technical_one_pager_en.pdf"), 1)
        self.assertEqual(pdf_count.pdf_pages(b / "fiche_technique_1page_fr.pdf"), 1)
        self.assertEqual(pdf_count.pdf_pages(b / "qec_slides_en.pdf"), 7)

    def test_not_a_pdf_gives_zero(self) -> None:
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.pdf"
            p.write_bytes(b"hello")
            self.assertEqual(pdf_count.pdf_pages(p), 0)

    def test_expect_flag(self) -> None:
        pdf = ROOT / "external_brief/technical_one_pager_en.pdf"
        ok = subprocess.run([sys.executable, str(SCRIPTS / "pdf_page_count.py"), str(pdf), "--expect", "1"])
        bad = subprocess.run([sys.executable, str(SCRIPTS / "pdf_page_count.py"), str(pdf), "--expect", "2"], capture_output=True)
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(bad.returncode, 1)


class HygieneTests(unittest.TestCase):
    def test_stray_name_regex(self) -> None:
        for good_stray in ("0,5", "123", "1.5", "-"):
            self.assertTrue(hygiene.STRAY_NAME_RE.match(good_stray), good_stray)
        for ok in ("README.md", "LL.md", "Makefile", "v1.md"):
            self.assertFalse(hygiene.STRAY_NAME_RE.match(ok), ok)

    def test_repo_currently_clean_of_residue_and_ll_ok(self) -> None:
        self.assertEqual(hygiene.latex_residue(), [])
        self.assertEqual(hygiene.ll_problems(), [])
        self.assertEqual(hygiene.bad_seals(), [])


class GpuReceiptTests(unittest.TestCase):
    def test_silent_cpu_fallback_rejected(self) -> None:
        rec = {"device": "cpu_exact_p0_fallback", "gpu": "Tesla T4", "vram_mib": 0}
        problems = gpu.check(rec)
        self.assertTrue(any("fallback" in p for p in problems))
        self.assertTrue(any("VRAM" in p for p in problems))

    def test_real_gpu_receipt_accepted(self) -> None:
        rec = {"device": "cuda:0 Tesla T4", "peak_vram_mib": 5120, "steps": 100}
        self.assertEqual(gpu.check(rec), [])
        self.assertTrue(gpu.check(rec, min_vram=8000))

    def test_missing_vram_field_rejected(self) -> None:
        self.assertTrue(any("no VRAM" in p for p in gpu.check({"device": "cuda"})))

    def test_missing_device_rejected(self) -> None:
        self.assertTrue(any("device" in p for p in gpu.check({"vram_mib": 100})))

    def test_nested_and_list_walk(self) -> None:
        rec = {"jobs": [{"info": {"device": "cuda"}, "metrics": {"gpu_mem_mib": 10}}]}
        self.assertEqual(gpu.check(rec), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
