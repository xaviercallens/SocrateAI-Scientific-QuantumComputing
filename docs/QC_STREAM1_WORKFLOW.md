# QC Stream 1 — Workflow: planar universal optimality → quantum hardware

**Status (2026-10-11):** project **prepared, not implemented**.
- Phases P0 (preparation) is ✅; P1–P5 are ⛔ not started.
- No Lean, Rust or quantum-SDK code exists in this repository yet.

Inputs to this plan:
- [QC_STREAM1_BRAINSTORM.md](QC_STREAM1_BRAINSTORM.md): ideas, recorded verbatim;
- [LITERATURE_REVIEW.md](LITERATURE_REVIEW.md): findings F1–F12;
- [DEPENDENCIES.md](DEPENDENCIES.md): materials and versions.

Conventions, taken from LeanMaster:
- Tiers: **A** kernel-checked, **L** literature, **N** numerical, **C** conjecture.
- **Every Tier A claim in this stream is conditional** on the unreviewed upstream theorem `OAI.AtomicTriangular.universal_energy_minimum`. Statement fidelity (red-team target T1) is still open.
- Never write "zero axioms" or "fully verified". The correct wording is "depends only on `propext`, `Classical.choice`, `Quot.sound`".
- No Lean result is claimed until `lean-proof-gate` passes. Corrections go next to the original; nothing published is rewritten.
- Numbering: "QC Stream 1" is independent of LeanMaster's Stream 1–5 and of the K3 programme's streams.

---

## 1. Why this stream exists

Earlier SocrateAI streams produced four things this stream can use:
- kernel-checked corollaries of a planar universal-optimality theorem: Riesz s > 0, any density, a vacancy non-uniqueness result;
- a Lean proof that gated image-charge kernels stay completely monotone;
- a Rust N-body solver with a one-sided `floor_check`;
- preregistered evidence that annealing gets trapped for soft Yukawa interactions.

Quantum hardware has two features this work speaks to. Rydberg atoms interact via C₆/r⁶ (Riesz s = 6), and electrons, ions and excitons sit near metal gates. This stream turns those results into **verification tools** for quantum hardware and software. It does not claim quantum advantage (F4).

## 2. Motivation (Tier C — recorded, not asserted)

See the brainstorm §2.1. The literature review (§2 there) re-scores the five ideas:
- 1 → reframe as a verification benchmark;
- 2 → narrow;
- 3 → rewrite or drop;
- 4 → strongest;
- 5 → narrow tool.

The phases below follow that ranking.

## 3. Phases

Each phase starts with a preregistration (`prereg/QC1-Pn.json`, same format as `triangular-universal-optimality-lean/prereg/`), written **before** any code. The stubs below fix the hypothesis and the kill criterion now.

### P0 — Preparation ✅ (this commit)
- Repository skeleton, brainstorm, literature review, dependency map.
- Chroma collections `qc_literature` and `qc_streams`.

### P1 — Statement audit and potential coverage (Lean; first, because everything depends on it)
- **P1.1** Re-run `lean-proof-gate` on `triangular-universal-optimality-lean` (v0.3.0) against openai/math `fd4aeeb2` and record the result here. Read RED_TEAM T1 status.
- **P1.2** New lemma, Tier C → A target: the single-plane image potential f(t) = t^(−1/2) − (t+4d²)^(−1/2) satisfies upstream `AdmissiblePotential`, because (−1)ᵏf⁽ᵏ⁾ ∝ t^(−1/2−k) − (t+4d²)^(−1/2−k) ≥ 0.
- **P1.3** Locate and pin the 52-theorem dual-gate kernel module from SocrateAI-Scientific-QuantumFluids (Zenodo 23297479). Check whether its CM notion matches upstream `AdmissiblePotential` (a function of r², smooth on (0,∞)), and whether a bridge lemma gives the gated **exciton** kernel as a corollary of D1/D2.
- **P1.4** State the hardware assumption precisely.
  - Rydberg-state pairs interact via C₆/r⁶ (Riesz s = 6, covered by D1).
  - The blockade is a *consequence* of that interaction, not a cut-off in the Hamiltonian.
  - The cases that are **not** completely monotone are Rydberg dressing (a soft-core plateau, F3) and short-range departures from pure van der Waals (Förster resonances, molecular potentials).
  - Record the assumption that pure C₆/r⁶ holds at Aquila spacings of 4 µm or more, with a literature check of C₆ for the Rb Rydberg state used.
