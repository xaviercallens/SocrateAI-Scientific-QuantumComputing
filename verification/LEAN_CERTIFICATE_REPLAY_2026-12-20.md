# Lean certificate replay — 2026-12-20 (T1-Verifier, independent)

**Verdict: PASS (proposed tier A — awaiting H-TIER)** for the `CatCircuits` library (19 modules, 528 public theorems), with documentation mismatches listed in §6 (stale `lean/README.md`; no fault in the Lean artefacts).

Scope notes (honest limits):
- Repo HEAD `b1ac28c`, branch `feat/audit-gates-implementation`. No repo file was edited by this replay; only new files under `verification/` were created. (`git status` also shows other modified files — `LL.md`, `paper/*` — and other new `verification/certificate_replay_*` files; these are **not** from this replay.)
- `lean/` is Mathlib-free (`lake-manifest.json`: `packages: []`), so the full build was feasible in the budget.
- **CryptoShield is not in this repository** (`lean/` contains only `CatCircuits`); it was not replayed. Only the `CatCircuits` modules (incl. `DelayedMBU`, `QuantumFrustration_Piste3_E8_QEC`, `AstrolabeQEC_Temporal8_E8`, `AstrolabeFpgaPipelineEquiv`) were checked.
- This replay is by an AI verifier. `nanoda` was not available; the second kernel path was `leanchecker` (see §3), whose success output is empty (exit code 0 only).
- The checked theorem is the Lean statement as written. Fidelity of statements to the physics/papers was not audited here.

## 1. Toolchain
- `lean/lean-toolchain`: `leanprover/lean4:v4.34.1`; `lean --version`: Lean 4.34.1 (x86_64-unknown-linux-gnu, commit 5045d0056413266e57c625dcd7c365b10e377c52, Release); Lake 5.0.0.
- Machine: 2 vCPU, 7 GB RAM.

## 2. Commands, durations

| # | Command | Result | Duration |
|---|---|---|---|
| 1 | `cd lean && lake build` (in-repo, pre-existing `.lake` cache) | "Build completed successfully (22 jobs)" — **cache replay only** (0.19 s), not counted as evidence | 0.19 s |
| 2 | Copy `lean/CatCircuits*`, `lakefile.toml`, `lake-manifest.json`, `lean-toolchain` to `/tmp/lean_fresh` (no `.lake`); `lake build` from scratch | `Build completed successfully (22 jobs)`, no `error`, no `sorry` warning | **3 m 20 s** wall (log: `lean_build_fresh_2026-12-20.log`) |
| 3 | `python3 scripts/lean_axioms_gate.py --static lean` | `lean axiom gate: OK` (`lean_static_gate_output_2026-12-20.txt`) | <1 s |
| 4 | `lake env lean /tmp/verif/AxiomReplay.lean` (`lean_axioms_replay_2026-12-20.lean.txt`: `import CatCircuits`, a meta command that runs `collectAxioms` on **every** theorem declared in a `CatCircuits.*` module, plus explicit `#print axioms` for key theorems) | 2053 theorem constants (public + private + auxiliary `_proof_*`/`eq_*`); `user_axiom_decls=0`, `theorems_with_nonstandard_axioms=0` | 37.5 s |
| 5 | `python3 scripts/lean_axioms_gate.py --log verification/lean_axioms_replay_2026-12-20.log` | `lean axiom gate: OK` (exit 0); no `sorryAx`, no `Lean.ofReduceBool` (grep count 0) | <1 s |
| 6 | `lake env leanchecker --fresh CatCircuits` (second kernel replay of the `.olean` declarations) | exit code 0, no output (`leanchecker_replay_2026-12-20.log`) | 3 m 44 s |

Static scan extras: `grep` for `ofReduceBool|native_decide|implemented_by|unsafe|opaque|axiom` in `lean/CatCircuits`: the only hits are comments/docstrings stating "0 native_decide". `sorry` hits are all inside comments/docstrings (gate strips comments). `solvers/astrolabe_qec/tools/sorry_grep.py lean`: "G2 clean".

## 3. Axiom footprint

Across all 2053 theorem constants in `CatCircuits.*`: the distinct axioms are exactly `{propext, Classical.choice, Quot.sound}`; no `sorryAx`, no `Lean.ofReduceBool`, no user `axiom`.

Key theorems (explicit `#print axioms`, from `lean_axioms_replay_2026-12-20.log`):

