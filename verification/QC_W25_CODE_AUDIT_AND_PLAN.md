# QC-W25 — Rigorous Code Audit, Honest Coverage Target & Improvement Plan

**Date:** 2026-12-20  
**Role:** Producer self-audit (`proposed tier N / B — awaiting independent verifier & H-TIER`).  
**Literature basis:** [`docs/BEST_PRACTICES_QC_SCIENTIFIC_CODE.md`](../docs/BEST_PRACTICES_QC_SCIENTIFIC_CODE.md) (Wilson et al. 2017, FAIR4RS 2022, Ramalho et al. 2024, Ye & Palsberg 2026).

---

## 1. Iteration 0 — Measured Baseline Audit

### 1.1 Repository Python Inventory (110 `.py` files total)
- **Tier-1 Active CPU-Core Scope (14 pure-stdlib modules):** 13 existing active verification/benchmark/noise/hygiene modules + 1 new audit-workflow driver (`scripts/audit_and_coverage_workflow.py`). Zero external packages required; runnable deterministically on any Linux/macOS/CI CPU.
- **Tier-2 Optional-Accelerator / Legacy Scope (96 other `.py` files):** includes **56 files** requiring external scientific/QC runtimes not installed in the base CPU environment (`qutip`, `qiskit`, `dynamiqs`, `flint`, `jax`, `gudhi`, `chromadb`, `torch`, `scipy`, `numpy`, `matplotlib`, `qrisp`) plus historical Wave 1–18 one-shot harvest/test scripts.

### 1.2 Baseline Metrics (Measured Before Any W25 Code Edit)

| Metric | Scope | Baseline (Iter 0) | Target (W25 Honest Gate) |
|---|---|---|---|
| **Statement (Line) Coverage** (`coverage.py`) | Tier-1 Active CPU Core (13 → 14 modules) | **18.6%** (`177 / 954` stmts) | **≥ 95.0%** (hard ratchet) |
| **Combined Line+Branch Coverage** (`coverage.py --branch`) | Tier-1 Active CPU Core | **16%** (`376` branches, `6` partial) | **≥ 90.0%** (hard ratchet) |
| **Whole-Repo Coverage (Honest Reporting)** | All 110 `.py` files | Not faked; 56 files gated on optional deps | Explicitly split & reported (no fake mocks) |
| **Ruff Static Analysis** (`ruff check`) | Tier-1 Active CPU Core | **44 errors** (13 core files) | **0 errors** |
| **Mypy Type Check** (`mypy --ignore-missing-imports`) | Tier-1 Active CPU Core | **8 errors** in 3 files | **0 errors** |
| **Forbidden Wording Lint** (`lint_forbidden_wording.py`) | `docs/`, `paper/usecases/`, `prereg/` | Only scanned `docs/` (`0` hits); missed `.tex`/`prereg/` | **0 hits** across all 3 scopes (Lean frozen report-only) |
| **Rust Release Tests** (`cargo test --release`) | 4 crates (`cat_minimax`, `riesz6`, `astrolabe_qec_nostd`, `leech_decoder`) | **100% pass**, but `lean_parity_and_latency.rs` overwrote tracked `latency_receipt.json` | **100% pass** + zero working-tree mutation |
| **Rust Clippy** (`cargo clippy`) | 4 crates | 20+ style warnings (0 errors) | Documented honestly; zero errors |
| **FAIR4RS Metadata** | Repo root | Missing `pyproject.toml`, `LICENSE`, `CITATION.cff` | Add `pyproject.toml`; keep `LICENSE`/`CITATION.cff` behind `H-PUB` |