- *Prereg stub.* H: the P1.2 kernel is admissible, and D1 covers bare C₆/r⁶. Kill: any `AdmissiblePotential` clause fails for the gate kernel at some d > 0, or statement fidelity T1 is refuted.

### P2 — Verification benchmark on a Riesz-6 lattice gas (idea 1, reframed)
- **P2.1 Encoding.**
  - Candidate sites form a fine **triangular** grid with spacing ≥ 4 µm (Aquila), so that the triangular target is a sub-lattice at a commensurate density. A square grid cannot host it.
  - Variables are Rydberg occupations.
  - Energy is −Δ·N_R plus Σ C₆/r⁶ over pairs of Rydberg atoms. Choose Δ to select the density.
  - Target: the triangular sub-lattice arrangement.
- **How far the certificate reaches.** Grid configurations are a subset of all planar configurations. So at commensurate density, the D1/D2 certificate carries over to the grid in the infinite-volume liminf sense, conditional on upstream.
- **What stays open, and must be fixed by exact enumeration or ILP for small N:**
  - finite N with open boundaries (F1, F5);
  - the fixed-Δ (grand-canonical) form, where density is not fixed;
  - degeneracy, for example vacancies (D3).
- **P2.2 Classical baselines**, in `qf-yukawa-crystal`, adapted to s = 6 on sites:
  - simulated annealing;
  - parallel tempering;
  - basin hopping;
  - exact ILP/branch-and-bound;
  - the UDG-MIS solvers of 2307.09442.

  Rønnow-style time-to-target metrics (1401.2910). Finish the owed full-budget κ=1 runs first, and publish the r_c erratum for Zenodo 23293429.
- **P2.3 Emulation:** Braket local `braket_ahs` and bloqade-analog, N ≤ 12–16. Only then use Aquila (256 sites, $0.30/task + $0.01/shot). D-Wave via Leap and Pasqal via its own cloud are optional, because neither is on Braket.
- **P2.4 Analysis.**
  - Primary: the outcome distribution concentrates on the exactly-solved target, and measured snapshots pass `ubound.py`.
  - Secondary, exploratory only, never an advantage claim: classical time-to-target with Rønnow-style controls (F4).
- *Prereg stub (verification, not advantage).* H: at the end of the adiabatic sweep, the emulator (then the QPU) output places at least a preregistered fraction p* of shots on the exactly-solved target (or its symmetry and vacancy class). No shot's energy falls below the finite-N floor. Kill: the exact finite-N ground state is not the triangular sub-lattice for any tested commensurate Δ, **or** emulator outputs never concentrate on it.

### P3 — Gate-safe operating envelope (idea 4)
- **P3.1** State the envelope precisely. With P1.2 and P1.3 done, the classical bulk ground state of the gated crystal is triangular, conditional on upstream, for every gate distance. This covers the many-electron and exciton **crystal** phases, not single-electron trap qubits (F11).
- **P3.2** Numerical cross-check: gated Coulomb crystal energies against the Lean floor, using `floor_check` with the exact image sum (not shifted-force).
- **P3.3** Join the gated-exciton Lindemann result (d/a_M ≳ 49) to literature melting criteria (F10). The aim is a statement about which failures the envelope excludes, not a claim that melting is "exonerated".
- *Prereg stub.* H: no gated configuration in the test family is reported below the Lean floor once truncation tails are bounded. Kill: a floor violation that survives the `tail_bound` correction.

