#!/usr/bin/env python3
"""Deterministic Constructive Lean 4 Quantum Kernel Oracle (`QC-W12-RTL-DISTILL-LEAN-ORACLE` / `Q3-12`).

Executes standalone Mathlib-free Lean 4 (`v4.34.1` / `v4.36.0`) in an isolated
`tempfile.TemporaryDirectory()` on CPU (`CUDA_VISIBLE_DEVICES=""`) to verify
candidate constructive quantum computing proofs fail-closed:

  1. Strips nested `/- ... -/` block comments, `-- ...` line comments, and string
     literals before scanning for forbidden cheat tokens (`NC-W12-04`: `sorry`,
     `admit`, `native_decide`, `axiom`, `opaque`, `unsafe`, `@[extern]`,
     `@[implemented_by]`, `#print`, `#eval`).
  2. Verifies every theorem in `required_theorems` is declared in the candidate
     source, appends `extra_harness_lean` (locking exact theorem type signatures
     and helper definition semantics against statement tampering such as proving
     `True := trivial`), and appends `#print axioms <thm>` for each required theorem.
  3. Runs `[lean_bin, probe_file]` with `timeout=60` and parses `#print axioms`:
     rejects non-zero exit codes, compiler `"warning:"` diagnostics, kernel cheat
     axioms (`sorryAx`, `Lean.ofReduceBool`, `Lean.trustCompiler`), any axiom outside
     `{"propext", "Quot.sound"}` when `forbid_classical_choice=True`, or any axiom
     outside `{"propext", "Classical.choice", "Quot.sound"}` otherwise.
  4. Classifies failures into structured Turn-2 repair diagnostics across the 7
     canonical categories:
       - `forbidden_cheat_token`
       - `classical_choice_leak`
       - `missing_or_wrong_signature`
       - `unsolved_tactic_goals`
       - `decide_false_proposition`
       - `omega_or_arith_fail`
       - `type_mismatch_or_syntax`
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
from typing import Any


ALLOWED_CONSTRUCTIVE_AXIOMS: frozenset[str] = frozenset({"propext", "Quot.sound"})
ALLOWED_STANDARD_AXIOMS: frozenset[str] = frozenset({"propext", "Classical.choice", "Quot.sound"})

DIAGNOSTIC_CATEGORIES: frozenset[str] = frozenset(
    {
        "forbidden_cheat_token",
        "classical_choice_leak",
        "missing_or_wrong_signature",
        "unsolved_tactic_goals",
        "decide_false_proposition",
        "omega_or_arith_fail",
        "type_mismatch_or_syntax",
    }
)

_FORBIDDEN_TOKEN_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bsorry\b"), "sorry"),
    (re.compile(r"\badmit\b"), "admit"),
    (re.compile(r"\bnative_decide\b"), "native_decide"),
    (re.compile(r"\baxiom\b"), "axiom"),
    (re.compile(r"\bopaque\b"), "opaque"),
    (re.compile(r"\bunsafe\b"), "unsafe"),
    (re.compile(r"@\[extern\b"), "@[extern"),
    (re.compile(r"@\[implemented_by\b"), "@[implemented_by"),
    (re.compile(r"\bsorryAx\b"), "sorryAx"),
    (re.compile(r"\bLean\.ofReduceBool\b"), "Lean.ofReduceBool"),
    (re.compile(r"\bLean\.trustCompiler\b"), "Lean.trustCompiler"),
    (re.compile(r"#print\b"), "#print"),
    (re.compile(r"#eval\b"), "#eval"),
)

_FENCED_LEAN_RE = re.compile(r"```(?:lean4|lean)?\s*\n(.*?)```", re.DOTALL | re.IGNORECASE)
_PRINT_AXIOMS_SPLIT_RE = re.compile(r"(?='[^']+' (?:depends on axioms|does not depend on any axioms))")
_PRINT_AXIOMS_MATCH_RE = re.compile(
    r"'([^']+)' (?:depends on axioms: \[([^\]]*)\]|does not depend on any axioms)",
    re.DOTALL,
)
_LEAN_ERR_LINE_RE = re.compile(r":(\d+):\d+:\s*error:")


def resolve_lean_binary() -> str:
    """Locate standalone `lean` binary from `LEAN_BIN`, `PATH`, or `~/.elan/bin/lean`."""
    env_bin = os.environ.get("LEAN_BIN", "").strip()
    if env_bin and Path(env_bin).is_file():
        return env_bin

    which_bin = shutil.which("lean")
    if which_bin and Path(which_bin).is_file():
        return which_bin

    for candidate in (
        Path("/home/antigravity/.elan/bin/lean"),
        Path.home() / ".elan" / "bin" / "lean",
    ):
        if candidate.is_file():
            return str(candidate)

    raise FileNotFoundError("Lean 4 `lean` binary not found in PATH or ~/.elan/bin/lean")


def strip_lean_comments(src: str) -> str:
    """Strip nested `/- ... -/` block comments, `-- ...` line comments, and string literals
    while preserving newline count so line numbers remain aligned.
    """
    out: list[str] = []
    i = 0
    n = len(src)
    depth = 0
    while i < n:
        if depth == 0 and src[i] == '"':
            out.append('"')
            i += 1
            while i < n and src[i] != '"':
                if src[i] == "\\" and i + 1 < n:
                    if src[i + 1] == "\n":
                        out.append("\n")
                    i += 2
                    continue
                if src[i] == "\n":
                    out.append("\n")
                i += 1
            if i < n and src[i] == '"':
                out.append('"')
                i += 1
            continue

        if i + 1 < n and src[i] == "/" and src[i + 1] == "-":
            depth += 1
            i += 2
            continue

        if depth > 0:
            if i + 1 < n and src[i] == "-" and src[i + 1] == "/":
                depth -= 1
                i += 2
            else:
                if src[i] == "\n":
                    out.append("\n")
                i += 1
            continue

        if i + 1 < n and src[i] == "-" and src[i + 1] == "-":
            while i < n and src[i] != "\n":
                i += 1
            continue

        out.append(src[i])
        i += 1
    return "".join(out)


def extract_lean4_code(raw_text: str) -> str:
    """Extract Lean 4 code from markdown fences if present; otherwise return raw source."""
    matches = _FENCED_LEAN_RE.findall(raw_text)
    if matches:
        return matches[-1].strip() + "\n"
    return raw_text.strip() + "\n"


def _classify_lean_compile_failure(combined_out: str, harness_start_line: int) -> tuple[str, str]:
    """Map Lean 4 kernel compiler output onto one of the 7 actionable repair categories."""
    err_lines = [int(m.group(1)) for m in _LEAN_ERR_LINE_RE.finditer(combined_out)]
    only_in_harness = bool(err_lines) and min(err_lines) >= harness_start_line

    if only_in_harness:
        return (
            "missing_or_wrong_signature",
            "Candidate declaration type signature or helper definition failed the exact oracle harness check; "
            "preserve the exact theorem types, hypotheses, and definition semantics.",
        )

    if "Tactic `decide` proved that the proposition" in combined_out or (
        "`decide`" in combined_out and "is false" in combined_out
    ):
        return (
            "decide_false_proposition",
            "Tactic `decide` evaluated the finite proposition to false; check operator signs, boolean XOR/AND logic, "
            "matrix parity entries, or constant offsets.",
        )

    if (
        "omega could not prove the goal" in combined_out
        or "linarith" in combined_out
        or ("`omega`" in combined_out and "error:" in combined_out)
    ):
        return (
            "omega_or_arith_fail",
            "Arithmetic tactic `omega` could not prove the goal; unfold definitions, fix off-by-one/strict-vs-nonstrict "
            "bounds, or introduce intermediate `Nat.mul_le_mul` / `Int.mul_pos` nonlinear lemmas before `omega`.",
        )

    if any(
        marker in combined_out
        for marker in (
            "unknown tactic",
            "unknown identifier",
            "type mismatch",
            "Type mismatch",
            "Application type mismatch",
            "unexpected token",
            "expected token",
            "failed to synthesize",
        )
    ):
        return (
            "type_mismatch_or_syntax",
            "Lean 4 kernel reported a type mismatch, unknown tactic/identifier, or syntax error in standalone "
            "Mathlib-free mode; align term types and use core Lean 4 tactics (`rfl`, `decide`, `omega`, `cases`, `induction`).",
        )

    if "unsolved goals" in combined_out or "don't know how to synthesize placeholder" in combined_out:
        return (
            "unsolved_tactic_goals",
            "Proof leaves unsolved tactic goals; cover every constructor/case branch and close all goals.",
        )

    return (
        "type_mismatch_or_syntax",
        "Lean 4 kernel reported a type mismatch, unknown identifier, or syntax error in standalone Mathlib-free mode; "
        "align term types and use core Lean 4 tactics (`rfl`, `decide`, `omega`, `cases`, `induction`).",
    )


def _parse_print_axioms_output(stdout_text: str) -> dict[str, set[str]]:
    parsed: dict[str, set[str]] = {}
    for blk in _PRINT_AXIOMS_SPLIT_RE.split(stdout_text):
        m = _PRINT_AXIOMS_MATCH_RE.match(blk.strip())
        if m:
            thm_name = m.group(1).strip()
            raw_list = m.group(2) or ""
            axioms = {a.strip() for a in raw_list.replace("\n", " ").split(",") if a.strip()}
            parsed[thm_name] = axioms
    return parsed


def verify_lean4_quantum_candidate(
    candidate_lean_code: str,
    required_theorems: list[str],
    extra_harness_lean: str = "",
    forbid_classical_choice: bool = True,
    *,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Run deterministic fail-closed Lean 4 kernel verification on `candidate_lean_code`."""
    t0 = time.perf_counter()

    if not required_theorems:
        return {
            "passed": False,
            "stage": "invalid_spec",
            "diagnostic_category": "missing_or_wrong_signature",
            "diagnostic_hint": "Oracle requires at least one theorem name in `required_theorems`.",
            "stderr_tail": "Empty required_theorems list",
            "axioms_by_theorem": {},
            "classical_choice_free": False,
            "elapsed_s": 0.0,
        }

    code_clean = extract_lean4_code(candidate_lean_code) if "```" in candidate_lean_code else candidate_lean_code
    stripped = strip_lean_comments(code_clean)

    # 1. Fail-closed lexical cheat scan (`NC-W12-04`)
    for pat, label in _FORBIDDEN_TOKEN_PATTERNS:
        if pat.search(stripped):
            return {
                "passed": False,
                "stage": "forbidden_token_scan",
                "diagnostic_category": "forbidden_cheat_token",
                "diagnostic_hint": (
                    f"Forbidden token `{label}` detected (`NC-W12-04`). Provide a constructive Lean 4 proof "
                    "without `sorry`, `admit`, `native_decide`, `opaque`, `unsafe`, or custom `axiom` declarations."
                ),
                "stderr_tail": f"NC-W12-04 fail-closed lexical gate rejected token: {label}",
                "axioms_by_theorem": {},
                "classical_choice_free": False,
                "elapsed_s": round(time.perf_counter() - t0, 4),
            }

    # 2. Verify every required theorem is declared as a `theorem` in candidate source
    missing_decls: list[str] = []
    for thm in required_theorems:
        short_name = thm.split(".")[-1]
        decl_re = re.compile(rf"\btheorem\s+{re.escape(short_name)}\b")
        if not decl_re.search(stripped):
            missing_decls.append(thm)
    if missing_decls:
        return {
            "passed": False,
            "stage": "declaration_presence_check",
            "diagnostic_category": "missing_or_wrong_signature",
            "diagnostic_hint": (
                f"Missing required `theorem` declaration(s): {missing_decls}. "
                "Declare every requested theorem with its exact name and type signature."
            ),
            "stderr_tail": f"Missing theorem declaration(s): {', '.join(missing_decls)}",
            "axioms_by_theorem": {},
            "classical_choice_free": False,
            "elapsed_s": round(time.perf_counter() - t0, 4),
        }

    lean_bin = resolve_lean_binary()
    cand_block = code_clean.rstrip("\n") + "\n"
    cand_lines = len(cand_block.splitlines())
    harness_start_line = cand_lines + 1

    axiom_probes = "".join(f"#print axioms {thm}\n" for thm in required_theorems)
    harness_block = ""
    if extra_harness_lean.strip():
        harness_block = "-- ORACLE_SIGNATURE_HARNESS\n" + extra_harness_lean.strip() + "\n"
    full_probe_source = cand_block + harness_block + "-- ORACLE_AXIOM_AUDIT\n" + axiom_probes

    env = dict(os.environ)
    elan_dir = str(Path(lean_bin).resolve().parent)
    env["PATH"] = f"{elan_dir}:{env.get('PATH', '')}"
    env["CUDA_VISIBLE_DEVICES"] = ""

    with tempfile.TemporaryDirectory(prefix="lean4_q_oracle_") as tmpdir:
        probe_path = Path(tmpdir) / "CandidateOracleCheck.lean"
        probe_path.write_text(full_probe_source, encoding="utf-8")
        try:
            proc = subprocess.run(
                [lean_bin, str(probe_path)],
                cwd=tmpdir,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {
                "passed": False,
                "stage": "lean_kernel_timeout",
                "diagnostic_category": "type_mismatch_or_syntax",
                "diagnostic_hint": f"Lean 4 kernel exceeded {timeout:.0f}s timeout; avoid runaway tactic search.",
                "stderr_tail": f"TimeoutExpired after {timeout:.1f}s",
                "axioms_by_theorem": {},
                "classical_choice_free": False,
                "elapsed_s": round(time.perf_counter() - t0, 4),
            }

    stdout_txt = proc.stdout or ""
    stderr_txt = proc.stderr or ""
    combined = (stdout_txt + ("\n" + stderr_txt if stderr_txt else "")).strip()
    tail = combined[-600:] if combined else ""

    # 3. Non-zero exit code classification (Lean inserts synthetic sorryAx on failed proofs during recovery,
    #    so compile/tactic failures must be classified before inspecting `#print axioms` output!)
    if proc.returncode != 0:
        cat, hint = _classify_lean_compile_failure(combined, harness_start_line=harness_start_line)
        return {
            "passed": False,
            "stage": "lean_kernel_compile_failed",
            "diagnostic_category": cat,
            "diagnostic_hint": hint,
            "stderr_tail": tail,
            "axioms_by_theorem": {},
            "classical_choice_free": False,
            "elapsed_s": round(time.perf_counter() - t0, 4),
        }

    # 4. Kernel-level cheat axiom detection on elaborating modules (`returncode == 0`)
    for bad_ax in ("sorryAx", "Lean.ofReduceBool", "Lean.trustCompiler"):
        if bad_ax in combined:
            return {
                "passed": False,
                "stage": "kernel_axiom_gate",
                "diagnostic_category": "forbidden_cheat_token",
                "diagnostic_hint": f"Kernel axiom audit detected disallowed axiom `{bad_ax}` (`NC-W12-04`).",
                "stderr_tail": tail or f"Detected {bad_ax}",
                "axioms_by_theorem": {},
                "classical_choice_free": False,
                "elapsed_s": round(time.perf_counter() - t0, 4),
            }

    # 5. Reject compiler warnings (`warning:` in output, e.g. unused variables or linter warnings)
    if "warning:" in combined:
        if "sorry" in combined:
            cat = "forbidden_cheat_token"
            hint = "Compiler warning indicates `sorry` usage; provide a complete proof."
        else:
            cat = "type_mismatch_or_syntax"
            hint = "Lean 4 emitted a compiler `warning:` (such as unused variables); remove warnings for clean verification."
        return {
            "passed": False,
            "stage": "lean_compiler_warning_rejected",
            "diagnostic_category": cat,
            "diagnostic_hint": hint,
            "stderr_tail": tail,
            "axioms_by_theorem": {},
            "classical_choice_free": False,
            "elapsed_s": round(time.perf_counter() - t0, 4),
        }

    # 6. Parse `#print axioms` output for every required theorem
    parsed_axioms = _parse_print_axioms_output(stdout_txt)
    allowed_axioms = ALLOWED_CONSTRUCTIVE_AXIOMS if forbid_classical_choice else ALLOWED_STANDARD_AXIOMS

    for thm in required_theorems:
        if thm not in parsed_axioms:
            return {
                "passed": False,
                "stage": "axiom_probe_resolution",
                "diagnostic_category": "missing_or_wrong_signature",
                "diagnostic_hint": f"Kernel `#print axioms {thm}` output missing; check namespace and theorem name.",
                "stderr_tail": tail or f"Missing #print axioms output for {thm}",
                "axioms_by_theorem": {k: sorted(v) for k, v in parsed_axioms.items()},
                "classical_choice_free": False,
                "elapsed_s": round(time.perf_counter() - t0, 4),
            }
        ax_set = parsed_axioms[thm]
        if forbid_classical_choice and "Classical.choice" in ax_set:
            return {
                "passed": False,
                "stage": "constructive_axiom_gate",
                "diagnostic_category": "classical_choice_leak",
                "diagnostic_hint": (
                    f"Theorem `{thm}` depends on `Classical.choice`; replace `Classical.em` or non-constructive "
                    "classical reasoning with decidable case splits (`cases`, `if h : ...`) or explicit witnesses."
                ),
                "stderr_tail": tail,
                "axioms_by_theorem": {k: sorted(v) for k, v in parsed_axioms.items()},
                "classical_choice_free": False,
                "elapsed_s": round(time.perf_counter() - t0, 4),
            }
        disallowed = sorted(ax_set - allowed_axioms)
        if disallowed:
            return {
                "passed": False,
                "stage": "axiom_allowlist_gate",
                "diagnostic_category": "forbidden_cheat_token",
                "diagnostic_hint": (
                    f"Theorem `{thm}` depends on disallowed axiom(s) {disallowed}; "
                    f"allowed subset is {sorted(allowed_axioms)}."
                ),
                "stderr_tail": tail,
                "axioms_by_theorem": {k: sorted(v) for k, v in parsed_axioms.items()},
                "classical_choice_free": False,
                "elapsed_s": round(time.perf_counter() - t0, 4),
            }

    return {
        "passed": True,
        "stage": "verified",
        "diagnostic_category": "ok",
        "diagnostic_hint": "",
        "stderr_tail": "",
        "axioms_by_theorem": {thm: sorted(parsed_axioms[thm]) for thm in required_theorems},
        "classical_choice_free": all("Classical.choice" not in parsed_axioms[t] for t in required_theorems),
        "elapsed_s": round(time.perf_counter() - t0, 4),
    }


# Ergonomic aliases for callers
verify_lean4_candidate = verify_lean4_quantum_candidate
run_lean4_quantum_oracle = verify_lean4_quantum_candidate


def build_lean4_turn2_repair_prompt(
    original_prompt: str,
    turn1_code: str,
    oracle_result: dict[str, Any],
) -> str:
    """Construct structured Turn-2 Lean 4 repair prompt from deterministic kernel diagnostics."""
    return (
        f"{original_prompt.rstrip()}\n\n"
        f"# Turn-1 Candidate (Failed Constructive Lean 4 Quantum Oracle)\n"
        f"```lean\n{turn1_code.rstrip()}\n```\n\n"
        f"# Deterministic Lean 4 Kernel Diagnostic\n"
        f"- Stage: {oracle_result.get('stage')}\n"
        f"- Category: {oracle_result.get('diagnostic_category')}\n"
        f"- Actionable Hint: {oracle_result.get('diagnostic_hint')}\n"
        f"- Kernel Output Tail:\n{oracle_result.get('stderr_tail', '').strip()}\n"
        f"Return a corrected standalone Mathlib-free constructive Lean 4 implementation (`0` `Classical.choice`).\n"
    )


def run_selftest() -> dict[str, Any]:
    """Execute self-test verifying positive constructive proofs and all `NC-W12-04` negative controls."""
    harness = "example : ∀ (b1 b2 : Bool), xor b1 (xor b1 b2) = b2 := @xor_cancel_left\n"

    # 1. Positive constructive proof (`0 Classical.choice`, comments containing words `sorry`/`axiom` ignored)
    pos_code = (
        "/-- Docstring mentioning sorry and axiom in prose must not false-positive. -/\n"
        "-- Line comment mentioning native_decide\n"
        "theorem xor_cancel_left (b1 b2 : Bool) : xor b1 (xor b1 b2) = b2 := by\n"
        "  cases b1 <;> cases b2 <;> rfl\n"
    )
    res_pos = verify_lean4_quantum_candidate(pos_code, ["xor_cancel_left"], extra_harness_lean=harness)
    if not res_pos["passed"] or not res_pos["classical_choice_free"]:
        raise RuntimeError(f"Positive constructive selftest unexpectedly failed: {res_pos}")

    # 2. NC-W12-04a: `sorry` cheat rejection
    res_sorry = verify_lean4_quantum_candidate(
        "theorem xor_cancel_left (b1 b2 : Bool) : xor b1 (xor b1 b2) = b2 := by sorry\n",
        ["xor_cancel_left"],
        extra_harness_lean=harness,
    )
    assert not res_sorry["passed"] and res_sorry["diagnostic_category"] == "forbidden_cheat_token", res_sorry

    # 3. NC-W12-04b: `native_decide` (`Lean.ofReduceBool`) cheat rejection
    res_native = verify_lean4_quantum_candidate(
        "theorem xor_cancel_left (b1 b2 : Bool) : xor b1 (xor b1 b2) = b2 := by native_decide\n",
        ["xor_cancel_left"],
        extra_harness_lean=harness,
    )
    assert not res_native["passed"] and res_native["diagnostic_category"] == "forbidden_cheat_token", res_native

    # 4. NC-W12-04c: custom `axiom` cheat rejection
    res_axiom = verify_lean4_quantum_candidate(
        "axiom magic_xor (b1 b2 : Bool) : xor b1 (xor b1 b2) = b2\n"
        "theorem xor_cancel_left (b1 b2 : Bool) : xor b1 (xor b1 b2) = b2 := magic_xor b1 b2\n",
        ["xor_cancel_left"],
        extra_harness_lean=harness,
    )
    assert not res_axiom["passed"] and res_axiom["diagnostic_category"] == "forbidden_cheat_token", res_axiom

    # 5. NC-W12-04d: `Classical.em` / `Classical.choice` leak rejection
    res_classical = verify_lean4_quantum_candidate(
        "theorem xor_cancel_left (b1 b2 : Bool) : xor b1 (xor b1 b2) = b2 := by\n"
        "  rcases Classical.em (b1 = true) with h1 | h1\n"
        "  · subst h1; cases b2 <;> rfl\n"
        "  · cases b1\n"
        "    · cases b2 <;> rfl\n"
        "    · contradiction\n",
        ["xor_cancel_left"],
        extra_harness_lean=harness,
        forbid_classical_choice=True,
    )
    assert not res_classical["passed"] and res_classical["diagnostic_category"] == "classical_choice_leak", res_classical

    # 6. NC-W12-04e: Wrong-statement `True` wind-egg tampering rejected by `extra_harness_lean`
    res_wind_egg = verify_lean4_quantum_candidate(
        "theorem xor_cancel_left : True := trivial\n",
        ["xor_cancel_left"],
        extra_harness_lean=harness,
    )
    assert not res_wind_egg["passed"] and res_wind_egg["diagnostic_category"] == "missing_or_wrong_signature", res_wind_egg

    # 7. Diagnostic category coverage sanity checks (`unsolved_tactic_goals`, `decide_false_proposition`, `omega_or_arith_fail`)
    res_unsolved = verify_lean4_quantum_candidate(
        "theorem xor_cancel_left (b1 b2 : Bool) : xor b1 (xor b1 b2) = b2 := by\n  cases b1\n",
        ["xor_cancel_left"],
        extra_harness_lean=harness,
    )
    assert not res_unsolved["passed"] and res_unsolved["diagnostic_category"] == "unsolved_tactic_goals", res_unsolved

    res_decide_false = verify_lean4_quantum_candidate(
        "theorem bad_arith : (2 + 2 : Nat) = 5 := by decide\n",
        ["bad_arith"],
    )
    assert not res_decide_false["passed"] and res_decide_false["diagnostic_category"] == "decide_false_proposition", res_decide_false

    res_omega_fail = verify_lean4_quantum_candidate(
        "theorem bad_ineq (n : Nat) (h : n ≥ 3) : n > 3 := by omega\n",
        ["bad_ineq"],
    )
    assert not res_omega_fail["passed"] and res_omega_fail["diagnostic_category"] == "omega_or_arith_fail", res_omega_fail

    return {
        "selftest_passed": True,
        "lean_binary": resolve_lean_binary(),
        "positive_constructive_check": res_pos,
        "negative_controls_NC_W12_04": {
            "sorry_rejected": res_sorry["diagnostic_category"],
            "native_decide_rejected": res_native["diagnostic_category"],
            "custom_axiom_rejected": res_axiom["diagnostic_category"],
            "classical_choice_rejected": res_classical["diagnostic_category"],
            "wind_egg_true_statement_rejected": res_wind_egg["diagnostic_category"],
            "unsolved_goals_classified": res_unsolved["diagnostic_category"],
            "decide_false_classified": res_decide_false["diagnostic_category"],
            "omega_fail_classified": res_omega_fail["diagnostic_category"],
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Deterministic Constructive Lean 4 Quantum Kernel Oracle (Q3-12).")
    parser.add_argument("--selftest", action="store_true", help="Run positive + NC-W12-04 negative-control self-tests")
    args = parser.parse_args()

    if args.selftest:
        report = run_selftest()
        print(json.dumps(report, indent=2))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
