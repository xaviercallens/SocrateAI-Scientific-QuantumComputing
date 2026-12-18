# Independent `T1-Verifier` Audit Report — Wave 16 (`QC-W16-CA-ELEVATOR-RTL-DIRTY-SELECTSWAP-V22` / `v2.2.0`)

- **Date (UTC):** `2026-12-18`
- **Branch Audited:** `wave16/ca-elevator-rtl-nostd-dirty-selectswap-unified-auroc-v22` (base: `worktree-qc-stream1-prep` @ `2ff24443`)
- **Pre-Registration Tag:** `prereg/qc-w16` (`7e8daf0a3135e991092a433857afeec6cb1a8167`, `prereg/QC-W16-CA-ELEVATOR-RTL-DIRTY-SELECTSWAP-V22.json`, committed prior to implementation per `AGENTS.md` Rule 5)
- **Role Separation (`AGENTS.md` Rule 2):** Independent second-path verification (`T1-Verifier` subagent `1410d5c941ce3341841c2be3e32ea34b`) with first-principles Python bit-accurate matrix/circuit re-implementation, live `36`-call oracle replay, and exact `fractions.Fraction` Mann–Whitney U recomputation.
- **Human Gates Respected (`AGENTS.md` Rules 3, 9, 10):**
  - `H-TIER`: `0` autonomous promotions (`proposed tier A / B / N — awaiting H-TIER`).
  - `H-GCP`: `0.0` cloud GPU hours spent (`solvers/quantumlm_loop/out_agora_t4_quantum_gpu_receipt.json` untouched).
  - `H-EXT`: `0` writes to external repositories (`Alice-Bob-SW/*` untouched).
  - `H-PUB`: `0` outbound Zenodo/HF requests (`published_to_zenodo == false`, `network_requests_performed == 0`).

---

## 1. Constructive `Lean 4.34.1` Formalization Audit (`Q2-27` & `Q4-21`)

- **Frozen Prior Library Immutability (`AGENTS.md` Rule 1):** `git diff worktree-qc-stream1-prep --name-only -- lean/CatCircuits/` confirmed `0` bytes changed across all `16` prior modules; `lean/docs/statement_lock.json` passed `statement_lock.py --check` across **`15` locked modules and `739` cryptographically hashed declarations**.
- **Kernel Build & Axiom Census (`Lean v4.34.1`):**
  - `lake --dir lean build` completed (`20/20` jobs, exit `0`) with **`0 sorry`**, **`0 admit`**, **`0 native_decide`**, **`0 sorryAx`**, and **`0 Lean.ofReduceBool`**.
  - Total `CatCircuits` library: **`17` modules**, **`9,893` lines**, **`465` public theorems** (`112` pure inductive `[]`, `248` constructive `⊆ {propext, Quot.sound}`, `105` classical), including **`8` purely constructive modules (`215` public theorems with `0 Classical.choice`)**.
  - New 17th module `lean/CatCircuits/CaElevatorFastPathAndDirtySelectSwap.lean` (`950` lines): **`34` public theorems** (**`8` pure inductive `[]` + `26` constructive `⊆ {propext, Quot.sound}`, `0 Classical.choice`**):
    1. *Meet-in-the-Middle Constructive $d_Z = 5$ & `211`-Syndrome Fast-Path (`[20, 10, 5]` CA Tile):* `ca20_logicalZ_commutes_and_uniform_weight5`, `ca20_no_nonzero_codeword_weight_le_4` (splitting weight-$\le 4$ vectors over all $2^{20}$ states into pairs of weight-$\le 2$ vectors via `support20_strictlyIncreasing` without enumerating $2^{20}$ states in kernel reduction), `ca20_has_weight5_codeword`, `ca20_fastpath_recovers_all_weight_le_2`, and `ca20_strict_guard_zero_miscommit_weight_le_3` (`1,351` patterns of weight $\le 3$).
    2. *`Beryllium` Super-Stabilizer & Cycle-Exact `[60, 10, (3, 5)]` 2-Stage RTL Pipeline:* `beryllium_cancels_dead_interior_resonator`, `beryllium_all_19_live_syndromes_nonzero_and_distinct` (`19/19` live resonators for all `5` dead interior columns), `caElevatorRtl_two_cycle_exact`, `caElevatorRtl_bubble_suppresses_escalation`, and `caElevatorRtl_4x17_survives_all_48_cosmic_bursts` (`0/48` failures vs `NC-W16-01b` `nc_caElevatorRtl_naive_4x15_fails_2x2_burst`).
    3. *Dirty-Ancilla `SelectSwap` QROM & Shrinking-Address Adjoint MBU (`6/6` `FeMoco-54` Subroutines Closed):* `dirtySelectSwap_target_exact`, `dirtySelectSwap_restores_dirty_ancillas`, `stepwise_shrinking_address_mbu_phase_equiv`, plus negative controls `NC-W16-02a` (`nc_single_selectswap_leaks_and_corrupts_dirty_ancilla`) and `NC-W16-02b` (`nc_deferred_merged_phaseup_fails_after_address_shrink`).

