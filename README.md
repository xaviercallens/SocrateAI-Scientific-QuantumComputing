# SocrateAI-Scientific-QuantumComputing

**QC Stream 1: planar universal optimality → quantum hardware.**
Status (2026-10-11): **prepared, not implemented.** Not peer reviewed.

**QC Stream 2: Dual-Scale, universal optimality & formal verification → Alice & Bob (Paris-Saclay / École Polytechnique).**
Status (2026-12-14): **planned, not implemented** (QC2-P0 ✅; QC2-P1–P5 gated on `H-GO-1` / `H-GO-2`). Not peer reviewed.

**QC Stream 3: Closed-loop `JEPA-QuantumLM` specialist improvement (CPU real-environment inference/oracles ↔ separate GCP Spot T4 trainer).**
Status (2026-12-14): **planned, not implemented** (QC3-P0 ✅; `Q3-01`–`Q3-06` gated on `H-GO-1` / `H-GCP`). Not peer reviewed.

This repository turns earlier SocrateAI results (Lean 4 formalizations, `frustopt` Dual-Scale minimax,
validated Arb/SUNDIALS enclosures) into verification and optimization tools for quantum hardware and software:
- **QC Stream 1**: Riesz-6 Rydberg verification benchmark, gated Wigner/exciton crystal envelope, VQE energy-floor check (all Tier A claims **conditional** on unreviewed `OAI.AtomicTriangular.universal_energy_minimum`, `github.com/openai/math`; 2D Cohn–Kumar remains open in peer literature).
- **QC Stream 2**: four targeted research & open-source contributions toward **Alice & Bob** (`Alice-Bob-SW`) and the **Paris-Saclay / École Polytechnique / Inria** ecosystem:
  - **W1**: Dual-Scale Minimax Regret (`frustopt`) for `anb-estimator` (continuous cat parameters, LDPC-cat, Elevator Codes);
  - **W2**: Symplectic Dual-Scale obstruction ($\Phi_6^{\mathrm{amb,Sp}} \ge \Phi_6 > 0$ for 3-mode GKP) & 2D flip-chip $A_2$ crosstalk;
  - **W3**: Ordered Schur + trajectory error envelopes + Arb first-passage certification for `DiSLOUTrajectories.jl`;
  - **W4**: **Unconditional** Lean 4 (Tier A) phase-equivalence proof (`delayed_mbu ≡ immediate_mbu`) + Qualtran DAG audit for `schar-code` (Shor `2610.37839` & FeMoco `2610.37840`).
- **QC Stream 3**: decoupled closed-loop learning between QC1/QC2 real-environment deterministic oracles on **CPU** (inference via Sparse Top-2 + `TSV-M`, 2-turn diagnostic repair harvesting, blind 5-seed evaluation) and pure `ker(V_0)` `NF4+FP16` gradient bursts on a separate ephemeral **GCP Spot NVIDIA T4** VM (`<= 2.5 GPU-h/cycle`, pre-Aug-2027 L4 fallback).

## Documents

| File | Content |
|---|---|
| [docs/ROADMAP.md](docs/ROADMAP.md) | unified master roadmap (QC Streams 1–3, waves 0–4, human gates incl. `H-GCP`) |
| [AGENTS.md](AGENTS.md) | multi-agent governance, epistemic tiers (A / A-cond / B / L / N / C), role routing |
| [program/GOAL.md](program/GOAL.md) | milestone tracker (`Q2-00`–`Q2-16`, `Q3-01`–`Q3-06`, `Q1-P0`–`P5`), producer/verifier split, stop rules |
| [program/LOOP.md](program/LOOP.md) | 7-step autoresearch execution loop & CPU / GCP T4 execution matrix |
| [LL.md](LL.md) | timestamped lessons-learned, safeguards, and corrections log |
| [docs/QC_STREAM2_ALICE_BOB_STUDY.md](docs/QC_STREAM2_ALICE_BOB_STUDY.md) | QC2 study: Alice & Bob code audit, 4 workstreams, Saclay / École Polytechnique strategy |
| [docs/QC_STREAM2_WORKFLOW.md](docs/QC_STREAM2_WORKFLOW.md) | QC2 phases P0–P5, preregistration stubs, negative controls, kill criteria |
| [docs/QC_STREAM3_JEPA_QUANTUMLM_LOOP.md](docs/QC_STREAM3_JEPA_QUANTUMLM_LOOP.md) | QC3 closed-loop `JEPA-QuantumLM` workflow, CPU vs GCP T4 resource allocation & Amendment Q1 |
| [docs/DESIGN_QISKIT_FLOOR_CALLBACK.md](docs/DESIGN_QISKIT_FLOOR_CALLBACK.md) | QC1-P4.2 design: `check_reported_energy` Qiskit 2.x callback (`qiskit-alice-bob-provider`) + issue #81 |
| [docs/QC_STREAM1_BRAINSTORM.md](docs/QC_STREAM1_BRAINSTORM.md) | QC1 original brainstorm (verbatim), review questions, dated update |
| [docs/QC_STREAM1_WORKFLOW.md](docs/QC_STREAM1_WORKFLOW.md) | QC1 phases P0–P5, preregistration stubs, owed items |
| [docs/LITERATURE_REVIEW.md](docs/LITERATURE_REVIEW.md) | QC1 73-paper first pass, findings F1–F16, revised verdict per idea |
| [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md) | local artifacts, Zenodo records, third-party software, hardware facts (+ QC2/QC3 addenda) |

## Layout

```
AGENTS.md / CLAUDE.md / GEMINI.md / .agent/rules/  multi-agent rules & verification protocol
program/     GOAL.md (milestones & human gates) + LOOP.md (autoresearch loop)
LL.md        lessons learned & epistemic safeguards
corpus/      literature + sibling-stream ingestion into the ANSE Chroma store (qc_literature, qc_streams)
papers/      index.json + meta/ (PDFs are fetched locally, git-ignored)
docs/        roadmap, studies, workflows, literature review, dependencies
lean/        (P1 / QC2-P1, not started)  Lean lemmas: QC1 image-kernel + QC2 W4 delayed_mbu (Tier A)
solvers/     (P2–P4 / QC2-P1–P4, not started) classical baselines, cat_minimax, dislou_schur, bosonic_lattices, schar_audit
hardware/    (P2, not started) Braket AHS / bloqade-analog encodings, emulator first
prereg/      (per phase) preregistrations, hypothesis + kill criterion, written before code
```

## Rebuilding the literature index

```bash
PY=~/AutoevolveAI/.venv/bin/python             # has chromadb; needs Ollama with qwen3-embedding:0.6b
$PY corpus/fetch_papers.py                     # arXiv metadata + PDFs, fails closed on title mismatch
$PY corpus/ingest_chroma.py --resume           # -> collection qc_literature
$PY corpus/ingest_streams.py                   # -> collection qc_streams (SocrateAI writing, not peer reviewed)
$PY corpus/query_chroma.py --verify            # acceptance probes
```
