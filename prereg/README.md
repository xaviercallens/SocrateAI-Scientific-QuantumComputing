# prereg/

One JSON per phase, hypothesis + negative control + kill criterion, committed and tagged (`prereg/<id>`) **before any phase code** (Rule 5 of [`AGENTS.md`](../AGENTS.md)):

- **QC Stream 1**:
  - [`QC1-P4.json`](QC1-P4.json) — **committed & tagged `prereg/qc1-P4`** (2026-12-14, `H-GO-1`/`H-GO-2` local): Qiskit 2.6 `check_reported_energy` `EstimatorV2` / VQE floor callback + local patch & test for `qiskit-alice-bob-provider` issue #81 (`Q2-14`, `H-EXT` untouched).
  - `QC1-P1.json` ... `QC1-P3.json`, `QC1-P5.json` — stubs in [`docs/QC_STREAM1_WORKFLOW.md`](../docs/QC_STREAM1_WORKFLOW.md) §3.
- **QC Stream 2 (Alice & Bob / Saclay)**:
  - [`QC2-P1.json`](QC2-P1.json) — **committed & tagged `prereg/qc2-P1`** (2026-12-14, `H-GO-1`): W4 Lean 4 `schar-code` `delayed_mbu` formalization, Qualtran static DAG auditor, and FeMoco portability.
  - [`QC2-P2.json`](QC2-P2.json) — **committed & tagged `prereg/qc2-P2`** (2026-12-14, `H-GO-1`): W1 continuous cat-qubit physics, `LdpcCatCode`, `ElevatorConcatCode`, and Dual-Scale Minimax Regret $\Phi_{\text{chip}}(\Lambda)$.
  - [`QC2-P3.json`](QC2-P3.json) — **committed & tagged `prereg/qc2-P3`** (2026-12-14, `H-GO-2`): W3 Julia 1.11 hybrid ordered Schur, non-normal trajectory bounds, and `:certified` Krawczyk/Arb first-passage enclosures for `DiSLOUTrajectories.jl`.
  - [`QC2-P4.json`](QC2-P4.json) — **committed & tagged `prereg/qc2-P4`** (2026-12-14, `H-GO-2`): W2 Arb ball-arithmetic 6D bosonic GKP dual-scale obstruction certificate, Siegel $\mathbb{H}_3$ minimax search, and finite-$N$ 2D $A_2$ vs $\mathbb{Z}^2$ crosstalk (with CPW anisotropy control).
- **QC Stream 3 (`JEPA-QuantumLM` closed loop)**:
  - [`QC3-Q1.json`](QC3-Q1.json) — **committed & tagged `prereg/QC3-Q1`** (2026-12-14, `H-GO-1` CPU-only): real executed local checks, `< 0.85` leakage purge, 64-task Amendment Q1 catalog (`val >= 16`, `test_ext >= 16`), 2-turn CPU oracle harvester, and declarative T4 spec (GPU execution locked behind `H-GCP`).

Format: superset-compatible with `~/triangular-universal-optimality-lean/prereg/`.