---

## 2. Independent Second-Path Hardware, `#![no_std]` Rust & Circuit Simulation Audit (`Q4-21`)

| Target / Check | Independent Verification Result | Status |
| :--- | :--- | :--- |
| First-principles `[20, 10, 5]` $\mathbb{F}_2$ nullspace | $\operatorname{rank}(H_{\mathrm{CA20}}) = 10$, $\operatorname{rank}(G_{\mathrm{CA20}}) = 10$, exact minimum weight $d_Z = 5$ across $1,023$ nonzero codewords; `211` pairwise-distinct syndromes (`1 + 20 + 190`) | `PASS` |
| Dirty `SelectSwap` ($\lambda = 4$, `32,768` states) | `2x` symmetric pass: `0 / 32,768` target leaks & `0 / 32,768` dirty-ancilla corruptions (`NC-W16-02a` 1-pass: `25,600` target leaks, `32,768` ancilla corruptions) | `PASS` |
| Shrinking-address adjoint MBU (complex statevector) | Stepwise local `Phaseup` prior to shrink: `0.0` complex amplitude discrepancy (`NC-W16-02b` deferred merged `Phaseup`: max error `1.077033`) | `PASS` |
| Synthesized Verilog (`astrolabe_ca_elevator_fastpath.v`) | SHA-256 `3f24f4288781a52a...`, `0` `*` multipliers, all `305` LUT case arms (`20 + 190 + 95`) verified bit-exact against first principles | `PASS` |
| Lattice ECP5 (`LFE5U-25F-8BG381C`, Yosys + `nextpnr-ecp5`) | **`0` `MULT18X18D` DSPs**, `5,560` LUT4, `436` FF, **`99.53 MHz`** post-PnR `Fmax`, **`20.094 ns`** 2-cycle latency (`49.77x` under `1.0 µs`) | `PASS` |
| Xilinx Artix-7 / UltraScale+ (`synth_xilinx` + gate-level sim) | **`0` `DSP48E1` / `0` `DSP48E2` / `0` BRAM**, **`1,596` LUTs**, `218` FF, **`2,270/2,270`** behavioral & **`1,420/1,420`** post-synthesis gate-level vectors (`0` mismatches) | `PASS` |
| Hardware Negative Controls (`NC-W16-01a..d`) | `01a` unguarded threshold-2 corrupts `190/190` pairs; `01b` naive `4x15` fails `38/42` (`90.48%`) bursts; `01c` LUT `INIT` flip caught (`81` mismatches); `01d` naive check-drop orphans `5/5` top resonators | `PASS` |
| `#![no_std]` Rust (`solvers/astrolabe_qec/rust_nostd`) | `cargo test --release` `6/6` passed (`0` floats, `0` `*` multipliers, `123.17 ns` mean latency across `1,310` parity vectors); `<60s` live RTL showcase `54.38 s < 60.0 s` | `PASS` |

---

## 3. 8th Sealed Shard (`112` Triples), Exact Rational `ker(V_0)` Blind `AUROC` & `26/26` CPU Gate (`Q3-15`)

