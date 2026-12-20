# Tier & Receipt Hygiene Audit Registry — 2026-12-20

- **Machine-readable twin:** [`TIER_AND_RECEIPT_AUDIT_2026-12-20.json`](TIER_AND_RECEIPT_AUDIT_2026-12-20.json) (+ `.sha256`).
- **Policy:** Non-rewriting sibling record (`AGENTS.md` Rules 3 & 5). No original archived receipt was edited, and no tier is promoted here. Every downgrade recommendation is **`proposed tier N (awaiting H-TIER)`**.
- **Sources:** [`CERTIFICATE_REPLAY_2026-12-20.md`](CERTIFICATE_REPLAY_2026-12-20.md), [`LEAN_CERTIFICATE_REPLAY_2026-12-20.md`](LEAN_CERTIFICATE_REPLAY_2026-12-20.md), and `python3 scripts/receipt_hygiene_check.py --audit-repo`.

## 1. Five receipt families where the "B" half of "B / N" is unsupported (P16)

| Family | Stated | Proposed reading (awaiting `H-TIER`) | Basis |
|---|---|---|---|
| `astrolabe_qec` (W13 NVQLink, W15 Elevator/burst, QC4-P4 LDPC-cat BP, `rtl/*_fpga_report.json`, `axes12`, `felis_40cat_gudhi`, `temporal8`) | B / N [Tier X] | **N [Tier X]** | Monte-Carlo / f64 / EDA flow; no `flint`/`Fraction`/`mpmath`/interval code detected. |
| Kickmix Kaggle E2E, ETH25 Wigner tomography, `alice_bob_60s_demo` | B / N | **N** | f64 pipelines; self-seals check integrity only. |
| QC3 AUROC reports (`w7`, `w16`, `w17`, `honest_auroc_loop`) | B / N | **N** | Pure-f64 statistics (Mann–Whitney vs trapezoid). |
| W18 four-domain algorithms (excluding LLL) | B / N | **N** (LLL sub-claim unreplayed) | Exact `Fraction` appears only in LLL. |
| QC2-P5 Quantics/Krylov scaling (excluding Arb no-jump enclosure) | B / N | **N** (Arb enclosure unreplayed) | `acb_mat` Arb applies only to the no-jump survival enclosure. |

## 2. Rejected non-GPU receipts (`scripts/gpu_receipt_check.py` exits 1)
- `solvers/quantumlm_loop/out_agora_t4_quantum_gpu_receipt.json` (`cpu_smoke`, `cuda_active: false`, 0 VRAM, `elapsed*` unsealed).
- `solvers/quantumlm_loop/out_t4_overnight_smoke_receipt.json` (`dry_run_cpu_smoke_verified`, `vram_ceiling_gb` is a plan limit, `elapsed*` unsealed).

## 3. Unarmed VM auto-stop receipts (`scripts/receipt_hygiene_check.py --autostop` exits 1)
All three archived CPU receipts record `autostop_armed: false` (local devbox dry-run windows, not cloud VM poweroff evidence under Rule 10):
- `verification/loop_2h/latest_vm_autostop_cpu_receipt.json`
- `solvers/astrolabe_qec/bench_alice_bob/vm_autostop_cpu_receipt.json`
- `verification/daily/2026-12-15_vm_autostop_cpu_receipt.json`

## 4. Stale / unlocked metadata (informational, owner review)
- `verification/daily/latest_daily_loop_receipt.json`: records an older 10-file Zenodo digest (`c7e3cdda297c…`) while `paper/dist/zenodo_staging_manifest.json` lists 40 files (`f373e67ea9d7…`, `published_to_zenodo: false`). Detected as warning by `scripts/receipt_hygiene_check.py --zenodo-consistency`.
- `lean/docs/statement_lock.json`: 17 modules / 865 declarations locked and OK; `CatCircuits/DelayedMBU.lean`, `CatCircuits/GatedImageCM.lean`, and root `CatCircuits.lean` are reported `UNLOCKED` — awaiting human statement review before running `statement_lock.py --update`.
