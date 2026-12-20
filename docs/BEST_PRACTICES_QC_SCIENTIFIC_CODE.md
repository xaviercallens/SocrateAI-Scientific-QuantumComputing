# Best Practices in Scientific Computing & Quantum Software Engineering (Tier L Reference)

**Date:** 2026-12-20  
**Scope:** Verified primary literature fetched and read directly (Tier L, `AGENTS.md` §2 & Rule 4), mapped onto actionable audit gates for `SocrateAI-Scientific-QuantumComputing`.

---

## 1. Primary Literature Sources (Verified Tier L)

### 1.1 Scientific Computing & Reproducibility
1. **Wilson, G., Bryan, J., Cranston, K., Kitzes, J., Nederbragt, L., & Teal, T. K. (2017).** *Good enough practices in scientific computing.* **PLOS Computational Biology**, 13(6): e1005510. DOI: `10.1371/journal.pcbi.1005510` (peer-reviewed).
   - **Data management (Box 1, 1a–1g):** Save raw/archived data untouched (never overwrite archived receipts during tests); use open machine-readable formats (JSON/CSV); record every processing step via scripts; use unique persistent IDs; archive to a DOI-issuing repository (under `H-PUB`).
   - **Software (2a–2j):** Brief header comment with usage/parameters; decompose scripts into short single-purpose modular functions (`main()` guard, no top-level `sys.exit`); eliminate duplication; test dependencies before relying on them; meaningful names; explicit dependency/project manifest (`pyproject.toml`); avoid comment/uncomment toggles; provide a fast build-and-smoke test.
   - **Collaboration & Versioning (3a–5h):** Explicit `LICENSE` & `CITATION` (in this repo, gated by human gate `H-PUB`); small atomic commits; checklists; plain-text versioned manuscripts (`.tex`/`.md`).

2. **Chue Hong, N. P., Katz, D. S., Barker, M., Lamprecht, A.-L., et al. / RDA FAIR4RS WG (2022).** *FAIR Principles for Research Software (FAIR4RS Principles), Version 1.0.* Zenodo. DOI: `10.15497/RDA00068`; introduced in Barker et al. (2022), *Introducing the FAIR Principles for research software*, **Nature Scientific Data** 9(1): 622, DOI: `10.1038/s41597-022-01710-x` (peer-reviewed).
   - **Findable / Accessible:** Persistent identifiers, versioned metadata, explicit repository structure.
   - **Interoperable / Reusable:** Explicit machine-readable metadata & dependencies (`pyproject.toml`), clear license (`H-PUB`), community standards, documented execution scope separating runnable core from optional accelerators.

### 1.2 Quantum Software Testing & Debugging
3. **Ramalho, N. C. L., de Souza, H. A., & Chaim, M. L. (2024).** *Testing and Debugging Quantum Programs: The Road to 2030.* `arXiv:2405.09178v2` [cs.SE] (preprint / extended FSE 2024 2030SE workshop).
   - **Statistical & Probabilistic Oracles (§3.1, §3.1.2):** Because quantum measurements and Monte-Carlo simulations are stochastic, tests must use explicit statistical bounds ($z$-score / Pearson $\chi^2$) with fixed PRNG seeds rather than brittle equality checks.
   - **Property-Based & Metamorphic Testing (§3.1.4, §3.1.6 — MorphQ, Paltenghi & Pradel 2023):** Mitigate the quantum oracle problem by verifying invariant and metamorphic relations (monotonicity in noise rate, symmetry invariance, conservation laws, scaling bounds) rather than only point outputs.
   - **Mutation Testing (§3.1.5 — Muskit, QMutPy):** Inject deliberate faults (gate/parameter/decoder/threshold mutations) to verify that the test suite *rejects* invalid implementations (aligns directly with our mandatory negative controls `NC-*`).
   - **Flaky Test Prevention (§3.1.7 — Zhang et al. 2023):** Across 14 quantum repos, 12 had flaky tests; main root causes are unseeded PRNGs, floating-point tolerances, environment drift, and unordered collections. Standard fixes: pinned PRNG seeds, deterministic sorting, explicit tolerances, and strict isolation of tests from mutable working-tree files.
   - **Coverage & Equivalence Checking (§3.1.8–3.1.9):** Track both structural coverage (statement + branch) and domain input/output coverage; verify black-box equivalence against independent reference implementations (e.g., exact binomial/enumeration vs Monte-Carlo, Rust vs Python, RTL vs Rust).

