# Independent `T1-Verifier` Audit Report — Wave 15 (`QC-W15-ELEVATOR-BURST-BILINGUAL-V21` / `v2.1.0`)

- **Date (UTC):** 2026-12-17
- **Audited Branch:** `wave15/elevator-cosmic-burst-lean4-and-en-monographs-v21` (base `worktree-qc-stream1-prep` `16978e45`, sealed pre-registration `prereg/QC-W15-ELEVATOR-BURST-BILINGUAL-V21.json` at commit `aea86bea`, tag `prereg/qc-w15`)
- **Milestones Audited:** `Q2-26`, `Q4-19`, `Q3-14`, `Q4-20`
- **Producer Roles:** `T1-Lean-Prover`, `T1-FPGA-NoStd`, `T1-Oracle-Harvester`, `T0-Architect`
- **Independent Verifier:** `T1-Verifier` (isolated subagent context `112153527f417893c40a37f8a579482b`, `0` repository mutations during audit, all second-path replays and `pdflatex` rebuilds isolated to `/tmp/`)
- **Verdict:** **`PASS (proposed tier A / A-cond / B / L / N [Tier X] / C — awaiting H-TIER & H-PUB)`**

---

## 1. `C1` — `Lean 4.34.1` Kernel, Statement-Lock & Prior-Module Immutability (`Q2-26` & `Q4-19`): `PASS`

- **Prior-Module Immutability (`AGENTS.md` Rule 1):** `git diff worktree-qc-stream1-prep --name-status -- lean/CatCircuits/` confirms **`0` bytes modified** across all `15` previously locked Lean modules; only the 16th module [`lean/CatCircuits/ElevatorConcatAndCorrelatedBurstQEC.lean`](../lean/CatCircuits/ElevatorConcatAndCorrelatedBurstQEC.lean) (`462` lines) was added and imported in [`lean/CatCircuits.lean`](../lean/CatCircuits.lean).
- **Cryptographic Statement Lock:** `git diff worktree-qc-stream1-prep -- lean/docs/statement_lock.json` shows **`0` removed lines** and `+36` appended hashes, raising the lock ledger from `623` to **`659` locked declarations across `14` modules** (`statement_lock.py --check` returns `statement lock: OK`).
- **Kernel Compilation & Axiom Audit (`Lean 4.34.1`, commit `5045d0056413`):**
  - `lake build` succeeded (`19/19` jobs), `sorry_grep.py` confirmed `0 sorry`, `0 admit`, `0 native_decide`.
  - `LEAN_PROJECT_ROOT=lean axiom_audit.py CatCircuits` audited all **`431` public theorems** across `16` modules (`8,943` lines, `0` failures), every theorem depending solely on a subset of `{propext, Classical.choice, Quot.sound}`:
    - **`104`** pure inductive (`[]`),
    - **`222`** constructive (`⊆ {propext, Quot.sound}`, `0 Classical.choice`),
    - **`105`** classical (`⊆ {propext, Classical.choice, Quot.sound}`),
    - **`7` purely constructive modules totaling `181` theorems** with `0 Classical.choice`.
  - All **`22` public theorems** in `ElevatorConcatAndCorrelatedBurstQEC.lean` have `0 sorry`, `0 native_decide`, and **`0 Classical.choice`** (`7` pure inductive `[]` + `15` constructive `⊆ {propext, Quot.sound}`), with non-vacuous universal quantifiers paired with explicit negative-control counter-theorems (`nc_w15_01a_naive_adjacent_layout_fails_2x2_burst`, `nc_w15_01b_omitted_frame_feedforward_corrupts_outer_elevator`, `nc_w15_02_above_threshold_elevator_inverts`).

---

## 2. `C2` — Independent Second-Path Replay of Concatenated CSS Elevator & $2\times 2$ Cosmic-Ray Wafer Bursts: `PASS`

Replayed from scratch in standalone Python GF(2) integer bitmasks and exact `fractions.Fraction` polynomials (zero imports from `solvers/`) against [`solvers/astrolabe_qec/out_w15_elevator_cosmic_burst_e2e.json`](../solvers/astrolabe_qec/out_w15_elevator_cosmic_burst_e2e.json) (SHA-256: `471298b844734f9036805db60d9ecbe444c7b7c706b53048a838b8e9ef7e58df`):