### P4 — Energy-floor check for VQE and error mitigation (idea 5, narrowed)
- **P4.1** Finite-N lower bound for a CM pair potential in a box or trap, with boundary terms. This is a new theorem target; without it, idea 5 is not usable on hardware-size problems.
- **P4.2** Python/Rust binding of `check_reported_energy`, designed as a callback for qiskit-algorithms VQE and for mitigated (ZNE/PEC) estimates.
- **P4.3** Compare against SDP/RDM lower bounds (F12) on the same small instances, to measure what the geometric floor adds.
- *Prereg stub.* H: for first-quantised position Hamiltonians H = T + V with V completely monotone, mitigated estimates falling below the floor are detected at a rate matching the injected noise. Kill: the floor is looser than the SDP bound on every test instance, which would make it redundant.

### P5 — Defects and layouts (ideas 2 and 3, narrowed; lowest priority)
- **P5.1** Layout note: color-code-compatible triangular/hexagonal arrays and 2D ion crystals. Lattice geometry versus Coulomb (not covered) is stated explicitly.
- **P5.2** Defect note: what D3 states (liminf energy density) versus formation energy and mobility (F8, F9). No qubit or braiding claim unless a twist-defect construction (1004.1838) is involved.
- *Prereg stub.* None until P1–P4 report.

## 4. Out of scope for P0 (deliberately not done)

Lean files, a lakefile, Rust crates, Braket/Bloqade/Pulser programs, QPU submissions, any new Zenodo deposit, and any outreach.

## 5. Owed items inherited from sibling streams

- Full-budget κ=1 basin-hopping and tempering runs (rusty-SUNDIALS `qf-yukawa-crystal`).
- r_c = 8 truncation erratum for Zenodo 23293429.
- Merge of `physics/ubound.py` (triangular-UO branch `docs/physicist-guide`).
- Jellium main-run output (J1).
- LeanMaster `declarations.db` re-index, so that the D1–D3 corollaries become searchable there.

---

## 6. Update 2026-12-14 — Integration of late-2026 advances (`2611.06278`, `2609.17356`, `frustopt`) & Qiskit 2.x P4 design

Sections 1–5 above remain verbatim from the 2026-10-11 preparation commit. The following planning additions apply when QC Stream 1 phases open (gated on `H-GO-1`, see [`ROADMAP.md`](ROADMAP.md) and [`../program/GOAL.md`](../program/GOAL.md)):