- **Shard #8 (`shards/wave16_ca_rtl_and_dirty_selectswap_2turn_cpu.jsonl`):**
  - SHA-256 `d308803139319f20b6dbb4f8965a80a0c56762c856c6bbdaecd87393c2dd0aa0` (`12` records = `6` Python + `6` constructive Lean 4).
  - Independent `36`-call live oracle replay: **`12/12` Turn-1 FAIL**, **`12/12` Turn-2 PASS** (`0 Classical.choice`), **`12/12` View A' PASS** (`0 Classical.choice`); `max_difflib = 0.6296 < 0.85`; length-confound AUROCs `0.5417` (chars) / `0.5208` (lines) within `[0.42, 0.58]`.
  - Cumulative sealed corpus across all `8` SHA-256-verified shards: **`112` oracle-verified 2-turn triples** (Shards 1–7 untouched).
- **Exact `fractions.Fraction` Mann–Whitney U Recomputation (`out_qc3_w16_unified_dag_ker_v0_auroc.json`, SHA-256 `d0bd925c6c7310f2...`):**
  - Algebraic null-space projection: **`||W V_0^T||_2 = 1.7351e-17 < 1e-12 < 1e-5`**; **`0.0`** max probability drift under qubit-wire permutation and `View A'` identifier alpha-renaming across all `80` blind samples.
  - Validation (`n = 47`): **`25 / 32 = 0.781250`** (within-task `0.796875`).
  - Blind `test_ext` (`n = 48`): **`629 / 1024 = 0.614258`** (**new blind `test_ext` record**, within-task **`0.671875`**, Brier `0.217792`, ECE `0.135905`; surpasses Wave 6 `0.611328` and Wave 7 `0.589844`).
  - Blind `OOD_W5` (`n = 32`): **`169 / 256 = 0.660156`** (within-task **`0.750000`**, Brier `0.270758`, ECE `0.203593`).
  - Combined blind (`n = 80`): **`331 / 512 = 0.646484`** (Brier `0.238978`, ECE `0.131372`; `+2.25` pts above Wave 7 `0.624023`, `-0.52` pts below Wave 6 lexical-assisted `0.651693`). Per pre-registered `H3` monotonic ratchet (`LL-23`), `ratchet_advanced == false` and `active_incumbent_blind_auroc == 0.651693` with zero post-hoc retuning.
  - Negative controls `NC-W16-03a` (direction erasure `-24.09` pts on `val`, `-8.04` pts on `combined_blind`), `NC-W16-03b` (shuffled labels `0.4865..0.5210`), and `NC-W16-03c` (unprojected leak `1.0` rejected) all passed.
- **Full CPU Verification Harness:** `real_local_checks.py` and `roadmap_2h_pr_loop.sh --run-once --fast-verify` both passed **`26 / 26` CPU verification suites** (`100%`).

---

## 4. Bilingual `v2.2.0` Monographs, `19` Figure Stems & Offline Zenodo Bundle (`Q4-22`)

- **4 Compiled `v2.2.0` Monographs (`0` undefined references/citations, `0` `Overfull \hbox`, `0` forbidden epistemic phrases):**
  - `paper/foundational/foundational_monograph_frustration_quantum_lean4_en.pdf` (`18` pages, `644,325` bytes, SHA-256 `f6456036272ee144...`)
  - `paper/foundational/article_fondateur_quantum_frustration_lean4_fr.pdf` (`18` pages, `1,241,640` bytes, SHA-256 `4558ec54623fbb07...`)
  - `paper/experimental/experimental_validation_monograph_e2e_en.pdf` (`13` pages, `1,138,642` bytes, SHA-256 `b5dd160352f4a27a...`)
  - `paper/experimental/article_experimentation_resultats_e2e_fr.pdf` (`14` pages, `1,372,557` bytes, SHA-256 `980490652f1ba15b...`)
- **Figures & Offline Zenodo Staging (`H-PUB` locked):** `19` bilingual figure stems (`38` PDF/PNG files) match `paper/figures/figures_manifest.sha256.json` (`3f454aef084513dd...`); `paper/dist/zenodo_staging_manifest.json` stages **`38` SHA-256-verified files** under `version: "2.2.0"` with `published_to_zenodo == false`.

---

## Final Verdict

**`PASS — proposed tier A / B / N (awaiting H-TIER)`** *(offline Zenodo `v2.2.0` bundle awaiting `H-PUB`)*.
