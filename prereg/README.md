# prereg/

One JSON per phase, hypothesis + negative control + kill criterion, committed and tagged (`prereg/<id>`) **before any phase code** (Rule 5 of [`AGENTS.md`](../AGENTS.md)):

- **QC Stream 1 (Planar Universal Optimality → Analog & Gated Quantum Hardware)**:
  - [`QC1-P1.json`](QC1-P1.json) — **committed & tagged `prereg/qc1-P1`** (2026-12-14, Wave 3): Lean 4.34.1 single-plane metallic gate image-charge complete-monotonicity proof (`CatCircuits/GatedImageCM.lean`), Rydberg-dressing non-CM negative control (`g''(1/2) = -128/81 < 0`), and pinned statement/bridge audit (`triangular-universal-optimality-lean` @ `8d591d72`, `SocrateAI-Scientific-QuantumFluids` @ `bc28e1e1`).
  - [`QC1-P2.json`](QC1-P2.json) — **committed & tagged `prereg/qc1-P2`** (2026-12-14, Wave 3): Rust release crate `solvers/riesz6/` Riesz-6 Rydberg lattice-gas verification benchmark ($a_{\mathrm{fine}} = 4.5\,\mu\mathrm{m} \ge 4.0\,\mu\mathrm{m}$ Aquila geometry, $A_2$ vs $\mathbb{Z}^2$ negative control, SA/PT Rønnow baselines, and exact full-Hilbert-space AHS Schrödinger ramp; zero paid QPU calls).
  - [`QC1-P3.json`](QC1-P3.json) — **committed & tagged `prereg/qc1-P3`** (2026-12-14, Wave 3): 256-bit `python-flint` Arb metallic-gate operating envelope (`solvers/gated_envelope/`) with exact image sums, closed-form outer-shell tail bounds, shear Hessian audit, harmonic Lindemann melting crossover, and [`docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md`](../docs/NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md) (`QC1-P5`).
  - [`QC1-P4.json`](QC1-P4.json) — **committed & tagged `prereg/qc1-P4`** (2026-12-14, `H-GO-1`/`H-GO-2` local): Qiskit 2.6 `check_reported_energy` `EstimatorV2` / VQE floor callback + local patch & test for `qiskit-alice-bob-provider` issue #81 (`Q2-14`, `H-EXT` untouched).
- **QC Stream 2 (Alice & Bob / Saclay)**:
  - [`QC2-P1.json`](QC2-P1.json) — **committed & tagged `prereg/qc2-P1`** (2026-12-14, `H-GO-1`): W4 Lean 4 `schar-code` `delayed_mbu` formalization, Qualtran static DAG auditor, and FeMoco portability.
  - [`QC2-P2.json`](QC2-P2.json) — **committed & tagged `prereg/qc2-P2`** (2026-12-14, `H-GO-1`): W1 continuous cat-qubit physics, `LdpcCatCode`, `ElevatorConcatCode`, and Dual-Scale Minimax Regret $\Phi_{\text{chip}}(\Lambda)$.
  - [`QC2-P3.json`](QC2-P3.json) — **committed & tagged `prereg/qc2-P3`** (2026-12-14, `H-GO-2`): W3 Julia 1.11 hybrid ordered Schur, non-normal trajectory bounds, and `:certified` Krawczyk/Arb first-passage enclosures for `DiSLOUTrajectories.jl`.
  - [`QC2-P4.json`](QC2-P4.json) — **committed & tagged `prereg/qc2-P4`** (2026-12-14, `H-GO-2`): W2 Arb ball-arithmetic 6D bosonic GKP dual-scale obstruction certificate, Siegel $\mathbb{H}_3$ minimax search, and finite-$N$ 2D $A_2$ vs $\mathbb{Z}^2$ crosstalk (with CPW anisotropy control).
- **QC Stream 3 (`JEPA-QuantumLM` closed loop)**:
  - [`QC3-Q1.json`](QC3-Q1.json) — **committed & tagged `prereg/QC3-Q1`** (2026-12-14, `H-GO-1` CPU-only): real executed local checks, `< 0.85` leakage purge, 64-task Amendment Q1 catalog (`val >= 16`, `test_ext >= 16`), 2-turn CPU oracle harvester, and declarative T4 spec (GPU execution locked behind `H-GCP`).

Format: superset-compatible with `~/triangular-universal-optimality-lean/prereg/`.
