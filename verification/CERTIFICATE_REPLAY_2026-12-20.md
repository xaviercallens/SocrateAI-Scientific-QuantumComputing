# Certificate replay — SHA-256 seals, Arb / exact-rational certificates, reproducibility receipts

- **Date:** 2026-12-20 (UTC 16:21–16:35) · **Branch:** `feat/audit-gates-implementation` (HEAD `b1ac28c`, working tree dirty — see §1.3)
- **Role:** `T1-Verifier` (Rule 2: second path, no reuse of the producer's checker). No file existing in the repo was edited; no commit/push; nothing external.
- **Machine-readable twin:** [`certificate_replay_2026-12-20.json`](certificate_replay_2026-12-20.json) (+ [`.sha256`](certificate_replay_2026-12-20.json.sha256)).
- **Verdict language:** every line is *proposed tier X (awaiting H-TIER)*; this report promotes nothing.

## 0. Headline

| Area | OK | MISMATCH | UNREPLAYABLE / not attempted |
|---|---|---|---|
| SHA-256 seals (final run, 16:28:56Z) | **266** | **0** | 0 missing targets |
| SHA-256 seals (first run 16:22–16:23Z, concurrent edits, see §1.3) | 255 | 8 zenodo-source + 2 T4 self-seals (all explained) | 1 (my own tool bug) |
| Arb / exact / numeric replays (R1–R9) | **9** | 0 | Julia timings, Yosys/nextpnr flows, GPU/T4, QPU, Lean (out of scope) |
| Tier-support findings (§4) | — | — | 5 "B/N" receipt families where the **B half is not supported** by replayable interval/exact arithmetic |

Notable discrepancies: (a) `paper/` was being edited/restaged by another agent during the run — the Zenodo manifest changed under me (§1.3); (b) the "latest" daily receipt carries a stale Zenodo digest/file count; (c) `out_agora_t4_quantum_gpu_receipt.json` is a CPU smoke, not GPU evidence; (d) two VM auto-stop receipts have `autostop_armed:false`; (e) two T4 receipts' self-seal silently excludes `elapsed*` fields; (f) many `proposed tier B / N` receipts are plain f64.

## 1. SHA-256 seals (second path: fresh `hashlib` script)

Script: [`certificate_replay_hashes_2026-12-20.py`](certificate_replay_hashes_2026-12-20.py) (stdlib `hashlib`/`json` only; no `sha256sum`, none of the repo's checkers). It enumerates every `*.sha256`, `SHA256SUMS.txt`, JSON manifest with target fields, and every JSON self-seal (`sha256_payload`, `artifact_sha256`, `report_sha256`, `receipt_sha256`: digest of the payload minus that field, trying 7 canonicalisations), then recomputes.

### 1.1 Final result (266 checks, all OK)

| Family | Checks | Result |
|---|---|---|
| `.sha256` sidecars with filename (`external_brief/*`, `verification/*`, `solvers/astrolabe_qec/**`) | 8 | OK |
| bare-hash sidecars (`solvers/error_benchmark/out_*.sha256`; target inferred from name) | 3 | OK (inferred `.json`) |
| `figures_manifest.sha256.json` (repo + staged copy, 21 figures × pdf/png) | 84 | OK |
| `zenodo_staging_manifest.json` source files / staged files / `SHA256SUMS.txt` lines / digest of SHA256SUMS | 40 / 40 / 40 / 1 | OK (against the **current, re-staged** manifest) |
| quantumlm_loop shard / catalog / `*.sha256.json` manifests, `source_catalog_sha256` | 15 | OK |
| `rtl_sha256` in FPGA reports, `q1_sha256`/`ood_w5_sha256` in T4 receipts | 8 | OK (matched to the real `.v` / task catalogues) |
| JSON self-seals | 24 | OK (22 use compact-sorted-JSON or indent-2-sorted; **2 only after excluding `elapsed*` keys**, §4) |
| cross-refs `wave8/9_sealed_report_sha256_preserved` | 3 | OK (equal the self-seal of an archived report) |

### 1.2 External-brief seals specifically
`external_brief/reproducibility_receipt.sha256` = `213c6a35…ec54f` and `noise_robustness_receipt.sha256` = `a9194e30…1a11f`: both OK, and both receipts **regenerate byte-identically** (§2, R7/R8). `verification/ext_noise_verifier_receipt*.json(.sha256)` OK.

### 1.3 Transient MISMATCHes seen in the first run (honest record)
The tree was not stable while I worked (another agent was running LaTeX builds and the Zenodo re-staging; `git status` showed `paper/**` and `paper/dist/zenodo_staging_manifest.json` as `M` at 16:24, plus `LL.md`).

| Item (first run, 16:22–16:23Z) | Observation | Explanation |
|---|---|---|
| `zenodo_staging_manifest.json` `files[0,1,2,3,4,5,9,13].source` (the 8 `paper/{fr,en,experimental}` `.pdf/.tex/.md` files) | MISMATCH; first PDF hashed to `e3b0c442…` (empty file) | Sources were mid-rebuild/edited **after** the committed manifest. At **HEAD** all 40 manifest entries match their HEAD blobs ([`certificate_replay_head_zenodo_2026-12-20.py`](certificate_replay_head_zenodo_2026-12-20.py): 40/40 OK). Staged copies matched the *old* manifest. |
| Same manifest, later (16:24+) | all OK | Manifest was re-staged in the working tree with new hashes (e.g. FR PDF `8d01f90a…` → `3c5aa117…`) and `sha256sums_digest` `180275bb…` → `f373e67e…`. **The committed manifest (HEAD) is therefore stale w.r.t. the working tree; whoever commits must commit manifest + papers together.** `paper/dist/zenodo_staged_bundle_v1/` is `.gitignore`d, so staged copies are not verifiable from git. |
| `out_agora_t4_quantum_gpu_receipt.json`, `out_t4_overnight_smoke_receipt.json` self-seal | MISMATCH with my 7 canonicalisations | Producer excludes wall-clock `elapsed_*` from the hashed view (LL-17 style). Reproduced after adding that rule (compact-sorted and indent-2-sorted respectively). Consequence: the elapsed time is **unsealed**. |
| `q1_cpu_bootstrap_shard…::source_catalog_sha256` | MISSING-TARGET | My candidate filter was wrong (file is `amendment_q1_tasks.json`); fixed → OK (`5f18c3cf…`). Not a repo defect. |

### 1.4 Non-file digest discrepancy
`verification/daily/latest_daily_loop_receipt.json` (and the 2026-12-15 one) record Zenodo `sha256sums_digest = c7e3cdda…`, `file_count = 10`. The HEAD manifest lists 40 files with digest `180275bb…`; the working tree now has `f373e67e…`. The "latest" daily receipt describes an older 10-file bundle → **stale, discrepancy (informational)**.

## 2. Arb / exact / numeric replays (env: python-flint 0.9.0 in `/tmp/cr/venv`; replays run in `/tmp` copies so repo outputs were never overwritten)

| # | Certificate | Claim | Method of replay | Result | Verdict |
|---|---|---|---|---|---|
| R1 | `solvers/gated_envelope/out_qc1_p3_gated_envelope.json` (QC1-P3) | Arb-256 image-sum energies; A2 < Z2 < honeycomb strictly disjoint | re-ran `gated_envelope_arb.py` with flint 0.9.0 | **byte-identical** JSON | OK — Arb supports tier B |
| R2 | same, existing second path `verification/verify_gated_p3_independent.py` (mpmath-80, not written by me) | same | ran it on a HEAD copy | `all_checks_passed=true`; max \|mp80 − Arb-mid\| = 7.5e-07 (dipolar d=5; finite `r_cut=200` vs analytic tail) | OK |
| R3 | `solvers/bosonic_lattices/out_w2_bosonic_report.json` (QC2-P4 Q2-11) | Φ₆^{amb,Sp} ≥ 0.4846165308977309 > 0 (Arb); Siegel-H₃ regrets | re-ran `certify_6d_symplectic_obstruction` + seeded `optimize_siegel_h3…`; ran existing `verify_bosonic_w2_independent.py` | t₆ bound, regrets (6.5695 / 5.2755 / 2.6395), μ* 1.26040 identical; independent script PASS | OK — Q2-11 B-supported; Q2-12 is a seeded SciPy optimisation (= N/L, as labelled) |
| R4 | `solvers/leech_decoder/theta_bound_report.json` (Q5-05) | certified union bounds on ML block error for Leech, E8³, exact Z²⁴ | (a) re-ran `theta_bound_arb.py` → byte-identical JSON; (b) **own code** [`certificate_replay_theta_independent_2026-12-20.py`](certificate_replay_theta_independent_2026-12-20.py): coefficients via `E4³ − 720Δ`, `Δ=(E4³−E6²)/1728` in exact integers, mpmath-80 sums | for all 9 σ the k≤400 partial sums equal the archived upper bounds to full double precision, Z²⁴ matches; tail uses the cited Deligne bound (tier L) and was **not** re-derived | OK (finite part B; tail L) |
| R5 | `solvers/frustration_bridge/out_qc_bridge_1_report.json` A2 block | A2 shell function a(n)=r(n)/6 is multiplicative; Euler/Möbius defects exactly 0; μ₁..₆ = 1,0,−1,−1,0,0 | **own code** [`certificate_replay_a2_fraction_independent_2026-12-20.py`](certificate_replay_a2_fraction_independent_2026-12-20.py): brute-force lattice counting of x²+xy+y², exact `Fraction` Dirichlet inverse, n ≤ 256 | exact match (defects 0, μ list equal) | OK (A2 only; D4/E8/Niemeier/Leech/Krawczyk/pruning sub-claims **not** re-derived) |
| R6 | DiSLOU W3 (`solvers/dislou_schur`) | 256-bit Arb first-passage enclosures, Duhamel–Schur bounds | ran existing `verification/verify_dislou_w3_independent.py` (flint `acb_mat` + SciPy + QuTiP 5) on a HEAD copy | PASS; max \|Python − archived Julia\| layer-3 = 3.6e-15 | OK for the Arb part; **Julia not run** (Julia timings = N/L, unreplayed) |
| R7 | `external_brief/reproducibility_receipt.json` | stdlib-only live recomputation + cross-check of archived receipts | ran `reproduce_2_results.py` on a `git archive HEAD` copy (the script rewrites its receipt in place, so it was **not** run in the repo) | `receipt_sha256 = 213c6a357a7781d3e7cb2640bbf548d3394676634ede1b8c514690f4324ec54f` == sidecar; file byte-identical to HEAD | OK (tier N). Caveat: the script also reads archived receipts, so equality proves determinism + consistency, not independence of those inputs |
| R8 | `external_brief/noise_robustness_receipt.json` | in-silico E8 vs Z8 stress test | re-ran `noise_robustness_study.py` (21 s) in `/tmp` copy | regenerated sha256 `a9194e30…1a11f` == archived sidecar | OK (tier N, in-silico only, as labelled) |
| R9 | `solvers/gated_envelope/out_qc1_p6_arb_defect_relaxation.json` (QC1-P6) | Arb-256 + mpmath-100 dual-path A2 vacancy/5-7 relaxation | re-ran `arb_a2_defect_relaxation.py` (~8 min) | byte-identical JSON, `sha256_payload e405e6d8…`, max \|Arb − mp100\| 3.99e-73 | OK |

**Not replayable / not attempted** (stated plainly): Lean kernel artefacts (other audit); T4/GPU runs (no GPU; the repo's "GPU" receipts are CPU smokes); Julia-native DiSLOU runs; Yosys/nextpnr/iverilog FPGA flows and the quoted ns latencies; Dynamiqs/QPU; the D4/E8/Niemeier/Krawczyk parts of QC-BRIDGE-1; the Deligne tail of R4.

## 3. Reproducibility receipts (task item 3)
`external_brief/reproduce_2_results.py` → status `pass`, `documents_scanned=5`, `jargon_or_forbidden_hits=0`, receipt hash **matches** `reproducibility_receipt.sha256` (R7). The noise-robustness cross-check inside it recomputed two cells live and agreed with the archive.

## 4. Stated tier vs what could be replayed

| Receipt family | Stated | Finding |
|---|---|---|
| QC1-P3, QC1-P6, Q2-11, Q5-05 finite part | B | **Supported** (Arb replay byte-identical; P6 also mp100 dual-path). |
| QC-BRIDGE-1 | A/B/L/C mix | A2 exact-Fraction sub-claim supported (R5); other B sub-claims unreplayed. C items (Hecke-φ, 766/924) correctly labelled C. |
| `astrolabe_qec` W13 NVQLink stream, W15 Elevator/burst, QC4-P4 LDPC-cat BP, `rtl/*_fpga_report.json`, `axes12`, `felis_40cat_gudhi`, `temporal8_cat_benchmark` | proposed **B / N** [Tier X] | Producers contain no flint/Fraction/mpmath/interval code (static grep, **not replayed**): Monte-Carlo / f64 / EDA flow ⇒ N (Tier X) only. **B half unsupported** unless an exact-integer exhaustive argument is documented (RTL gate-vector equivalence might qualify; not replayed). |
| kickmix Kaggle E2E, ETH25 Wigner tomography (Dynamiqs/QuTiP/FISTA), `alice_bob_60s_demo` | proposed **B / N** | f64 pipelines; **B unsupported**. Self-seals OK (integrity only, not correctness). |
| QC3 AUROC reports (`w7`, `w16`, `w17`, `honest_auroc_loop`) | proposed **B / N** | pure-f64 statistics (producer's Mann–Whitney vs trapezoid dual path); **B unsupported**; N only. |
| W18 four-domain algorithms | proposed B / N | exact `Fraction` only for LLL; rest f64. B at most for the LLL sub-claim (unreplayed). |
| QC2-P5 Quantics/Krylov | proposed B / N | `acb_mat` Arb for the no-jump survival enclosure only; scaling is f64 ⇒ N (unreplayed). |
| `out_agora_t4_quantum_gpu_receipt.json` | "GPU receipt" | `device_executed=cpu_smoke`, `cuda_active=false`, all VRAM telemetry 0 ⇒ **not GPU evidence**; likewise `out_t4_overnight_smoke_receipt.json` (`dry_run_cpu_smoke_verified`). |
| `verification/loop_2h/latest_vm_autostop_cpu_receipt.json`, `…/bench_alice_bob/vm_autostop_cpu_receipt.json` | VM auto-stop | `autostop_armed:false` (job exit 0): shows a CPU run window, not an armed `vm_autostop_guard.sh` stop (Rule 10). |

Recommended actions for the owner / T0 (not done by me): relabel the unsupported "B / N" receipts as "N [Tier X]" or add an exact/interval path; re-stage and commit Zenodo manifest + papers atomically (or regenerate the daily receipt digest); stop calling the CPU-smoke receipts "GPU"; log the unsealed `elapsed*` convention in `LL.md` (I did not edit `LL.md`).

## 5. Files created by this verification
`verification/certificate_replay_2026-12-20.json(.sha256)`, this report, and the four scripts `certificate_replay_{hashes,head_zenodo,theta_independent,a2_fraction_independent}_2026-12-20.py`. Scratch (venv, replay copies) lives in `/tmp/cr/` only.
