#!/usr/bin/env python3
"""Offline Zenodo staging and optional H-PUB-gated deposit helper for bilingual FR/EN articles.

Safety rules (`AGENTS.md` Rule 9 — `H-PUB`):
1. By default (`--stage-only`), this script operates **100% offline**: it makes ZERO outbound HTTP
   calls, never prints secret values, and assembles a SHA-256-sealed Zenodo bundle in
   `paper/dist/zenodo_staged_bundle_v1/` alongside `paper/dist/zenodo_staging_manifest.json`.
2. It detects whether a Zenodo API token environment variable (`ZENODO_TOKEN`,
   `ZENODO_ACCESS_TOKEN`, or `ZENODO_SANDBOX_TOKEN`) is present in `os.environ` and reports ONLY
   the variable name (never its value or length).
3. Network upload (`--upload-draft` or `--publish`) is hard-locked behind BOTH:
   - explicit CLI opt-in (`--upload-draft` or `--publish`), AND
   - explicit human gate variable `SOCRATE_HPUB_APPROVED=1` in `os.environ`.
   Even with `--upload-draft` + `SOCRATE_HPUB_APPROVED=1`, the deposition remains an UNPUBLISHED
   Zenodo draft unless `--publish` is also explicitly passed by the human owner.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import urllib.error
import urllib.request


PAPER_DIR = Path(__file__).resolve().parent
REPO_ROOT = PAPER_DIR.parent
DIST_DIR = PAPER_DIR / "dist"
BUNDLE_DIR = DIST_DIR / "zenodo_staged_bundle_v1"

TOKEN_ENV_PRIORITY = (
    "ZENODO_TOKEN",
    "ZENODO_ACCESS_TOKEN",
    "ZENODO_SANDBOX_TOKEN",
)

REQUIRED_STAGED_ARTIFACTS: tuple[tuple[str, Path], ...] = (
    ("astrolabe_frustration_quantum_fr.pdf", PAPER_DIR / "fr" / "astrolabe_frustration_quantum_fr.pdf"),
    ("astrolabe_frustration_quantum_fr.tex", PAPER_DIR / "fr" / "astrolabe_frustration_quantum_fr.tex"),
    ("ARTICLE_FR.md", PAPER_DIR / "fr" / "ARTICLE_FR.md"),
    ("astrolabe_frustration_quantum_en.pdf", PAPER_DIR / "en" / "astrolabe_frustration_quantum_en.pdf"),
    ("astrolabe_frustration_quantum_en.tex", PAPER_DIR / "en" / "astrolabe_frustration_quantum_en.tex"),
    ("ARTICLE_EN.md", PAPER_DIR / "en" / "ARTICLE_EN.md"),
    (
        "article_fondateur_quantum_frustration_lean4_fr.pdf",
        PAPER_DIR / "foundational" / "article_fondateur_quantum_frustration_lean4_fr.pdf",
    ),
    (
        "article_fondateur_quantum_frustration_lean4_fr.tex",
        PAPER_DIR / "foundational" / "article_fondateur_quantum_frustration_lean4_fr.tex",
    ),
    (
        "article_experimentation_resultats_e2e_fr.pdf",
        PAPER_DIR / "experimental" / "article_experimentation_resultats_e2e_fr.pdf",
    ),
    (
        "article_experimentation_resultats_e2e_fr.tex",
        PAPER_DIR / "experimental" / "article_experimentation_resultats_e2e_fr.tex",
    ),
    (
        "foundational_monograph_frustration_quantum_lean4_en.pdf",
        PAPER_DIR / "foundational" / "foundational_monograph_frustration_quantum_lean4_en.pdf",
    ),
    (
        "foundational_monograph_frustration_quantum_lean4_en.tex",
        PAPER_DIR / "foundational" / "foundational_monograph_frustration_quantum_lean4_en.tex",
    ),
    (
        "experimental_validation_monograph_e2e_en.pdf",
        PAPER_DIR / "experimental" / "experimental_validation_monograph_e2e_en.pdf",
    ),
    (
        "experimental_validation_monograph_e2e_en.tex",
        PAPER_DIR / "experimental" / "experimental_validation_monograph_e2e_en.tex",
    ),
    ("figures_manifest.sha256.json", PAPER_DIR / "figures" / "figures_manifest.sha256.json"),
    (".zenodo.json", PAPER_DIR / ".zenodo.json"),
    (
        "01_niveau1_8_tranches_temporelles.png",
        REPO_ROOT / "solvers" / "astrolabe_qec" / "figures" / "01_niveau1_8_tranches_temporelles.png",
    ),
    (
        "02_pipeline_fpga_tapis_roulant_e8.png",
        REPO_ROOT / "solvers" / "astrolabe_qec" / "figures" / "02_pipeline_fpga_tapis_roulant_e8.png",
    ),
    (
        "03_triade_H8_Steane_E8_et_dualite_He4.png",
        REPO_ROOT / "solvers" / "astrolabe_qec" / "figures" / "03_triade_H8_Steane_E8_et_dualite_He4.png",
    ),
    ("fig_F1_epistemic_architecture_and_lean4_15modules.png", PAPER_DIR / "figures" / "fig_F1_epistemic_architecture_and_lean4_15modules.png"),
    ("fig_F2_dual_scale_lattices_and_symplectic_obstruction.png", PAPER_DIR / "figures" / "fig_F2_dual_scale_lattices_and_symplectic_obstruction.png"),
    ("fig_F3_frustration_bridge_niemeier24_and_pruning.png", PAPER_DIR / "figures" / "fig_F3_frustration_bridge_niemeier24_and_pruning.png"),
    ("fig_F4_quantum_circuits_formal_triad_diagram.png", PAPER_DIR / "figures" / "fig_F4_quantum_circuits_formal_triad_diagram.png"),
    ("fig_E1_fpga_dual_vendor_and_nvqlink_ca_stream.png", PAPER_DIR / "figures" / "fig_E1_fpga_dual_vendor_and_nvqlink_ca_stream.png"),
    ("fig_E2_anb_minimax_dislou_schur_and_quantics.png", PAPER_DIR / "figures" / "fig_E2_anb_minimax_dislou_schur_and_quantics.png"),
    ("fig_E3_kickmix_kaggle_and_eth25_wigner_tomography.png", PAPER_DIR / "figures" / "fig_E3_kickmix_kaggle_and_eth25_wigner_tomography.png"),
    ("fig_E4_jepa_quantumlm_ker_v0_and_6shards_loop.png", PAPER_DIR / "figures" / "fig_E4_jepa_quantumlm_ker_v0_and_6shards_loop.png"),
    ("fig_E5_four_domain_quantum_algorithms.png", PAPER_DIR / "figures" / "fig_E5_four_domain_quantum_algorithms.png"),
    ("fig_F1_epistemic_architecture_and_lean4_16modules_en.png", PAPER_DIR / "figures" / "en" / "fig_F1_epistemic_architecture_and_lean4_16modules_en.png"),
    ("fig_F2_dual_scale_lattices_and_symplectic_obstruction_en.png", PAPER_DIR / "figures" / "en" / "fig_F2_dual_scale_lattices_and_symplectic_obstruction_en.png"),
    ("fig_F3_frustration_bridge_niemeier24_and_pruning_en.png", PAPER_DIR / "figures" / "en" / "fig_F3_frustration_bridge_niemeier24_and_pruning_en.png"),
    ("fig_F4_quantum_circuits_formal_triad_diagram_en.png", PAPER_DIR / "figures" / "en" / "fig_F4_quantum_circuits_formal_triad_diagram_en.png"),
    ("fig_E1_fpga_dual_vendor_and_nvqlink_ca_stream_en.png", PAPER_DIR / "figures" / "en" / "fig_E1_fpga_dual_vendor_and_nvqlink_ca_stream_en.png"),
    ("fig_E2_anb_minimax_dislou_schur_and_quantics_en.png", PAPER_DIR / "figures" / "en" / "fig_E2_anb_minimax_dislou_schur_and_quantics_en.png"),
    ("fig_E3_kickmix_kaggle_and_eth25_wigner_tomography_en.png", PAPER_DIR / "figures" / "en" / "fig_E3_kickmix_kaggle_and_eth25_wigner_tomography_en.png"),
    ("fig_E4_jepa_quantumlm_ker_v0_and_7shards_loop_en.png", PAPER_DIR / "figures" / "en" / "fig_E4_jepa_quantumlm_ker_v0_and_7shards_loop_en.png"),
    ("fig_E5_four_domain_quantum_algorithms_en.png", PAPER_DIR / "figures" / "en" / "fig_E5_four_domain_quantum_algorithms_en.png"),
    ("fig_S1_triad_he4_steane_h8_e8_en.png", PAPER_DIR / "figures" / "en" / "fig_S1_triad_he4_steane_h8_e8_en.png"),
    ("fig_S2_rtl_2stage_pipeline_e8_en.png", PAPER_DIR / "figures" / "en" / "fig_S2_rtl_2stage_pipeline_e8_en.png"),
    ("fig_S3_temporal8_glitch_and_jump_en.png", PAPER_DIR / "figures" / "en" / "fig_S3_temporal8_glitch_and_jump_en.png"),
)


def detect_token_env_name() -> str | None:
    """Return the first set Zenodo token environment variable name without reading/logging its secret."""
    for env_name in TOKEN_ENV_PRIORITY:
        val = os.environ.get(env_name)
        if val and val.strip():
            return env_name
    return None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def stage_local_bundle() -> dict[str, object]:
    """Assemble and verify the bilingual Zenodo archive offline (zero network calls)."""
    missing = [str(src) for _, src in REQUIRED_STAGED_ARTIFACTS if not src.is_file() or src.stat().st_size == 0]
    if missing:
        raise FileNotFoundError(f"Missing or empty required Zenodo bundle files: {missing}")

    BUNDLE_DIR.mkdir(parents=True, exist_ok=True)
    staged_entries: list[dict[str, object]] = []
    sha_lines: list[str] = []

    for target_name, src_path in REQUIRED_STAGED_ARTIFACTS:
        dst_path = BUNDLE_DIR / target_name
        shutil.copy2(src_path, dst_path)
        digest = sha256_file(dst_path)
        size_bytes = dst_path.stat().st_size
        staged_entries.append(
            {
                "filename": target_name,
                "relative_source": str(src_path.relative_to(REPO_ROOT)),
                "size_bytes": size_bytes,
                "sha256": digest,
            }
        )
        sha_lines.append(f"{digest}  {target_name}")

    sha_sums_path = BUNDLE_DIR / "SHA256SUMS.txt"
    sha_sums_path.write_text("\n".join(sha_lines) + "\n", encoding="utf-8")
    bundle_manifest_sha256 = sha256_file(sha_sums_path)

    detected_env = detect_token_env_name()
    metadata = json.loads((PAPER_DIR / ".zenodo.json").read_text(encoding="utf-8"))

    manifest: dict[str, object] = {
        "bundle_id": "socrateai_qc_bilingual_article_v1",
        "mode": "offline_staged_only",
        "published_to_zenodo": False,
        "network_requests_performed": 0,
        "human_gate_required_for_upload": "H-PUB (SOCRATE_HPUB_APPROVED=1)",
        "zenodo_token_env_candidates": list(TOKEN_ENV_PRIORITY),
        "zenodo_token_env_detected_in_current_shell": detected_env,
        "bundle_directory": str(BUNDLE_DIR.relative_to(REPO_ROOT)),
        "sha256sums_file": str(sha_sums_path.relative_to(REPO_ROOT)),
        "sha256sums_digest": bundle_manifest_sha256,
        "title": metadata["title"],
        "license": metadata["license"],
        "files": staged_entries,
        "local_owner_commands_when_ready": {
            "verify_offline_bundle": "python3 paper/zenodo_stage_and_deposit.py --stage-only",
            "upload_unpublished_draft_sandbox": (
                "SOCRATE_HPUB_APPROVED=1 python3 paper/zenodo_stage_and_deposit.py --upload-draft --sandbox"
            ),
            "upload_unpublished_draft_production": (
                "SOCRATE_HPUB_APPROVED=1 python3 paper/zenodo_stage_and_deposit.py --upload-draft"
            ),
        },
    }
    manifest_path = DIST_DIR / "zenodo_staging_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def _zenodo_json_request(
    method: str,
    url: str,
    token: str,
    payload: dict[str, object] | None = None,
) -> dict[str, object]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _zenodo_bucket_put(bucket_url: str, filename: str, file_path: Path, token: str) -> dict[str, object]:
    raw = file_path.read_bytes()
    req = urllib.request.Request(f"{bucket_url}/{filename}", data=raw, method="PUT")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Content-Type", "application/octet-stream")
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.loads(resp.read().decode("utf-8"))


def upload_to_zenodo(manifest: dict[str, object], *, sandbox: bool, publish: bool) -> dict[str, object]:
    """Upload staged bundle to Zenodo using environment-variable token (strictly H-PUB gated)."""
    if os.environ.get("SOCRATE_HPUB_APPROVED") != "1":
        raise PermissionError(
            "H-PUB gate locked: refusing outbound Zenodo API request because SOCRATE_HPUB_APPROVED!=1. "
            "Use --stage-only (default) until explicit human publication approval."
        )

    env_name = "ZENODO_SANDBOX_TOKEN" if sandbox and os.environ.get("ZENODO_SANDBOX_TOKEN") else detect_token_env_name()
    if not env_name:
        raise RuntimeError(
            f"No Zenodo API token found in environment variables {TOKEN_ENV_PRIORITY}. "
            "Export ZENODO_TOKEN in your shell environment (never commit tokens to git)."
        )
    token = os.environ[env_name].strip()
    base_api = "https://sandbox.zenodo.org/api" if sandbox else "https://zenodo.org/api"
    metadata = json.loads((PAPER_DIR / ".zenodo.json").read_text(encoding="utf-8"))

    dep = _zenodo_json_request(
        "POST",
        f"{base_api}/deposit/depositions",
        token,
        payload={"metadata": metadata},
    )
    dep_id = dep["id"]
    bucket_url = dep["links"]["bucket"]

    uploaded: list[dict[str, object]] = []
    for entry in manifest["files"]:  # type: ignore[index]
        fname = str(entry["filename"])
        if fname == ".zenodo.json":
            continue
        res = _zenodo_bucket_put(bucket_url, fname, BUNDLE_DIR / fname, token)
        uploaded.append({"filename": fname, "checksum": res.get("checksum"), "size": res.get("filesize")})

    state = "unpublished_draft"
    doi = dep.get("metadata", {}).get("prereserve_doi", {}).get("doi")
    html_url = dep.get("links", {}).get("latest_draft_html") or dep.get("links", {}).get("html")

    if publish:
        pub_dep = _zenodo_json_request(
            "POST",
            f"{base_api}/deposit/depositions/{dep_id}/actions/publish",
            token,
        )
        state = "published"
        doi = pub_dep.get("doi", doi)
        html_url = pub_dep.get("links", {}).get("record_html", html_url)

    receipt = {
        "deposition_id": dep_id,
        "sandbox": sandbox,
        "state": state,
        "published_to_zenodo": bool(publish),
        "token_env_var_used": env_name,
        "prereserved_or_minted_doi": doi,
        "url": html_url,
        "uploaded_files": uploaded,
    }
    out_file = DIST_DIR / ("zenodo_sandbox_receipt.json" if sandbox else "zenodo_deposit_receipt.json")
    out_file.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--stage-only",
        action="store_true",
        default=True,
        help="Default: build and verify the local Zenodo bundle offline with zero network calls.",
    )
    mode.add_argument(
        "--upload-draft",
        action="store_true",
        help="Upload an UNPUBLISHED Zenodo draft using ZENODO_TOKEN from env (requires SOCRATE_HPUB_APPROVED=1).",
    )
    mode.add_argument(
        "--publish",
        action="store_true",
        help="Upload AND mint DOI on Zenodo using ZENODO_TOKEN from env (requires SOCRATE_HPUB_APPROVED=1).",
    )
    parser.add_argument(
        "--sandbox",
        action="store_true",
        help="Target sandbox.zenodo.org instead of zenodo.org when uploading a draft.",
    )
    args = parser.parse_args()

    manifest = stage_local_bundle()
    if not args.upload_draft and not args.publish:
        print(json.dumps(manifest, indent=2, sort_keys=True))
        return 0

    try:
        receipt = upload_to_zenodo(manifest, sandbox=args.sandbox, publish=args.publish)
    except (PermissionError, RuntimeError, urllib.error.URLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
