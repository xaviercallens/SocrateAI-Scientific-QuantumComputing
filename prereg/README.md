# prereg/

One JSON per phase, hypothesis + negative control + kill criterion, committed and tagged (`prereg/<id>`) **before any phase code** (Rule 5 of [`AGENTS.md`](../AGENTS.md)):

- **QC Stream 1**: `QC1-P1.json` ... `QC1-P5.json` (stubs in [`docs/QC_STREAM1_WORKFLOW.md`](../docs/QC_STREAM1_WORKFLOW.md) §3).
- **QC Stream 2 (Alice & Bob / Saclay)**:
  - [`QC2-P1.json`](QC2-P1.json) — **committed & tagged `prereg/qc2-P1`** (2026-12-14, `H-GO-1`): W4 Lean 4 `schar-code` `delayed_mbu` formalization, Qualtran static DAG auditor, and FeMoco portability.
  - [`QC2-P2.json`](QC2-P2.json) — **committed & tagged `prereg/qc2-P2`** (2026-12-14, `H-GO-1`): W1 continuous cat-qubit physics, `LdpcCatCode`, `ElevatorConcatCode`, and Dual-Scale Minimax Regret $\Phi_{\text{chip}}(\Lambda)$.
  - `QC2-P3.json`, `QC2-P4.json` — Wave 2 stubs in [`docs/QC_STREAM2_WORKFLOW.md`](../docs/QC_STREAM2_WORKFLOW.md) (locked behind `H-GO-2`).
- **QC Stream 3 (`JEPA-QuantumLM` closed loop)**:
  - [`QC3-Q1.json`](QC3-Q1.json) — **committed & tagged `prereg/QC3-Q1`** (2026-12-14, `H-GO-1` CPU-only): real executed local checks, `< 0.85` leakage purge, 64-task Amendment Q1 catalog (`val >= 16`, `test_ext >= 16`), 2-turn CPU oracle harvester, and declarative T4 spec (GPU execution locked behind `H-GCP`).

Format: superset-compatible with `~/triangular-universal-optimality-lean/prereg/`.
