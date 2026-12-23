#!/usr/bin/env python3
"""Unit and integration tests for the external QEC brief (stdlib ``unittest`` only).

Run from the repository root:

    python3 -m unittest external_brief.test_external_brief -v
    # or
    python3 external_brief/test_external_brief.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import random
import re
import subprocess
import sys
import time
import unittest
from pathlib import Path

BRIEF_DIR = Path(__file__).resolve().parent
ROOT = BRIEF_DIR.parent


def _load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, BRIEF_DIR / filename)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


repro = _load("t_repro", "reproduce_2_results.py")
study = _load("t_study", "noise_robustness_study.py")

DOCS = (
    "README.md",
    "TECHNICAL_QA.md",
    "technical_one_pager_en.tex",
    "fiche_technique_1page_fr.tex",
    "qec_slides_en.tex",
)


def _text(name: str) -> str:
    return (BRIEF_DIR / name).read_text(encoding="utf-8")


def _pdf_pages(name: str) -> int:
    """Page count = largest /Count of any /Type /Pages node (root of the page tree), incl. object streams."""
    import zlib

    data = (BRIEF_DIR / name).read_bytes()
    blobs = [data]
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        try:
            blobs.append(zlib.decompress(m.group(1)))
        except zlib.error:
            continue
    counts = [int(m.group(1)) for b in blobs for m in re.finditer(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)", b)]
    return max(counts) if counts else 0


# ---------------------------------------------------------------------------
# Decoder (unit)
# ---------------------------------------------------------------------------
class DecoderTests(unittest.TestCase):
    def test_lattice_points_decode_to_themselves(self) -> None:
        rng = random.Random(7)
        for _ in range(300):
            x = study.sample_e8_point(rng)
            y4 = tuple(int(round(4 * v)) for v in x)
            coords, dist = repro.decode_e8_multiplier_free(y4)
            self.assertEqual(coords, y4)
            self.assertEqual(dist, 0)

    def test_integer_core_equals_float_reference_on_same_quantised_input(self) -> None:
        rng = random.Random(11)
        for _ in range(500):
            x = study.sample_e8_point(rng)
            y = [v + rng.gauss(0.0, 0.2) for v in x]
            yq = [study._round_half_up(4.0 * v) / 4.0 for v in y]
            self.assertEqual(study.decode_e8_int_from_float(y), study.decode_e8_float_reference(yq))

    def test_decoded_point_is_in_e8_and_within_voronoi_bound(self) -> None:
        rng = random.Random(13)
        for _ in range(300):
            y4 = tuple(rng.randint(-12, 12) for _ in range(8))
            coords, dist = repro.decode_e8_multiplier_free(y4)
            self.assertLessEqual(dist, 16)  # covering radius^2 in S=4 units
            in_d8 = all(c % 4 == 0 for c in coords) and (sum(c // 4 for c in coords) % 2 == 0)
            in_d8_half = all(c % 4 == 2 for c in coords) and (sum((c - 2) // 4 for c in coords) % 2 == 0)
            self.assertTrue(in_d8 or in_d8_half)

    def test_ast_audit_no_multiplication_no_float(self) -> None:
        res = repro._verify_e8_zero_mult_and_bruteforce_optimality(n_vectors=32)
        self.assertIsInstance(res, dict)

    def test_z8_baseline_rounding(self) -> None:
        self.assertEqual(study.decode_z8([0.49, -0.49, 1.51, -1.51, 0.0, 2.2, -2.2, 0.51]), [0.0, 0.0, 2.0, -2.0, 0.0, 2.0, -2.0, 1.0])


# ---------------------------------------------------------------------------
# Stress-test study (unit)
# ---------------------------------------------------------------------------
class StudyTests(unittest.TestCase):
    def test_wilson_interval_properties(self) -> None:
        lo, hi = study.wilson(0, 1000)
        self.assertEqual(lo, 0.0)
        self.assertGreater(hi, 0.0)
        lo, hi = study.wilson(500, 1000)
        self.assertLess(lo, 0.5)
        self.assertGreater(hi, 0.5)
        self.assertEqual(study.wilson(0, 0), (0.0, 1.0))

    def test_noiseless_channel_has_no_errors(self) -> None:
        cell = study.run_cell("t_zero", study.ch_iid(0.0), 500)
        self.assertEqual(cell["e8"]["errors"], 0)
        self.assertEqual(cell["z8"]["errors"], 0)

    def test_cells_are_deterministic(self) -> None:
        a = study.run_cell("t_det", study.ch_iid(0.2), 300)
        b = study.run_cell("t_det", study.ch_iid(0.2), 300)
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))

    def test_ar1_marginal_variance(self) -> None:
        rng = random.Random(3)
        ch = study.ch_ar1(0.9, 0.2)
        zeros = [0.0] * 8
        acc = 0.0
        n = 4000
        for _ in range(n):
            y = ch(rng, zeros)
            acc += sum(v * v for v in y) / 8
        self.assertAlmostEqual((acc / n) ** 0.5, 0.2, delta=0.01)

    def test_common_mode_offset_shifts_every_slice(self) -> None:
        rng = random.Random(4)
        y = study.ch_common_mode(0.3, 0.0)(rng, [1.0] * 8)
        self.assertTrue(all(abs(v - 1.3) < 1e-12 for v in y))

    def test_random_direction_offset_has_requested_norm(self) -> None:
        rng = random.Random(5)
        y = study.ch_random_direction(0.1, 0.0)(rng, [0.0] * 8)
        self.assertAlmostEqual(sum(v * v for v in y) ** 0.5, 0.1 * 8**0.5, places=9)

    def test_leakage_probability_extremes(self) -> None:
        rng = random.Random(6)
        y0 = study.ch_leakage(0.0, 0.0)(rng, [0.0] * 8)
        self.assertEqual(y0, [0.0] * 8)
        y1 = study.ch_leakage(1.0, 0.0)(rng, [0.0] * 8)
        self.assertTrue(all(abs(v) <= 1.5 for v in y1))

    def test_crosstalk_edges_use_zero_neighbour(self) -> None:
        y = study.ch_crosstalk(0.1, 0.0)(random.Random(0), [1.0] * 8)
        self.assertAlmostEqual(y[0], 1.1)
        self.assertAlmostEqual(y[3], 1.2)
        self.assertAlmostEqual(y[7], 1.1)

    def test_iid_gain_and_documented_limitations_reproduce(self) -> None:
        n = 4000
        iid = study.run_cell("t_iid", study.ch_iid(0.20), n)
        self.assertLess(iid["e8"]["ser"], iid["z8"]["ser"])
        cm = study.run_cell("t_cm", study.ch_common_mode(0.15, 0.15), n)
        self.assertGreater(cm["e8"]["ser"], cm["z8"]["ser"], "common-mode drift must invert the advantage")
        ar = study.run_cell("t_ar", study.ch_ar1(0.9, 0.20), n)
        self.assertGreater(ar["e8"]["ser"], ar["z8"]["ser"], "strongly correlated noise must hurt E8")

    def test_negative_control_wrong_lattice(self) -> None:
        rng_p = random.Random(1)
        rng_n = random.Random(2)
        ch = study.ch_iid(0.15)
        err = 0
        n = 2000
        for _ in range(n):
            x = study.sample_z8_point(rng_p)
            if study.decode_e8_int_from_float(ch(rng_n, x)) != x:
                err += 1
        self.assertGreaterEqual(err / n, 0.45)


# ---------------------------------------------------------------------------
# Archived receipts (integration)
# ---------------------------------------------------------------------------
class ReceiptTests(unittest.TestCase):
    def test_noise_receipt_is_sealed(self) -> None:
        raw = (BRIEF_DIR / "noise_robustness_receipt.json").read_bytes()
        sealed = (BRIEF_DIR / "noise_robustness_receipt.sha256").read_text().split()[0]
        self.assertEqual(hashlib.sha256(raw).hexdigest(), sealed)

    def test_noise_receipt_content_and_honesty(self) -> None:
        rec = json.loads((BRIEF_DIR / "noise_robustness_receipt.json").read_text())
        self.assertTrue(rec["negative_controls_all_passed"])
        self.assertIn("proposed", rec["tier"])
        self.assertEqual(rec["seed"], 20261226)
        # Cases where we are worse must be present, not filtered
        self.assertLess(min(rec["hypotheses"]["H-2"]["common_mode_ratios"]), 1.0)
        self.assertLess(min(rec["hypotheses"]["H-3"]["ratios_rho_0_0.5_0.9"]), 1.0)
        self.assertFalse(rec["hypotheses"]["H-6"]["supported"])
        self.assertIn("exploratory_not_preregistered", rec)
        self.assertEqual(rec["exploratory_not_preregistered"]["int_vs_float_on_same_quantised_input"]["mismatches"], 0)

    def test_receipt_hypotheses_match_prereg(self) -> None:
        pre = json.loads((ROOT / "prereg" / "EXT-NOISE-ROBUSTNESS-01.json").read_text())
        rec = json.loads((BRIEF_DIR / "noise_robustness_receipt.json").read_text())
        self.assertEqual(set(pre["hypotheses"]), set(rec["hypotheses"]))
        self.assertEqual(set(pre["negative_controls"]), set(rec["negative_controls"]))
        self.assertIn("kill_criterion", pre)
        self.assertEqual(pre["amendments"][0]["tag"], "prereg/EXT-NOISE-ROBUSTNESS-01-a1")
        self.assertTrue(pre["amendments"][0]["made_before_any_code"])

    def test_crosscheck_function_passes(self) -> None:
        out = repro._crosscheck_noise_robustness()
        self.assertEqual(out["trials_per_cell"], 10000)
        self.assertEqual(set(out["live_cells_match_archive"]), {"H1_iid_sigma_0.20", "H2_common_mode_delta_0.10"})

    def test_main_receipt_seal(self) -> None:
        raw = (BRIEF_DIR / "reproducibility_receipt.json").read_bytes()
        sealed = (BRIEF_DIR / "reproducibility_receipt.sha256").read_text().split()[0]
        self.assertEqual(hashlib.sha256(raw).hexdigest(), sealed)
        rec = json.loads(raw)
        self.assertEqual(rec["status"], "pass")
        self.assertIn("noise_robustness_crosscheck", rec)

    def test_corrupted_seal_is_detected(self) -> None:
        seal = BRIEF_DIR / "noise_robustness_receipt.sha256"
        original = seal.read_text()
        try:
            seal.write_text("0" * 64 + "  noise_robustness_receipt.json\n")
            with self.assertRaises(AssertionError):
                repro._crosscheck_noise_robustness()
        finally:
            seal.write_text(original)


# ---------------------------------------------------------------------------
# Document hygiene, scope discipline, pilot and caveats
# ---------------------------------------------------------------------------
class DocumentTests(unittest.TestCase):
    def test_all_documents_pass_scope_and_wording_lint(self) -> None:
        out = repro._audit_external_documents()
        self.assertEqual(out["documents_scanned"], len(DOCS))
        self.assertEqual(out["jargon_or_forbidden_hits"], 0)

    def test_lint_regex_catches_out_of_scope_strings(self) -> None:
        rx = repro._INTERNAL_JARGON_AND_FORBIDDEN_RE
        for bad in (
            "see PR #32",
            "PR 29 audited",
            "CryptoShield suite",
            "post-quantum cryptography",
            "PQC resistance",
            "quantumlm checkpoint",
            "cpu_exact_p0_fallback",
            "EGM verifier",
            "independent audit completed",
            "audit indépendant finalisé",
            "T4 GPU receipt",
            "fully verified",
            "guaranteed",
            "garantit",
            "Hermes",
            "H-GO-3 gate",
            "published on Zenodo",
            "dépôt Zenodo publié",
            "certified tier B",
            "certifié Arb",
        ):
            self.assertIsNotNone(rx.search(bad), bad)
        for good in (
            "decoder core latency",
            "Xilinx UltraScale+ / RFSoC",
            "prereg/EXT-NOISE-ROBUSTNESS-01",
            "external human review is welcome",
            "reproducible checks, not a third-party audit",
            "Lean 4 proofs",
        ):
            self.assertIsNone(rx.search(good), good)

    def test_s4_vs_wider_rtl_gap_stated_in_every_doc(self) -> None:
        for name in DOCS:
            text = _text(name)
            self.assertRegex(text, r"S\s*=?\s*4|S\{=\}4", name)
            self.assertRegex(text, r"S\s*=\s*8|S\{=\}8|S=8", name)
            self.assertRegex(text, r"16", name)
            self.assertRegex(
                text,
                r"(?i)(not yet built|not built yet|not yet designed|not been designed|n'est pas conçu)",
                name,
            )
            self.assertRegex(text, r"(?i)(next step|follow-on|étape suivante)", name)

    def test_partial_independence_and_status_discipline(self) -> None:
        for name in DOCS:
            text = _text(name)
            self.assertRegex(text, r"(?i)(partial independence|indépendance partielle|same-team)", name)
            self.assertRegex(text, r"(?i)(reproducible|reproductibles)", name)
            for m in re.finditer(r"(?i)(third[- ]party\s+audit|audit\s+tiers)", text):
                prefix = text[max(0, m.start() - 40) : m.start()]
                self.assertRegex(prefix, r"(?i)\b(not|pas)\b", f"unnegated audit claim in {name}")

    def test_comparator_qualifier_in_tex_files(self) -> None:
        self.assertRegex(_text("technical_one_pager_en.tex"), r"(?i)hard slicing")
        self.assertRegex(_text("qec_slides_en.tex"), r"(?i)hard slicing")
        self.assertRegex(_text("fiche_technique_1page_fr.tex"), r"(?i)seuillage dur")

    def test_alice_bob_audit_fixes_preserved(self) -> None:
        # DiSLOU brackets use 256-bit MPFR ball arithmetic, not Arb
        for name in ("technical_one_pager_en.tex", "fiche_technique_1page_fr.tex", "qec_slides_en.tex"):
            txt = _text(name)
            self.assertRegex(txt, r"MPFR", name)
            self.assertNotRegex(txt, r"256-bit\s+Arb|Arb\s+256\s+bits", name)
            # PDFs must link directly to external_brief/, not the unfiltered repo root
            self.assertIn("/tree/worktree-qc-stream1-prep/external_brief", txt, name)
            # EMU:40Q must be qualified as calibrated + synthetic BPSK/AWGN
            self.assertRegex(txt, r"(?i)calibr", name)
            self.assertRegex(txt, r"BPSK/AWGN", name)
            # Concatenated n=234 latency must disclose p99 tail
            self.assertRegex(txt, r"1[.,]54", name)
        qa = _text("TECHNICAL_QA.md")
        self.assertRegex(qa, r"## Q3\.")
        self.assertRegex(qa, r"(?i)median")
        self.assertRegex(qa, r"DiSLOUTrajectories\.jl")
        self.assertRegex(qa, r"schar-code")

    def test_pilot_present_in_every_document(self) -> None:
        for name in DOCS:
            if name == "README.md" or name.endswith(".tex") or name == "TECHNICAL_QA.md":
                text = _text(name)
                self.assertRegex(text, r"(?i)pilot", name)
                self.assertRegex(text, r"RFSoC", name)
                self.assertRegex(text, r"Dynamiqs", name)
                self.assertRegex(text, r"UltraScale\+", name)
        self.assertRegex(_text("technical_one_pager_en.tex"), r"4--6 weeks")
        self.assertRegex(_text("qec_slides_en.tex"), r"4--6 weeks")
        self.assertRegex(_text("fiche_technique_1page_fr.tex"), r"4 à 6 semaines")
        self.assertRegex(_text("TECHNICAL_QA.md"), r"4–6 weeks")

    def test_core_latency_caveat_present(self) -> None:
        for name in DOCS:
            text = _text(name)
            self.assertRegex(text, r"954", name)
            self.assertRegex(text, r"(?i)(core|cœur)", name)
        self.assertRegex(_text("TECHNICAL_QA.md"), r"(?i)excludes")
        self.assertRegex(_text("TECHNICAL_QA.md"), r"(?i)to be measured")

    def test_in_silico_caveat_present(self) -> None:
        for name in DOCS:
            self.assertRegex(_text(name), r"(?i)in silico", name)
        for name in ("technical_one_pager_en.tex", "fiche_technique_1page_fr.tex", "qec_slides_en.tex"):
            self.assertRegex(_text(name), r"(?i)(drift|dérive)", name)

    def test_qa_reports_negative_findings(self) -> None:
        qa = _text("TECHNICAL_QA.md")
        self.assertRegex(qa, r"(?i)inverted")
        self.assertRegex(qa, r"(?i)do \*not\* claim|what we do \*not\* claim")
        self.assertIn("0.29", qa)
        self.assertIn("0.62", qa)

    def test_figures_quoted_in_qa_match_receipt(self) -> None:
        rec = json.loads((BRIEF_DIR / "noise_robustness_receipt.json").read_text())
        qa = _text("TECHNICAL_QA.md")
        for name in (
            "H1_iid_sigma_0.20",
            "H2_common_mode_delta_0.15",
            "H3_ar1_rho_0.9",
            "H4_leakage_p_0.03",
            "H5_crosstalk_eps_0.05",
        ):
            cell = rec["cells"][name]
            self.assertIn(f"{100 * cell['e8']['ser']:.2f}%", qa, name)
            self.assertIn(f"{100 * cell['z8']['ser']:.2f}%", qa, name)

    def test_pdf_page_counts(self) -> None:
        self.assertEqual(_pdf_pages("technical_one_pager_en.pdf"), 1)
        self.assertEqual(_pdf_pages("fiche_technique_1page_fr.pdf"), 1)
        self.assertEqual(_pdf_pages("qec_slides_en.pdf"), 7)

    def test_no_aux_files_left_behind(self) -> None:
        for ext in (".aux", ".log", ".out", ".toc", ".nav", ".snm"):
            self.assertEqual(list(BRIEF_DIR.glob(f"*{ext}")), [], ext)


# ---------------------------------------------------------------------------
# End-to-end (integration)
# ---------------------------------------------------------------------------
class EndToEndTests(unittest.TestCase):
    def test_one_command_verifier_passes_quickly_and_is_idempotent(self) -> None:
        before = (BRIEF_DIR / "reproducibility_receipt.json").read_bytes()
        t0 = time.time()
        proc = subprocess.run(
            [sys.executable, str(BRIEF_DIR / "reproduce_2_results.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        elapsed = time.time() - t0
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn('"status": "pass"', proc.stdout)
        self.assertLess(elapsed, 15.0)
        after = (BRIEF_DIR / "reproducibility_receipt.json").read_bytes()
        self.assertEqual(before, after, "receipt must be deterministic")

    def test_quick_study_cli_runs_and_does_not_write_receipt(self) -> None:
        before = (BRIEF_DIR / "noise_robustness_receipt.json").read_bytes()
        proc = subprocess.run(
            [sys.executable, str(BRIEF_DIR / "noise_robustness_study.py"), "--quick"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(before, (BRIEF_DIR / "noise_robustness_receipt.json").read_bytes())


# ---------------------------------------------------------------------------
# Quantisation-scale study (EXT-QUANT-SCALE-01)
# ---------------------------------------------------------------------------
qstudy = _load("t_qstudy", "quant_scale_study.py")


class QuantScaleTests(unittest.TestCase):
    def test_uniform_box_sampler_exact_e8_and_coset_ratio(self) -> None:
        rng = random.Random(19)
        n = 4000
        d8 = 0
        for _ in range(n):
            pt, coset = qstudy.sample_e8_uniform_box(rng)
            self.assertTrue(all(-2.0 <= v <= 2.0 for v in pt))
            if coset == "D8":
                d8 += 1
                self.assertTrue(all(v == int(v) for v in pt))
                self.assertEqual(int(sum(pt)) % 2, 0)
            else:
                self.assertEqual(coset, "D8_half")
                self.assertTrue(all(v - math.floor(v) == 0.5 for v in pt))
                self.assertEqual(int(round(sum(v - 0.5 for v in pt))) % 2, 0)
        # Expected fraction = 195313 / 228081 = 0.85633 (3-sigma window ~0.017)
        self.assertAlmostEqual(d8 / n, 195313 / 228081, delta=0.025)

    def test_s4_quantised_ref_matches_integer_core(self) -> None:
        rng = random.Random(23)
        for _ in range(400):
            x, _ = qstudy.sample_e8_coset_50_50(rng)
            y = [v + rng.gauss(0.0, 0.20) for v in x]
            self.assertEqual(qstudy.decode_e8_int_from_float(y), qstudy.decode_e8_quantised(y, 4))

    def test_quant_scale_receipt_seal_and_prereg_match(self) -> None:
        raw = (BRIEF_DIR / "quant_scale_receipt.json").read_bytes()
        sealed = (BRIEF_DIR / "quant_scale_receipt.sha256").read_text().split()[0]
        self.assertEqual(hashlib.sha256(raw).hexdigest(), sealed)
        rec = json.loads(raw)
        pre = json.loads((ROOT / "prereg" / "EXT-QUANT-SCALE-01.json").read_text())
        self.assertTrue(rec["negative_controls_all_passed"])
        self.assertIn("proposed", rec["tier"])
        self.assertEqual(set(pre["hypotheses"]), set(rec["hypotheses"]))
        self.assertEqual(set(pre["negative_controls"]), set(rec["negative_controls"]))
        self.assertEqual(rec["box_counts_exact"], {"D8": 195313, "D8_half": 32768, "total": 228081})
        self.assertIn("quant_scale_crosscheck", json.loads((BRIEF_DIR / "reproducibility_receipt.json").read_text()))

    def test_quant_scale_quick_cli_leaves_receipt_untouched(self) -> None:
        before = (BRIEF_DIR / "quant_scale_receipt.json").read_bytes()
        proc = subprocess.run(
            [sys.executable, str(BRIEF_DIR / "quant_scale_study.py"), "--quick"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(before, (BRIEF_DIR / "quant_scale_receipt.json").read_bytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)