### 1.3 Concrete Bugs & Risks Uncovered in Iteration 0
1. **P0 — Receipt corruption on `cargo test`**: `solvers/astrolabe_qec/rust_nostd/tests/lean_parity_and_latency.rs:251-252` unconditionally overwrote the tracked archived `latency_receipt.json`, breaking `scripts/repro_ab_claims.py` and violating Wilson (2017) Rule 1a.
2. **P0 — Silent `NaN` propagation**: `solvers/cat_noise_models/cat_noise_models.py` did not reject `NaN`/`Inf` or negative `k1_k2`/`px_sat`; IEEE-754 `NaN >= 1.0` evaluated to `False` and returned `nan` instead of raising `ValueError`.
3. **P0 — Real return-type mismatch**: `solvers/error_benchmark/bench_w24_opt_iter2.py:16` declared `-> dict` while returning an `int` exit code (`0`/`1`), flagged by `mypy`.
4. **P0 — Untestable CLI scripts**: `scripts/repro_ab_claims.py` and `scripts/lint_forbidden_wording.py` ran side effects + `sys.exit()` at module top level, yielding 0% unit test coverage; `repro_ab_claims.py` also omitted the stale-value check on the French `.tex` file.
5. **P1 — Non-nested Lean block-comment stripping**: `solvers/astrolabe_qec/tools/sorry_grep.py:27` used `re.sub(r"/-.*?-/", ...)` which breaks on nested Lean block comments `/- outer /- inner -/ sorry -/`.
6. **P1 — Unclosed file handles (`SIM115`) & unguarded subprocesses (`PLW1510`)**: in `repro_ab_claims.py`, `independent_leakage_w21.py`, `build_w21_hardneg_shard.py`.
7. **P1 — Unstratified QEC sampling only**: `bench_error_sims.py` lacked ScaLER-style stratified weight sampling (`arXiv:2602.04921v1`) to prevent false-zero LER estimates at low $p$.
8. **P1 — Missing PR CI gate**: `.github/workflows/` had no `pull_request` workflow running `ruff`, `mypy`, `coverage --fail-under=95`, `repro_ab_claims`, or `lint_forbidden_wording`.

---

## 2. Honest & Realistic Metric Definition

Why **≥ 95% on the Tier-1 Active CPU Core (14 pure-stdlib modules)** instead of claiming "95% of all 110 files"?
- 56 Python files in the repo depend on `qutip`, `qiskit`, `dynamiqs`, `flint`, `jax`, `gudhi`, `chromadb`, or GPU PyTorch not present in a minimal CPU CI runner.
- Claiming 95% over those 56 files by stubbing/mocking out physics engines would produce **theatrical coverage** that hides real bugs (violating `AGENTS.md` epistemic honesty and Ramalho et al. 2024).
- Our metric is therefore **two-tiered and transparent**:
  1. **Enforced Core Metric (`COV-CORE`):** `coverage.py --branch` over the **14 active CPU-core production modules** (excluding test files themselves!) must achieve **≥ 95.0% statement coverage** AND **≥ 90.0% combined line+branch coverage**, with zero mocks of core math/logic.
  2. **Honest Scope Disclosure (`COV-SCOPE`):** every run prints the exact file count covered (`14 / 110` pure-stdlib active core production modules) alongside the explicit count of optional-dependency modules (`56`) and legacy/test scripts (`40`).

---

## 3. Iterative Improvement Plan (Loop + Workflow + GOAL)

- **Iteration 0 (Done):** Baseline audit + verified literature synthesis (`docs/BEST_PRACTICES_QC_SCIENTIFIC_CODE.md`).
- **Iteration 1 (Code Hardening & Scientific Upgrades):**
  - Add `pyproject.toml` (ruff, mypy, pytest, coverage config).
  - Fix P0/P1 findings across all 13 core Python modules + guard `lean_parity_and_latency.rs` receipt overwrite.
  - Add ScaLER stratified fault-weight QEC estimator (`stratified_rep_ler`, `stratified_mc_ler`) to `solvers/error_benchmark/bench_error_sims.py`.
  - Verify `ruff = 0`, `mypy = 0`, and zero regressions in existing 24 tests + 4 Rust crates.
