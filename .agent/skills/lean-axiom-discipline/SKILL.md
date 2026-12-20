---
name: lean-axiom-discipline
description: Use when writing, reviewing or describing Lean 4 proofs in the SocrateAI quantum-computing repo (CatCircuits, CryptoShield, AstrolabeE8QEC). Prevents silent Classical.choice / sorryAx / native_decide dependencies and over-strong wording about axioms.
---

# Lean axiom discipline

Born from LL-42 / P12: `simp` / `omega` can silently pull `Classical.choice` into a proof that was described more strongly than the kernel output justified.

1. After every key theorem add `#print axioms <thm>`. Capture the output (`lake env lean File.lean > build.log`).
2. Run `python3 scripts/lean_axioms_gate.py --log build.log` (add `--constructive` for finite `decide`-style facts that must avoid `Classical.choice`). It rejects `sorryAx`, `Lean.ofReduceBool` and anything outside {propext, Classical.choice, Quot.sound}.
3. Run `python3 scripts/lean_axioms_gate.py --static lean` : fails on `sorry`, `admit`, `native_decide`, user `axiom` declarations (comments/strings ignored). It is part of `scripts/run_audit_gates.sh`.
4. Wording (AGENTS.md section 2): write "depends only on propext, Classical.choice, Quot.sound" and quote the printed list. Never "zero axioms", "fully verified", "guarantees". For A-cond, name the imported theorem.
5. Producer != verifier: the gate does not replace `lean-proof-gate` / `nanoda` replay by an independent agent. Tier promotion stays with H-TIER.
6. Prefer `decide`, `Nat.*_le_*`, explicit term proofs over blanket `simp`/`omega` when the claim is "constructive".