- **P1 (Statement audit & uniqueness scope):** record `arXiv:2611.06278` (Faulhuber–Petersen periodic uniqueness of $A_2$, conditional on `openai/math`) alongside D3 (`universal_optimum_not_unique` for general locally finite configurations), so P2 and P5 state both periodic uniqueness and finite-defect non-uniqueness accurately.
- **P2 (Classical baselines & exact lattice reference):** reuse the zero-dependency Rust solver `frustopt` (`xaviercallens/SocrateAI-Scientific-FrustratedOptimality`, F7) for fast, exact dual-scale Epstein zeta and theta reference floors in 2D ($A_2$, $\mathbb{Z}^2$) and 3D (FCC/BCC/`m.c.c.`, cross-checked against `arXiv:2609.17356`).
- **P4.2 (`check_reported_energy` callback for Qiskit 2.x + `qiskit-alice-bob-provider`):** design specified in [`DESIGN_QISKIT_FLOOR_CALLBACK.md`](DESIGN_QISKIT_FLOOR_CALLBACK.md) (design-only in P0; targets Qiskit 2.5+ `EstimatorV2` / `BackendV2` and `LogicalCatProcessor` / `PhysicalCatProcessor`, together with the diagnosis of `Alice-Bob-SW/qiskit-alice-bob-provider` issue #81 gated behind `H-EXT`).
- **Sibling stream opened:** **QC Stream 2 — Bosonic / Cat-Qubit Engineering (Alice & Bob)** is planned in [`QC_STREAM2_ALICE_BOB_STUDY.md`](QC_STREAM2_ALICE_BOB_STUDY.md) and [`QC_STREAM2_WORKFLOW.md`](QC_STREAM2_WORKFLOW.md).

---

## 7. Update 2026-12-14 (Wave 3) — Local Completion & Independent `T1-Verifier` Audit of Phases `P1`–`P5`

Sections 1–5 above remain preserved verbatim from the 2026-10-11 preparation commit. Following owner authorization (`H-GO-1` / `H-GO-2`) and merge of PRs #1–#3 into `worktree-qc-stream1-prep`, Phases `P1`–`P5` have been preregistered (`prereg/qc1-P1`, `prereg/qc1-P2`, `prereg/qc1-P3`, `prereg/qc1-P4`), implemented locally, and independently audited by `T1-Verifier` (`Producteur != Vérificateur`, zero paid cloud QPU/GPU runs):

- **P1 (`QC1-P1`):** [`lean/CatCircuits/GatedImageCM.lean`](../lean/CatCircuits/GatedImageCM.lean) (`proposed tier A — awaiting H-TIER`, Lean `v4.34.1`, zero `sorry`, depends only on `propext`, `Classical.choice`, `Quot.sound`) + [`QC1_P1_AUDIT_AND_GATE_BRIDGE.md`](QC1_P1_AUDIT_AND_GATE_BRIDGE.md) (`proposed tier A-cond` on `OAI.AtomicTriangular.universal_energy_minimum`, Red-Team target `T1` still open) → audited in [`../verification/QC1-P1_audit.md`](../verification/QC1-P1_audit.md) (`PASS`).
- **P2 (`QC1-P2`):** [`../solvers/riesz6/`](../solvers/riesz6/) (`proposed tier N — awaiting H-TIER`, Aquila-feasible $a_{\mathrm{fine}} = 4.5\,\mu\mathrm{m}$ register, exact `2^K` & Branch-and-Bound, matched-area $\mathbb{Z}^2$ negative control, SA/PT Rønnow `TTT_99` baselines, and full-Hilbert-space `K = 12` AHS Strang ramp agreeing with independent 8th-order `DOP853` to `2.43e-6 < 1e-5`, zero paid QPU calls) → audited in [`../verification/QC1-P2_audit.md`](../verification/QC1-P2_audit.md) (`PASS`).
- **P3 (`QC1-P3`):** [`../solvers/gated_envelope/`](../solvers/gated_envelope/) (`proposed tier B / N / A-cond — awaiting H-TIER`, 256-bit `python-flint` Arb single-plane gated Coulomb & dipolar certificates with exact-area Voronoi outer-shell tail bounds across $d \in \{0.2, 0.5, 1.0, 2.0, 5.0\}$, `30/30` 80-dps `mpmath` inclusions, $C_{44}$ shear modulus with analytical IBP tail, and fail-closed `F10`/`F11` operating validator) → audited in [`../verification/QC1-P3_audit.md`](../verification/QC1-P3_audit.md) (`PASS`).
- **P4 (`QC1-P4`):** [`../solvers/qiskit_floor_callback/`](../solvers/qiskit_floor_callback/) (`proposed tier N / A-cond — awaiting H-TIER`, Qiskit 2.6 `EstimatorV2` floor callback, 2-RDM LP comparison on $N \in \{4, 6, 9\}$, and local patch for `qiskit-alice-bob-provider` #81 gated behind `H-EXT`) → audited in [`../verification/QC1-P4_audit.md`](../verification/QC1-P4_audit.md) (`PASS`).
- **P5 (`QC1-P5`):** [`NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md`](NOTE_C_QC1_LAYOUTS_AND_DEFECTS.md) (`proposed tier L / A-cond — awaiting H-TIER / H-PUB`, 3-colorable $A_2$ / dual-hexagonal color-code & Penning-trap layouts and `D3` / fracton-elasticity defect guardrails `F7`–`F9`, `F13`) → audited in [`../verification/QC1-P3_audit.md`](../verification/QC1-P3_audit.md) (`PASS`).
