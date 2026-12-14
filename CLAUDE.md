# CLAUDE.md — SocrateAI-Scientific-QuantumComputing

- Read `AGENTS.md` first (single source of truth), then `docs/ROADMAP.md`, `program/GOAL.md`, `program/LOOP.md`, and the active stream workflow (`docs/QC_STREAM1_WORKFLOW.md` or `docs/QC_STREAM2_WORKFLOW.md`).
- Epistemic tiers: **A** (unconditional kernel-checked Lean 4, e.g. QC2-W4 `delayed_mbu`), **A-cond** (kernel-checked conditional on unreviewed upstream), **B** (exact / Arb certified), **L** (literature, arXiv id or DOI), **N** (numerical f64), **C** (conjecture / parametric model).
- **Every QC Stream 1 Tier A-cond claim is conditional** on the unreviewed upstream `OAI.AtomicTriangular.universal_energy_minimum` (openai/math `fd4aeeb2`). Never present 2D Cohn–Kumar as proved.
- Never write "zero axioms", "fully verified" or "guarantees". Say "depends only on `propext`, `Classical.choice`, `Quot.sound`". Load the `lean-proof-gate` skill before claiming any Lean result.
- **Producer ≠ verifier**: never self-promote a tier; commit as `proposed tier X (awaiting review)` and hand off to `T1-Verifier` (distinct model). No external GitHub PR/issue/outreach (`Alice-Bob-SW/*`, Saclay labs) without human gate `H-EXT`.
- **Implementation guard (2026-12-14)**: QC2-P1..P5 remain blocked on human gates `H-GO-1` / `H-GO-2`. Do not implement code before gate approval and committed `prereg/<id>.json` + tag `prereg/<id>`.
- Covered potentials (QC1): Gaussian and Riesz s > 2 (incl. Rydberg s = 6, dipolar s = 3) are Tier A-cond. Yukawa is Tier C. Coulomb (s = 1) and Lennard-Jones are not covered.
- Preregister each phase (`prereg/`) before writing code. Never rewrite a published artifact; add corrections beside it and log every error/safeguard in `LL.md`.
- Vector DB: ANSE Chroma at `~/AutoevolveAI/data/chroma`, collections `qc_literature` (peer literature) and `qc_streams` (SocrateAI writing). Do not mix the two, and do not write to other collections.
- The Python with chromadb is `~/AutoevolveAI/.venv/bin/python`. Embeddings come from Ollama `qwen3-embedding:0.6b` (1024-d).
- `rm -rf` is denied for this user; move things aside instead.
