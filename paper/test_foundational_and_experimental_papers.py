"""Verification Suite #22 (`QC-W18` `v2.4.0`): Bilingual FR+EN Foundational & Experimental Monographs, 21 Figures & H-PUB Gate."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys


PAPER_DIR = Path(__file__).resolve().parent
REPO_ROOT = PAPER_DIR.parent

FOUNDATIONAL_TEX_FR = PAPER_DIR / "foundational" / "article_fondateur_quantum_frustration_lean4_fr.tex"
FOUNDATIONAL_PDF_FR = PAPER_DIR / "foundational" / "article_fondateur_quantum_frustration_lean4_fr.pdf"
FOUNDATIONAL_TEX_EN = PAPER_DIR / "foundational" / "foundational_monograph_frustration_quantum_lean4_en.tex"
FOUNDATIONAL_PDF_EN = PAPER_DIR / "foundational" / "foundational_monograph_frustration_quantum_lean4_en.pdf"

EXPERIMENTAL_TEX_FR = PAPER_DIR / "experimental" / "article_experimentation_resultats_e2e_fr.tex"
EXPERIMENTAL_PDF_FR = PAPER_DIR / "experimental" / "article_experimentation_resultats_e2e_fr.pdf"
EXPERIMENTAL_TEX_EN = PAPER_DIR / "experimental" / "experimental_validation_monograph_e2e_en.tex"
EXPERIMENTAL_PDF_EN = PAPER_DIR / "experimental" / "experimental_validation_monograph_e2e_en.pdf"

FIG_MANIFEST = PAPER_DIR / "figures" / "figures_manifest.sha256.json"

_E_ACUTE = r"(?:é|e|\\'e|\\'\{e\})"
_E_GRAVE = r"(?:è|e|\\`e|\\`\{e\})"
FORBIDDEN_LEXICAL_RE = re.compile(
    rf"(z{_E_ACUTE}ro axiomes?|zero axioms?|enti{_E_GRAVE}rement v{_E_ACUTE}rifi{_E_ACUTE}s?|fully verified|"
    r"prouve l['’]avantage quantique|proves quantum advantage|\bgarant[a-z]*\b|\bguarante[a-z]*\b)",
    re.IGNORECASE,
)


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _pdf_page_count(pdf_path: Path) -> int:
    import zlib

    raw = pdf_path.read_bytes()
    assert raw.startswith(b"%PDF-1."), f"{pdf_path} lacks valid PDF header"
    blobs = [raw]
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.DOTALL):
        try:
            blobs.append(zlib.decompress(m.group(1)))
        except Exception:
            pass
    counts: list[int] = []
    for b in blobs:
        for pm in re.finditer(rb"/Type\s*/Pages\b[^>>]*?/Count\s+(\d+)", b, re.DOTALL):
            counts.append(int(pm.group(1)))
    if counts:
        return max(counts)
    return sum(len(re.findall(rb"/Type\s*/Page\b(?!s)", b)) for b in blobs)


def test_compiled_bilingual_pdfs_and_19_figures_integrity() -> None:
    for pdf_path, min_bytes, expected_pages in (
        (FOUNDATIONAL_PDF_FR, 500_000, 20),
        (FOUNDATIONAL_PDF_EN, 250_000, 20),
        (EXPERIMENTAL_PDF_FR, 500_000, 17),
        (EXPERIMENTAL_PDF_EN, 400_000, 17),  # 16 -> 17 after the post-audit scope paragraph (LL-44), deliberate
    ):
        assert pdf_path.is_file() and pdf_path.stat().st_size > min_bytes, f"Invalid PDF {pdf_path}"
        assert _pdf_page_count(pdf_path) == expected_pages, f"Unexpected page count in {pdf_path.name}"

    assert FIG_MANIFEST.is_file()
    manifest = json.loads(FIG_MANIFEST.read_text(encoding="utf-8"))
    assert manifest["figure_count"] == 21
    langs = [entry["lang"] for entry in manifest["figures"]]
    assert langs.count("fr") == 9 and langs.count("en") == 12
    for entry in manifest["figures"]:
        pdf_p = REPO_ROOT / entry["pdf"]
        png_p = REPO_ROOT / entry["png"]
        assert pdf_p.is_file() and pdf_p.stat().st_size > 10_000
        assert png_p.is_file() and png_p.stat().st_size > 80_000
        assert _sha256(pdf_p) == entry["pdf_sha256"]
        assert _sha256(png_p) == entry["png_sha256"]


def test_lexical_hygiene_and_negative_control_nc_w14_01() -> None:
    for tex_path in (
        FOUNDATIONAL_TEX_FR,
        FOUNDATIONAL_TEX_EN,
        EXPERIMENTAL_TEX_FR,
        EXPERIMENTAL_TEX_EN,
    ):
        txt = tex_path.read_text(encoding="utf-8")
        hits = [m.group(0) for m in FORBIDDEN_LEXICAL_RE.finditer(txt)]
        assert not hits, f"Forbidden lexical terms in {tex_path.name}: {hits}"

    # Negative control NC-W14-01: detector must catch every forbidden class (FR + EN, UTF-8 + LaTeX-escaped)
    for bad_sample in (
        "preuve avec z\\'ero axiome",
        "preuve avec zéro axiome",
        "proof with zero axioms",
        "circuit enti\\`erement v\\'erifi\\'e",
        "circuit fully verified",
        "ceci garantit le seuil",
        "this guarantees the threshold",
        "prouve l'avantage quantique",
        "proves quantum advantage",
    ):
        assert FORBIDDEN_LEXICAL_RE.search(bad_sample) is not None


def _assert_verbatim_lean_identifiers(f_txt: str, lean_corpus: str, label: str) -> None:
    non_lean_tokens = {"TEMP_AND", "mid_top12"}
    texttt_snake = {
        m.group(1).replace(r"\_", "_")
        for m in re.finditer(r"\\texttt\{([A-Za-z0-9_.\\-]+)\}", f_txt)
        if r"\_" in m.group(1)
    }
    checked_lean_decls = 0
    for tok in sorted(texttt_snake):
        if tok in non_lean_tokens or tok.endswith((".lean", ".py", ".json", ".v")):
            continue
        if tok.startswith("OAI."):
            assert tok in lean_corpus, f"[{label}] External A-cond identifier {tok} missing from lean/CatCircuits"
            continue
        short = tok.split(".")[-1]
        assert (
            re.search(rf"\b(?:theorem|lemma|def|abbrev|structure|inductive)\s+{re.escape(short)}\b", lean_corpus)
            is not None
        ), f"[{label}] Cited Lean 4 declaration {tok} not found verbatim in lean/CatCircuits/*.lean"
        checked_lean_decls += 1
    assert checked_lean_decls >= 110, f"[{label}] Expected >= 110 verified Lean identifiers, got {checked_lean_decls}"

    for lst_thm in re.findall(r"^\s*theorem\s+([A-Za-z0-9_']+)\b", f_txt, flags=re.MULTILINE):
        assert (
            re.search(rf"\btheorem\s+{re.escape(lst_thm)}\b", lean_corpus) is not None
        ), f"[{label}] lstlisting theorem {lst_thm} not found verbatim in lean/CatCircuits/*.lean"


def test_exact_metric_alignment_with_lean4_and_sealed_receipts() -> None:
    f_fr = FOUNDATIONAL_TEX_FR.read_text(encoding="utf-8")
    f_en = FOUNDATIONAL_TEX_EN.read_text(encoding="utf-8")
    e_fr = EXPERIMENTAL_TEX_FR.read_text(encoding="utf-8")
    e_en = EXPERIMENTAL_TEX_EN.read_text(encoding="utf-8")

    lean_files = sorted((REPO_ROOT / "lean" / "CatCircuits").glob("*.lean"))
    assert len(lean_files) == 19
    lean_corpus = "\n".join(p.read_text(encoding="utf-8") for p in lean_files)
    total_lean_lines = sum(len(p.read_text(encoding="utf-8").splitlines()) for p in lean_files)
    assert total_lean_lines == 11032
    formatted_lines = f"{total_lean_lines // 1000}\\,{total_lean_lines % 1000:03d}"
    assert formatted_lines in f_fr and formatted_lines in f_en

    lock_data = json.loads((REPO_ROOT / "lean" / "docs" / "statement_lock.json").read_text(encoding="utf-8"))
    locked_total = sum(len(v) for v in lock_data.values())
    assert len(lock_data) == 17 and locked_total == 865
    for txt in (f_fr, f_en):
        assert "528" in txt and "865" in txt and "278" in txt
    for txt in (e_fr, e_en):
        assert "528" in txt

    _assert_verbatim_lean_identifiers(f_fr, lean_corpus, "FR-Foundational")
    _assert_verbatim_lean_identifiers(f_en, lean_corpus, "EN-Foundational")

    shard_metas = sorted((REPO_ROOT / "solvers" / "quantumlm_loop" / "shards").glob("*.sha256.json"))
    assert len(shard_metas) == 10
    total_triples = 0
    for p in shard_metas:
        meta = json.loads(p.read_text(encoding="utf-8"))
        total_triples += meta["sealed_records_count"]
        sha16 = meta["shard_sha256"][:16]
        assert sha16 in e_fr, f"Shard {p.name} 16-char SHA-256 prefix {sha16} missing from FR Experimental Monograph"
        assert sha16 in e_en, f"Shard {p.name} 16-char SHA-256 prefix {sha16} missing from EN Experimental Monograph"
    assert total_triples == 136
    assert "136" in e_fr and "136" in e_en

    for token in (
        "45{,}79",
        "20{,}094",
        "19{,}67",
        "3\\,248",
        "1\\,596",
        "1\\,730",
        "67\\,108\\,863",
        "0{,}1899",
        "0{,}2014",
        "222{,}76",
        "93{,}68",
        "873{,}06",
        "54{,}38",
        "54{,}74",
        "0{,}7813",
        "0{,}8125",
        "0{,}6836",
        "0{,}7324",
        "43{,}7904",
        "6{,}9689",
        "508{,}39",
        "12{,}1108",
        "6{,}6296",
        "0{,}129603",
    ):
        assert token in e_fr, f"Missing exact verified FR metric {token}"

    for token in (
        "45.79",
        "20.094",
        "19.67",
        "3\\,248",
        "1\\,596",
        "1\\,730",
        "67\\,108\\,863",
        "0.1899",
        "0.2014",
        "222.76",
        "93.68",
        "873.06",
        "54.38",
        "54.74",
        "0.7813",
        "0.8125",
        "0.6836",
        "0.7324",
        "43.7904",
        "6.9689",
        "508.39",
        "12.1108",
        "6.6296",
        "0.129603",
    ):
        assert token in e_en, f"Missing exact verified EN metric {token}"


def test_offline_zenodo_staging_and_hpub_lock_nc_w14_02() -> None:
    subprocess.run(
        [sys.executable, str(PAPER_DIR / "zenodo_stage_and_deposit.py"), "--stage-only"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    manifest = json.loads((PAPER_DIR / "dist" / "zenodo_staging_manifest.json").read_text(encoding="utf-8"))
    assert manifest["published_to_zenodo"] is False
    assert manifest["network_requests_performed"] == 0
    staged_names = {entry["filename"] for entry in manifest["files"]}
    assert len(staged_names) == 40
    for expected_pdf in (
        "article_fondateur_quantum_frustration_lean4_fr.pdf",
        "article_experimentation_resultats_e2e_fr.pdf",
        "foundational_monograph_frustration_quantum_lean4_en.pdf",
        "experimental_validation_monograph_e2e_en.pdf",
    ):
        assert expected_pdf in staged_names

    # Negative control NC-W14-02: --upload-draft without SOCRATE_HPUB_APPROVED=1 must fail closed
    env_no_hpub = {k: v for k, v in os.environ.items() if k != "SOCRATE_HPUB_APPROVED"}
    blocked = subprocess.run(
        [sys.executable, str(PAPER_DIR / "zenodo_stage_and_deposit.py"), "--upload-draft", "--sandbox"],
        cwd=str(REPO_ROOT),
        env=env_no_hpub,
        capture_output=True,
        text=True,
    )
    assert blocked.returncode != 0