| Theorem | Axioms (measured) |
|---|---|
| `CatCircuits.DelayedMBU.delayed_mbu_phase_equiv` | propext, Quot.sound |
| `CatCircuits.DelayedMBU.delayed_mbu_phase_equiv_wave` | propext, Quot.sound |
| `SocrateAI.AstrolabeQEC.Temporal8.decodeE8Int_in_E8` | propext, Quot.sound |
| `SocrateAI.AstrolabeQEC.Temporal8.decodeE8Int_optimal` | propext, Classical.choice, Quot.sound |
| `SocrateAI.AstrolabeQEC.Temporal8.decodeD8Int_optimal` | propext, Classical.choice, Quot.sound |
| `SocrateAI.AstrolabeQEC.Temporal8.decodeE8Int_restores_single_slice_glitch` | propext, Classical.choice, Quot.sound |

Every one depends only on propext, Classical.choice, Quot.sound (subset). Per-module distribution of the 528 public theorems (source-declared, matched by name to the replay log; 4 short-name collisions resolved by hand — `pow_pos_of_pos`, `sum_flipCoord`): `lean_replay_crosscheck_2026-12-20.out`. Totals: no axioms 126; {propext} 115; {Quot.sound} 8; {propext, Quot.sound} 173; {propext, Classical.choice, Quot.sound} 106 (the table in the `.out` file shows 1 extra `Classical.choice` for `QuantumHoareResourceCalculus`, which is an artefact of the `pow_pos_of_pos` name collision with `GatedImageCM`; the Hoare theorem itself is `{propext}`, so the module has **0** `Classical.choice`, matching its claim).

Tighter per-module claims checked against measurement:
- `SteaneSoftCapacity` ⊆ {propext, Quot.sound}: confirmed (7/7).
- `SymplecticPauliCatFrame`, `QuantumHoareResourceCalculus` "0 Classical.choice": confirmed.
- `BiasedCatMagicDistillation` ⊆ {propext}: confirmed (8 none + 23 {propext}).
- Modules with in-source "0 Classical.choice" notes (`CaElevator…`, `SpaceTime…`, `FourDomain…`): confirmed.

## 4. Count of public theorems

Script `lean_replay_crosscheck_2026-12-20.py.txt` / inline counter (comments stripped; `theorem` keyword, non-`private`): **528 public theorems in 19 modules** (+12 `private theorem`, 0 `lemma`). Matches root `README.md` L26 ("19 modules, 528 public theorems") and `README.md` L84.

## 5. Statement lock
`lean/docs/statement_lock.json` has 17 modules / 865 entries (hashes not recomputed in this replay).

## 6. Mismatches found (documentation, not Lean)
1. `lean/README.md` header says "13 modules, 378 public theorems"; actual: 19 modules, 528 (root `README.md` is correct). 6 modules (`KickmixAndUnfoldedDistillation`, `CellularAutomatonWaferAndSlidingWindow`, `ElevatorConcatAndCorrelatedBurstQEC`, `CaElevatorFastPathAndDirtySelectSwap`, `SpaceTimeFaultTolerantRtlAndMagicFactory`, `FourDomainQuantumAlgorithms`) are missing from its module table.
2. Per-module counts in `lean/README.md` vs measured: `DelayedMBU` 4 vs 35 public (40 incl. private; `docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md` says 40); `GatedImageCM` 83 vs 52; `BiasedCatMagicDistillation` 31 vs 31 ok; others match.
3. `lean/README.md` says `548` locked declarations on `11` modules; the lock file has 865 entries on 17 modules.
4. `lean/README.md` refers to `scripts/axiom_audit.py` inside `lean/`; it does not exist at `lean/scripts/` (the gate is `scripts/lean_axioms_gate.py` at repo root).
5. `LL.md` L177 repeats the stale "378 theorems / 13 modules / 548 locked" figures.
6. In-repo `lake build` is a cache replay (0.19 s); only the fresh-copy build is evidence.

## 7. Verdict
Fresh from-scratch `lake build` green (3 m 20 s), `leanchecker --fresh` exit 0, static gate OK, axiom-log gate OK, 528/528 public theorems found in replay log with footprints ⊆ {propext, Classical.choice, Quot.sound}, no `sorryAx`/`ofReduceBool`/user axioms.

**PASS (proposed tier A — awaiting H-TIER)** — Tier A wording only as "depends only on propext, Classical.choice, Quot.sound" (some theorems: fewer). Docs mismatches in §6 need correcting by the producer/T0 (not edited here).

Hashes of the logs: see `LEAN_CERTIFICATE_REPLAY_2026-12-20.sha256`.
