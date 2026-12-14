# `solvers/qiskit_floor_callback` — Qiskit 2.6 `check_reported_energy` Callback & Local Patch for `qiskit-alice-bob-provider` #81 (`QC1-P4.2` / `Q2-14`)

> **Epistemic status:** `proposed tier N` (Qiskit 2.6 `EstimatorV2` / VQE callback, finite-$N$ CM vs 2-RDM LP comparison, and local verified `.patch` for `qiskit-alice-bob-provider` Issue #81; periodic $A_2$ CM floor marked `A-cond` on `OAI.AtomicTriangular.universal_energy_minimum` + 256-bit Arb tail bounds) — **awaiting `H-TIER` (and `H-EXT` before any upstream PR)**.

## 1. One-Sided Physical Floor Guard (`floor_callback.py`)

- **`CMFloorSpec`:** Fail-closed domain guard accepting 2D completely monotone pair potentials (`riesz` with $s > 2$, `gated_image` $r^{-s} - (r^2 + 4 d^2)^{-s/2}$, `gaussian`, and `yukawa` explicitly tagged Tier `C`), while rejecting non-CM or unscreened potentials (`riesz` $s \le 2$, planar anisotropic CPW dipoles, molecular Hamiltonians).
- **`arb_a2_lattice_sum_lower_bound`:** Evaluates a mathematically sound outward-rounded lower bound (and upper tail enclosure) in 256-bit `python-flint` Arb for periodic $M \times M$ $A_2$-commensurate cells ($N = M^2$).
- **`EnergyFloorCallback` & `evaluate_qiskit26_circuit_with_floor`:** Pure Qiskit 2.6 (`StatevectorEstimator` / `BaseEstimatorV2`) one-sided audit emitting `FloorAuditRecord` (`OK`, `VIOLATION_STAT`, `VIOLATION_HARD`).
- **2-RDM LP Comparison (`solve_2rdm_lp_lower_bound`):** Benchmarks the $O(1)$ closed-form geometric CM floor against a quantum 2-RDM / marginal linear-programming relaxation (`scipy.optimize.linprog` HiGHS) across $N \in \{4, 6, 9\}$.

## 2. Local Fix for `Alice-Bob-SW/qiskit-alice-bob-provider` Issue #81

- [`patches/qiskit_alice_bob_provider_issue81.patch`](patches/qiskit_alice_bob_provider_issue81.patch) replaces `return NotImplementedError()` with `raise NotImplementedError(...)` in `ProcessorInstructionDurations.update()` (`qiskit_alice_bob_provider/local/instruction_durations.py:173`, verified via `git apply --check` against upstream commit `d23875d5`).
- Zero external GitHub actions performed (`H-EXT` locked).

## 3. One-Command Reproduction

```bash
pytest -q solvers/qiskit_floor_callback/test_floor_callback.py
```
