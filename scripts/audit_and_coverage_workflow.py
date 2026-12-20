#!/usr/bin/env python3
"""QC-W25 automated code-audit & >=95% core coverage workflow (CPU-only, pure stdlib).

Implements the Wilson (2017) / FAIR4RS (2022) / Ramalho et al. (2024) / Ye & Palsberg (2026)
engineering checklist as an executable verification loop with honest scope reporting:
  - Tier-1 Active CPU Core (14 pure-stdlib production modules): >=95.0% line & >=90.0% combined line+branch.
  - Tier-2 Optional-dependency files (qutip/qiskit/dynamiqs/flint/jax/gudhi/chromadb/torch): counted transparently,
    never faked with mocks.

Usage:
  python3 scripts/audit_and_coverage_workflow.py [--skip-rust] [--out PATH]
Exit 0 iff all static, epistemic, unit/integration, coverage-ratchet, and Rust gates pass.
Tier N tooling (proposed, awaiting independent verifier & H-TIER).
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

ACTIVE_CORE_MODULES: tuple[str, ...] = (
    "scripts/audit_and_coverage_workflow.py",
    "scripts/lint_forbidden_wording.py",
    "scripts/repro_ab_claims.py",
    "solvers/astrolabe_qec/tools/sorry_grep.py",
    "solvers/astrolabe_qec/tools/statement_lock.py",
    "solvers/cat_noise_models/cat_noise_models.py",
    "solvers/error_benchmark/bench_error_sims.py",
    "solvers/error_benchmark/bench_w24_loop.py",
    "solvers/error_benchmark/bench_w24_opt_iter2.py",
    "solvers/quantumlm_loop/build_w21_hardneg_shard.py",
    "solvers/quantumlm_loop/build_w22_hardneg_v2_shard.py",
    "solvers/quantumlm_loop/check_equivalent_mutants_w21.py",
    "solvers/quantumlm_loop/independent_leakage_w21.py",
    "solvers/quantumlm_loop/leakage_hygiene.py",
)

OPTIONAL_DEPS: frozenset[str] = frozenset({
    "chromadb", "cvxpy", "dynamiqs", "flint", "gudhi", "jax", "matplotlib",
    "mpmath", "networkx", "numpy", "pymatching", "qiskit", "qiskit_aer",
    "qrisp", "qualtran", "qutip", "scipy", "stim", "torch",
})

RUST_CRATES: tuple[str, ...] = (
    "solvers/cat_minimax",
    "solvers/riesz6",
    "solvers/astrolabe_qec/rust_nostd",
    "solvers/leech_decoder",
)


def classify_python_repo(root: Path = ROOT) -> dict[str, int]:
    """Honestly inventory every Python file in the repo by runtime dependency tier."""
    active_set = set(ACTIVE_CORE_MODULES)
    total = 0
    active_found = 0
    optional_dep_files = 0
    other_stdlib_or_tests = 0
    for p in sorted(root.rglob("*.py")):
        if any(part in p.parts for part in (".git", "target", "__pycache__", ".lake", "dist")):
            continue
        total += 1
        rel = p.relative_to(root).as_posix()
        if rel in active_set:
            active_found += 1
            continue
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError:
            other_stdlib_or_tests += 1
            continue
        imps: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imps.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imps.add(node.module.split(".")[0])
        if imps & OPTIONAL_DEPS:
            optional_dep_files += 1
        else:
            other_stdlib_or_tests += 1
    return {
        "total_py_files": total,
        "tier1_active_core_modules": active_found,
        "tier2_optional_dep_gated_files": optional_dep_files,
        "other_stdlib_scripts_and_tests": other_stdlib_or_tests,
    }


def parse_coverage_json(cov_data: dict[str, Any]) -> dict[str, Any]:
    """Extract statement and combined line+branch coverage metrics from coverage.py JSON."""
    totals = cov_data["totals"]
    num_stmts = int(totals["num_statements"])
    cov_lines = int(totals["covered_lines"])
    num_branches = int(totals.get("num_branches", 0))
    cov_branches = int(totals.get("covered_branches", 0))
    stmt_pct = (100.0 * cov_lines / num_stmts) if num_stmts > 0 else 0.0
    denom = num_stmts + num_branches
    combined_pct = (100.0 * (cov_lines + cov_branches) / denom) if denom > 0 else 0.0
    per_file: dict[str, dict[str, float | int]] = {}
    for fname, fdata in sorted(cov_data.get("files", {}).items()):
        s = fdata["summary"]
        ns = int(s["num_statements"])
        cl = int(s["covered_lines"])
        per_file[fname] = {
            "statements": ns,
            "covered_lines": cl,
            "statement_pct": round((100.0 * cl / ns) if ns > 0 else 0.0, 2),
            "combined_pct": round(float(s["percent_covered"]), 2),
        }
    return {
        "num_statements": num_stmts,
        "covered_lines": cov_lines,
        "num_branches": num_branches,
        "covered_branches": cov_branches,
        "statement_coverage_pct": round(stmt_pct, 2),
        "combined_line_branch_pct": round(combined_pct, 2),
        "per_file": per_file,
    }


def run_command_gate(
    name: str,
    cmd: list[str],
    cwd: Path = ROOT,
    env_extra: dict[str, str] | None = None,
    timeout: int = 300,
) -> dict[str, Any]:
    """Execute one audit command gate safely (shell=False) and return a concise receipt."""
    env = dict(os.environ)
    env["PATH"] = f"/opt/pipx/bin:/opt/cargo/bin:{env.get('PATH', '')}"
    if env_extra:
        env.update(env_extra)
    proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, check=False)
    tail_lines = (proc.stdout + "\n" + proc.stderr).strip().splitlines()[-4:]
    return {
        "gate": name,
        "cmd": cmd,
        "returncode": proc.returncode,
        "passed": proc.returncode == 0,
        "tail": tail_lines,
    }


def evaluate_gates(
    gate_results: list[dict[str, Any]],
    cov_metrics: dict[str, Any],
    min_stmt_pct: float = 95.0,
    min_combined_pct: float = 90.0,
) -> dict[str, Any]:
    """Combine command gates and coverage ratchets into an explicit pass/fail verdict."""
    failed = [g["gate"] for g in gate_results if not g["passed"]]
    stmt_ok = cov_metrics["statement_coverage_pct"] >= min_stmt_pct
    comb_ok = cov_metrics["combined_line_branch_pct"] >= min_combined_pct
    if not stmt_ok:
        failed.append(f"coverage_statements<{min_stmt_pct}")
    if not comb_ok:
        failed.append(f"coverage_combined<{min_combined_pct}")
    return {
        "all_passed": len(failed) == 0,
        "failed_gates": failed,
        "statement_ratchet_passed": stmt_ok,
        "combined_ratchet_passed": comb_ok,
        "min_statement_pct": min_stmt_pct,
        "min_combined_pct": min_combined_pct,
    }


def _find_tool(name: str) -> str:
    found = shutil.which(name, path=f"/opt/pipx/bin:/opt/cargo/bin:{os.environ.get('PATH', '')}")
    return found if found is not None else name


def run_workflow(
    root: Path = ROOT,
    skip_rust: bool = False,
    out_path: Path | None = None,
    min_stmt_pct: float = 95.0,
    min_combined_pct: float = 90.0,
) -> dict[str, Any]:
    """Run all static, epistemic, unit/integration coverage, and Rust gates end-to-end."""
    py = sys.executable
    core_list = list(ACTIVE_CORE_MODULES)
    gates: list[dict[str, Any]] = [
        run_command_gate("ruff_core", [_find_tool("ruff"), "check", *core_list], cwd=root),
        run_command_gate("mypy_core", [_find_tool("mypy"), *core_list], cwd=root),
        run_command_gate("lint_forbidden_wording", [py, "scripts/lint_forbidden_wording.py"], cwd=root),
        run_command_gate("sorry_grep_self_test", [py, "solvers/astrolabe_qec/tools/sorry_grep.py", "--self-test"], cwd=root),
        run_command_gate("sorry_grep_lean", [py, "solvers/astrolabe_qec/tools/sorry_grep.py", "lean"], cwd=root),
        run_command_gate("repro_ab_claims", [py, "scripts/repro_ab_claims.py"], cwd=root),
    ]

    lean_files = sorted(str(p.relative_to(root / "lean")) for p in (root / "lean" / "CatCircuits").glob("*.lean"))
    gates.append(
        run_command_gate(
            "statement_lock_check",
            [py, str(root / "solvers/astrolabe_qec/tools/statement_lock.py"), "--check", *lean_files],
            cwd=root / "lean",
            env_extra={"LEAN_PROJECT_ROOT": str(root / "lean")},
        )
    )

    with tempfile.TemporaryDirectory() as tmp:
        cov_file = str(Path(tmp) / ".coverage")
        cov_json = Path(tmp) / "cov.json"
        cov_env = {"COVERAGE_FILE": cov_file}
        pytest_cmd = [
            py, "-m", "coverage", "run",
            "-m", "pytest", "-q",
            "tests/unit",
            "tests/integration",
            "solvers/cat_noise_models",
            "solvers/error_benchmark",
            "solvers/quantumlm_loop/test_wave21_hardneg_shard.py",
            "solvers/quantumlm_loop/test_wave22_hardneg_v2_shard.py",
            "paper/test_foundational_and_experimental_papers.py",
        ]
        gates.append(run_command_gate("pytest_with_coverage", pytest_cmd, cwd=root, env_extra=cov_env))
        gates.append(
            run_command_gate("coverage_json_export", [py, "-m", "coverage", "json", "-o", str(cov_json)], cwd=root, env_extra=cov_env)
        )
        cov_data = json.loads(cov_json.read_text(encoding="utf-8")) if cov_json.exists() else {"totals": {"num_statements": 0, "covered_lines": 0}, "files": {}}

    cov_metrics = parse_coverage_json(cov_data)

    if not skip_rust:
        cargo = _find_tool("cargo")
        for crate in RUST_CRATES:
            gates.append(run_command_gate(f"cargo_test_{Path(crate).name}", [cargo, "test", "--release"], cwd=root / crate))

    verdict = evaluate_gates(gates, cov_metrics, min_stmt_pct=min_stmt_pct, min_combined_pct=min_combined_pct)
    report: dict[str, Any] = {
        "experiment_id": "QC-W25-CODE-AUDIT-COVERAGE95",
        "prereg": "prereg/QC-W25-CODE-AUDIT-COVERAGE95.json",
        "tier": "N / B (proposed, awaiting independent verifier & H-TIER)",
        "repo_inventory": classify_python_repo(root),
        "coverage": cov_metrics,
        "gates": gates,
        "verdict": verdict,
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        out_path.with_suffix(".sha256").write_text(
            hashlib.sha256(out_path.read_bytes()).hexdigest() + "\n", encoding="utf-8"
        )
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run QC-W25 code audit and >=95% core coverage workflow.")
    ap.add_argument("--skip-rust", action="store_true", help="Skip cargo test --release crates")
    ap.add_argument("--out", type=Path, default=None, help="Optional JSON receipt output path")
    ap.add_argument("--min-stmt", type=float, default=95.0, help="Minimum core statement coverage pct")
    ap.add_argument("--min-combined", type=float, default=90.0, help="Minimum core combined line+branch coverage pct")
    args = ap.parse_args(argv)
    report = run_workflow(
        root=ROOT,
        skip_rust=args.skip_rust,
        out_path=args.out,
        min_stmt_pct=args.min_stmt,
        min_combined_pct=args.min_combined,
    )
    v = report["verdict"]
    c = report["coverage"]
    print(
        json.dumps({
            "all_passed": v["all_passed"],
            "statement_coverage_pct": c["statement_coverage_pct"],
            "combined_line_branch_pct": c["combined_line_branch_pct"],
            "failed_gates": v["failed_gates"],
            "repo_inventory": report["repo_inventory"],
        })
    )
    return 0 if v["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