### 1.3 Scalable Quantum Error Correction (QEC) Testing
4. **Ye, J. Z., & Palsberg, J. (2026).** *Scalable testing of quantum error correction (ScaLER).* `arXiv:2602.04921v1` [quant-ph] (preprint).
   - **Rare-Event Pitfall (§2.3):** Standard randomized fault injection (e.g., Stim at low physical error rate $p$ and high distance $d$) spends most shots in the fault-tolerant zone $w \le t = \lfloor(d-1)/2\rfloor$ and can observe `0` logical errors, which must **never** be misreported as $P_L = 0$.
   - **Stratified Weight-Based Decomposition (§3, Eqs. 2–4):** Factor the logical error rate by fault weight $w$:
     $$P_L = \sum_{w=0}^{C} P_L^w \binom{C}{w} p^w (1-p)^{C-w}, \qquad P_L^w = 0 \;\text{ for }\; w \le t.$$
     Testing high-weight strata $w > t$ with an explicit logical-error count floor ($N_{\mathrm{LE}} \ge 30$ per stratum) eliminates false-zero sampling artifacts and enables exact cross-checking against analytical tails.

---

## 2. Audit Mapping to `SocrateAI-Scientific-QuantumComputing`

| Practice & Source | Repo Baseline Finding (Iter 0) | Severity | W25 Remediation |
|---|---|---|---|
| **Preserve raw receipts** (Wilson 2017, 1a) | `lean_parity_and_latency.rs` overwrote archived `latency_receipt.json` on every `cargo test`, breaking `repro_ab_claims.py` and dirtying git | **P0** | Write test latency output to temp dir by default; require `ASTROLABE_UPDATE_RECEIPT=1` to refresh archived receipt |
| **Modular functions / importable CLI** (Wilson 2017, 2b) | `scripts/lint_forbidden_wording.py` and `scripts/repro_ab_claims.py` executed `sys.exit()` at import time; 0% unit coverage | **P0** | Refactor into clean functions + `main()` guard; check stale values in **both** EN and FR |
| **Static typing & NaN safety** (Wilson 2017; Ramalho 2024 §3.1.7) | `mypy`: 8 errors in 3 core files (real return-type bug in `bench_w24_opt_iter2.py`); `cat_noise_models.py` propagated `NaN` silently (`NaN >= 1.0` is `False`) | **P0** | Fix all `mypy` errors (`8 → 0`), add strict `math.isfinite` & domain validation |
| **Lean nested comment parsing** (gate G2 integrity) | `sorry_grep.py` used non-nested regex `/-.*?-/` unlike `statement_lock.py`'s depth scanner | **P1** | Replace regex with nested depth-aware scanner + nested-comment self-test |
| **Resource hygiene & lint** (Wilson 2017) | `ruff`: 44 errors across 13 core modules (`SIM115` unclosed file handles, `I001`, `EXE001`, `PLW1510`, `RUF059`) | **P1** | Fix all 44 `ruff` issues (`44 → 0`) across active core modules |
| **Stratified QEC fault-weight testing** (Ye & Palsberg 2026) | `bench_error_sims.py` only did unstratified iid MC (vulnerable to zero-hit pitfall at low $p$) | **P1** | Add stratified weight-based estimator (`stratified_rep_ler`, `stratified_mc_ler`) + false-zero negative control |
| **Coverage & metamorphic/mutation tests** (Ramalho 2024 §3.1.4–3.1.8) | Active CPU core baseline: **18.6% line / 16% combined line+branch** (954 stmts, 376 branches) | **P0** | Add structured `tests/unit/` + `tests/integration/` reaching **≥ 95% line** and **≥ 90% combined** on active core |
| **Project metadata & CI gate** (Wilson 2017, 2g/5d; FAIR4RS) | Missing `pyproject.toml`; no PR-triggered lint/type/coverage workflow; `LICENSE`/`CITATION.cff` absent | **P1** | Add `pyproject.toml`, `scripts/audit_and_coverage_workflow.py`, `.github/workflows/code_audit_and_coverage.yml`; flag `LICENSE`/`CITATION.cff` for human gate `H-PUB` |