| Metric | `3 × code1 -> [60, 10, (3, 5)]` | `3 × code3 -> [234, 26, (3, 12)]` | Second-Path Agreement |
|---|---|---|---|
| CSS stabilizer commutation | `0 / 600` anticommuting (`k = 10`) | `0 / 8,112` anticommuting (`k = 26`) | Exact (`0` discrepancy) |
| Canonical logical-$Z$ weight $w_Z$ | Uniform **`5.0`** across all `10` lanes | Uniform **`15.0`** across all `26` lanes | Exact (`0` discrepancy) |
| Lane suppression @ $p_X^{\mathrm{sat}} = 10^{-5}$ | **`6,667.156×`** | **`2,222.756×`** | $|\Delta| < 10^{-14}$ |
| Lane suppression @ $p_X^{\mathrm{sat}} = 10^{-4}$ | **`667.156×`** (MC block `0.18% -> 0.0%`) | **`222.756×`** (MC block `0.80% -> 0.005%`, `160×`) | $|\Delta| < 10^{-14}$ |
| Lane suppression @ $p_X^{\mathrm{sat}} = 5\cdot 10^{-4}$ | **`133.823×`** (`>= 100×`) | **`44.980×`** (MC block `3.69% -> 0.175%`, $w_Z=15$) | $|\Delta| < 10^{-14}$ |
| Exhaustive $2\times 2$ bursts (Stride-2) | **`0 / 48` (`0.0%`)** on `4×17` wafer | **`0 / 200` (`0.0%`)** on `6×41` wafer | Exact (`max_tiles_hit = 1`) |
| Exhaustive $2\times 2$ bursts (`NC-W15-01a`) | **`38 / 42` (`90.4762%`)** on `4×15` | **`178 / 190` (`93.6842%`)** on `6×39` | Exact (`killed`) |
| Pauli-frame feed-forward (`NC-W15-01b`) | `0 / 512` vs `512 / 512` omitted | `0 / 512` vs `512 / 512` omitted | Exact (`killed`) |
| Two-tier + 0-DSP outer XOR latency | **`0.0958 µs/cycle`** ($p_Z=10^{-3}$) | **`0.2014 µs/cycle`** ($p_Z=1.5\cdot 10^{-3}$, `< 1.0 µs`) | Exact (`189.9 + 11.5 ns`) |

- **Pre-Registration Transparency (`AGENTS.md` Rule 5):** `prereg/QC-W15-ELEVATOR-BURST-BILINGUAL-V21.json` remains untouched since commit `aea86bea`; the uniform $w_Z = 15$ fractal weight amplification on `code3` (`222.76× >= 100×` at $10^{-4}$, `44.98×` at $5\cdot 10^{-4}$) is transparently reported in both Experimental Monographs and logged in `LL-31`.

---

## 3. `C3` — 7th Sealed Shard Reaching `100` Oracle-Verified 2-Turn Triples (`Q3-14`): `PASS`

- **SHA-256 & Prior-Shard Immutability:** [`wave15_elevator_burst_and_cat_ft_2turn_cpu.jsonl`](../solvers/quantumlm_loop/shards/wave15_elevator_burst_and_cat_ft_2turn_cpu.jsonl) independently hashes to `820e79c9b3a53f9ad6e77be7bc496147b325acf944cb892e13c42de0091d8511`; Shards 1–6 are completely untouched, yielding **`32 + 8 + 8 + 12 + 16 + 12 + 12 = 100` verified triples across `7` shards**.
- **Leakage & Length-Deconfounding:** Bidirectional `difflib` similarity is `<= 0.4444` against prior 6 shards, `<= 0.3654` against `Amendment Q1`, `<= 0.3407` against `OOD_W5`, and `<= 0.6172` internally (all strictly `< 0.85`). Exact rational Mann–Whitney `AUROC(char_len) = 133/288 = 0.4618` and `AUROC(line_len) = 131/288 = 0.4549` (inside `[0.42, 0.58]`).
- **Live Subprocess & Lean 4.34.1 Kernel Re-Execution:** All `6/6` Python tasks and `6/6` constructive Lean 4.34.1 tasks (`36/36` evaluations) passed independent live replay (`Turn-1` rejected `12/12`, `Turn-2` accepted `12/12`, `View A'` accepted `12/12` with `0 Classical.choice`).

---

## 4. `C4` & `C5` — 4 Bilingual `v2.1.0` Monographs, 19 Figures, `README.md`, Offline Zenodo Staging & Receipt Immutability: `PASS`

- **4 Compiled PDFs (`0` undefined refs/cites, `0` `Overfull` boxes):**
  1. [`foundational_monograph_frustration_quantum_lean4_en.pdf`](../paper/foundational/foundational_monograph_frustration_quantum_lean4_en.pdf) (`17` pages, `85/85` snake_case Lean 4 declarations + `6/6` `lstlisting` theorems verified `100%` verbatim against `lean/CatCircuits/*.lean`),
  2. [`experimental_validation_monograph_e2e_en.pdf`](../paper/experimental/experimental_validation_monograph_e2e_en.pdf) (`13` pages, `7/7` shard SHA-256 prefixes + exact Wave 1–15 metrics),
  3. [`article_fondateur_quantum_frustration_lean4_fr.pdf`](../paper/foundational/article_fondateur_quantum_frustration_lean4_fr.pdf) (`17` pages, `85/85` snake_case Lean 4 declarations + `6/6` `lstlisting` theorems verified `100%` verbatim),
  4. [`article_experimentation_resultats_e2e_fr.pdf`](../paper/experimental/article_experimentation_resultats_e2e_fr.pdf) (`13` pages, `7/7` shard SHA-256 prefixes + exact Wave 1–15 metrics).
- **Lexical Hygiene, Figures & Offline `H-PUB` Gate:** `0` forbidden phrases across all `.tex` files, `README.md`, and decompressed PDF streams; `19/19` figures (`38` PDF+300-DPI PNG files, `0` `.get()` calls in `generate_publication_figures.py`); `38/38` files staged offline in `paper/dist/zenodo_staging_manifest.json` (`published_to_zenodo == false`, `network_requests_performed == 0`, `NC-W14-02` fail-closed).
- **Receipt Immutability (`C5`):** `0` Wave 1–13 solver receipts or Shards 1–6 were modified.