- **Iteration 2 (Unit + Integration + Metamorphic + Mutation Test Suite):**
  - Add modular `tests/unit/` (5 test modules covering every core module, edge case, invalid input, metamorphic invariant, and negative control) and `tests/integration/` (end-to-end Rust↔Python, shard→mutant→leakage, Lean tools on real `lean/CatCircuits/`, and receipts→papers→lint pipelines).
  - Re-measure coverage after each loop step until statement coverage **≥ 95.0%** and combined line+branch **≥ 90.0%** across all 14 core modules (zero fake mocks).
- **Iteration 3 (Automated Workflow, CI & GOAL Synchronization):**
  - Implement `scripts/audit_and_coverage_workflow.py` (one-command reproducible audit + coverage ratchet + sealed JSON receipt `verification/out_w25_audit_coverage_receipt.json`).
  - Add `.github/workflows/code_audit_and_coverage.yml` triggered on `push` / `pull_request` / `workflow_dispatch`.
  - Update `program/GOAL.md` (`Q4-29`, `Q4-30`), `LL.md` (`LL-41`), and append measured Iter 1–3 progression below.

---

## 4. Measured Loop Progression (Iter 0 → Iter 1 → Iter 2 → Iter 3)

| Metric (Tier-1 Active CPU Core) | Iter 0 (Baseline) | Iter 1 (Hardening) | Iter 2 (Unit + Integration Tests) | Iter 3 (Workflow + CI Gate) |
|---|---|---|---|---|
| **Active core modules** | 13 (`954` stmts, `376` br.) | 14 (`1,257` stmts, `448` br.) | 14 (`1,257` stmts, `448` br.) | 14 (`1,257` stmts, `448` br.) |
| **Statement (line) coverage** | **18.6%** (`177/954`) | — | **99.28%** (`1,248/1,257`) | **≥ 95.0%** ratchet enforced |
| **Combined line+branch coverage** | **16.0%** | — | **98.77%** (`436/448` br.) | **≥ 90.0%** ratchet enforced |
| **Passing Python tests** | 24 | 24 | **68** (unit + integration + existing) | **68** in automated workflow |
| **`ruff check` (core)** | 44 errors | **0 errors** | **0 errors** (incl. `tests/`) | **0 errors** |
| **`mypy` (core)** | 8 errors | **0 errors** | **0 errors** (incl. `tests/`) | **0 errors** |
| **`lint_forbidden_wording`** | `docs/` only (`0`) | `docs/` + `paper/usecases/` + `prereg/` (`0`) | `0` hits (+ `NC-3` unit verified) | `0` hits |
| **`sorry_grep` nested comments** | Broken regex | Depth-aware scanner + `--self-test` | `NC-2` unit + live `lean/` verified | Gate green |
| **Rust `cargo test --release`** | Pass, mutated `latency_receipt.json` | Pass, **0 diff** on `latency_receipt.json` (`NC-5`) | Cross-checked in integration | All 4 crates green (`0` diff) |
| **CI workflow** | Cron only (no PR audit/cov) | `pyproject.toml` added | — | `.github/workflows/code_audit_and_coverage.yml` |

**Honest Repo-Wide Disclosure:** Out of all Python files in the repository, 14 pure-stdlib production modules are covered at **99.28% line / 98.77% combined** without physics/math mocking; the **56 optional-dependency files** (`qutip`, `qiskit`, `dynamiqs`, `flint`, `jax`, `gudhi`, `chromadb`, `torch`) are explicitly excluded from the pure-CPU stdlib coverage denominator and require dedicated full-stack / `H-GCP` runners. Missing `LICENSE` and `CITATION.cff` remain flagged for human gate `H-PUB`.

**Epistemic Status:** Producer self-audit (`proposed tier N / B — awaiting independent verifier & H-TIER`). Sealed execution receipt: `verification/out_w25_audit_coverage_receipt.json` (+ `.sha256`).
