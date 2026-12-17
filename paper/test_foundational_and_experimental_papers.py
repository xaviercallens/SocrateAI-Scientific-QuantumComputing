"""Verification Suite #22 (`QC-W14-MONOGRAPHS-V2`): Foundational & Experimental Monographs, Figures & H-PUB Gate."""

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

FOUNDATIONAL_TEX = PAPER_DIR / "foundational" / "article_fondateur_quantum_frustration_lean4_fr.tex"
FOUNDATIONAL_PDF = PAPER_DIR / "foundational" / "article_fondateur_quantum_frustration_lean4_fr.pdf"
EXPERIMENTAL_TEX = PAPER_DIR / "experimental" / "article_experimentation_resultats_e2e_fr.tex"
EXPERIMENTAL_PDF = PAPER_DIR / "experimental" / "article_experimentation_resultats_e2e_fr.pdf"
FIG_MANIFEST = PAPER_DIR / "figures" / "figures_manifest.sha256.json"

_E_ACUTE = r"(?:é|e|\\'e|\\'\{e\})"
_E_GRAVE = r"(?:è|e|\\`e|\\`\{e\})"
FORBIDDEN_LEXICAL_RE = re.compile(
    rf"(z{_E_ACUTE}ro axiomes?|zero axioms?|enti{_E_GRAVE}rement v{_E_ACUTE}rifi{_E_ACUTE}s?|fully verified|"
    r"prouve l['’]avantage quantique|proves quantum advantage|\bgarant[a-z]*\b)",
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


def test_compiled_pdfs_and_8_figures_integrity() -> None:
    assert FOUNDATIONAL_PDF.is_file() and FOUNDATIONAL_PDF.stat().st_size > 500_000
    assert EXPERIMENTAL_PDF.is_file() and EXPERIMENTAL_PDF.stat().st_size > 500_000
    assert _pdf_page_count(FOUNDATIONAL_PDF) == 16
    assert _pdf_page_count(EXPERIMENTAL_PDF) == 13

    assert FIG_MANIFEST.is_file()
    manifest = json.loads(FIG_MANIFEST.read_text(encoding="utf-8"))
    assert manifest["figure_count"] == 8
    for entry in manifest["figures"]:
        pdf_p = REPO_ROOT / entry["pdf"]
        png_p = REPO_ROOT / entry["png"]
        assert pdf_p.is_file() and pdf_p.stat().st_size > 10_000
        assert png_p.is_file() and png_p.stat().st_size > 80_000
        assert _sha256(pdf_p) == entry["pdf_sha256"]
        assert _sha256(png_p) == entry["png_sha256"]


def test_lexical_hygiene_and_negative_control_nc_w14_01() -> None:
    for tex_path in (FOUNDATIONAL_TEX, EXPERIMENTAL_TEX):
        txt = tex_path.read_text(encoding="utf-8")
        hits = [m.group(0) for m in FORBIDDEN_LEXICAL_RE.finditer(txt)]
        assert not hits, f"Forbidden lexical terms in {tex_path.name}: {hits}"

    # Negative control NC-W14-01: detector must catch every forbidden class (UTF-8 and LaTeX-escaped)
    for bad_sample in (
        "preuve avec z\\'ero axiome",
        "preuve avec zéro axiome",
        "circuit enti\\`erement v\\'erifi\\'e",
        "circuit fully verified",
        "ceci garantit le seuil",
        "prouve l'avantage quantique",
    ):
        assert FORBIDDEN_LEXICAL_RE.search(bad_sample) is not None


def test_exact_metric_alignment_with_lean4_and_sealed_receipts() -> None:
    f_txt = FOUNDATIONAL_TEX.read_text(encoding="utf-8")
    e_txt = EXPERIMENTAL_TEX.read_text(encoding="utf-8")

    lean_files = sorted((REPO_ROOT / "lean" / "CatCircuits").glob("*.lean"))
    assert len(lean_files) == 15
    lean_corpus = "\n".join(p.read_text(encoding="utf-8") for p in lean_files)
    total_lean_lines = sum(len(p.read_text(encoding="utf-8").splitlines()) for p in lean_files)
    assert f"{total_lean_lines // 1000}\\,{total_lean_lines % 1000:03d}" in f_txt

    lock_data = json.loads((REPO_ROOT / "lean" / "docs" / "statement_lock.json").read_text(encoding="utf-8"))
    locked_total = sum(len(v) for v in lock_data.values())
    assert locked_total == 623
    assert "409" in f_txt and "623" in f_txt
    assert "409" in e_txt

    # Every snake_case Lean 4 declaration cited via \texttt{...} or lstlisting must exist verbatim in lean/CatCircuits/*.lean
    non_lean_tokens = {"TEMP_AND", "mid_top12"}
    texttt_snake = {
        m.group(1).replace(r"\_", "_")
        for m in re.finditer(r"\\texttt\{([A-Za-z0-9_.\\-]+)\}", f_txt)
        if r"\_" in m.group(1)
    }
    checked_lean_decls = 0
    for tok in sorted(texttt_snake):
        if tok in non_lean_tokens or tok.endswith((".lean", ".py", ".json")):
            continue
        if tok.startswith("OAI."):
            assert tok in lean_corpus, f"External A-cond identifier {tok} missing from lean/CatCircuits"
            continue
        short = tok.split(".")[-1]
        assert (
            re.search(rf"\b(?:theorem|lemma|def|abbrev|structure|inductive)\s+{re.escape(short)}\b", lean_corpus)
            is not None
        ), f"Cited Lean 4 declaration {tok} not found verbatim in lean/CatCircuits/*.lean"
        checked_lean_decls += 1
    assert checked_lean_decls >= 65

    for lst_thm in re.findall(r"^\s*theorem\s+([A-Za-z0-9_']+)\b", f_txt, flags=re.MULTILINE):
        assert (
            re.search(rf"\btheorem\s+{re.escape(lst_thm)}\b", lean_corpus) is not None
        ), f"lstlisting theorem {lst_thm} not found verbatim in lean/CatCircuits/*.lean"

    shard_metas = sorted((REPO_ROOT / "solvers" / "quantumlm_loop" / "shards").glob("*.sha256.json"))
    assert len(shard_metas) == 6
    total_triples = 0
    for p in shard_metas:
        meta = json.loads(p.read_text(encoding="utf-8"))
        total_triples += meta["sealed_records_count"]
        sha16 = meta["shard_sha256"][:16]
        assert sha16 in e_txt, f"Shard {p.name} 16-char SHA-256 prefix {sha16} missing from Experimental Monograph"
    assert total_triples == 88
    assert "88" in e_txt

    for token in (
        "45{,}79",
        "3\\,248",
        "67\\,108\\,863",
        "1{,}0429",
        "19{,}82",
        "0{,}1593",
        "97{,}32",
        "0{,}1899",
        "63{,}63",
        "873{,}06",
        "57{,}12",
    ):
        assert token in e_txt, f"Missing exact verified metric {token} in experimental monograph"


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
    assert "article_fondateur_quantum_frustration_lean4_fr.pdf" in staged_names
    assert "article_experimentation_resultats_e2e_fr.pdf" in staged_names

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
