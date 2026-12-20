"""Unit and negative-control tests for scripts/: lint_forbidden_wording, repro_ab_claims, audit_and_coverage_workflow."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import audit_and_coverage_workflow as AWF  # noqa: E402
import lint_forbidden_wording as LFW  # noqa: E402
import repro_ab_claims as RAC  # noqa: E402


def test_lint_forbidden_wording_clean_and_nc3_injections(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "_superseded").mkdir()
    (tmp_path / "paper" / "usecases").mkdir(parents=True)
    (tmp_path / "prereg").mkdir()
    (tmp_path / "lean").mkdir()

    # Clean docs + superseded forbidden word ignored + Lean report-only does not fail exit code
    (tmp_path / "docs" / "clean.md").write_text("Tier N proposed awaiting review.\n", encoding="utf-8")
    (tmp_path / "docs" / "_superseded" / "old.md").write_text("garanti total\n", encoding="utf-8")
    (tmp_path / "lean" / "M.lean").write_text("/-- 0 axiome -/\ntheorem t : True := trivial\n", encoding="utf-8")
    assert LFW.main(root=tmp_path) == 0

    # Missing directory handled cleanly
    assert LFW.scan("*.md", "nonexistent_dir", root=tmp_path) == []

    # NC-3a: forbidden wording in docs/*.md fails
    (tmp_path / "docs" / "bad.md").write_text("This guarantees quantum supremacy.\n", encoding="utf-8")
    assert LFW.main(root=tmp_path) == 1
    (tmp_path / "docs" / "bad.md").unlink()

    # NC-3b: forbidden wording in paper/usecases/*.tex fails
    (tmp_path / "paper" / "usecases" / "bad.tex").write_text("Cette preuve est enti\\`erement v\\'erifi\\'ee et garantie.\n", encoding="utf-8")
    assert LFW.main(root=tmp_path) == 1
    (tmp_path / "paper" / "usecases" / "bad.tex").unlink()

    # NC-3c: forbidden wording in prereg/*.json fails
    (tmp_path / "prereg" / "bad.json").write_text('{"claim": "zero axioms needed"}\n', encoding="utf-8")
    assert LFW.main(root=tmp_path) == 1


def test_repro_ab_claims_passes_and_nc3_rejects_missing_or_stale() -> None:
    assert RAC.main(root=ROOT) == 0

    en_orig = (ROOT / "paper/en/astrolabe_frustration_quantum_en.tex").read_text(encoding="utf-8")
    fr_orig = (ROOT / "paper/fr/astrolabe_frustration_quantum_fr.tex").read_text(encoding="utf-8")

    # Missing required metric fails
    bad_cnt, _ = RAC.verify_claims(root=ROOT, en_text=en_orig.replace("4,775", "9,999"), fr_text=fr_orig)
    assert bad_cnt >= 1

    # NC-3: stale retracted latency in EN body fails
    bad_en, lines_en = RAC.verify_claims(root=ROOT, en_text=en_orig + "\nExtra 99.43 ns.\n", fr_text=fr_orig)
    assert bad_en >= 1 and any("stale value in EN" in ln for ln in lines_en)

    # NC-3: stale retracted latency in FR body fails
    bad_fr, lines_fr = RAC.verify_claims(root=ROOT, en_text=en_orig, fr_text=fr_orig + "\nExtra 99{,}43 ns.\n")
    assert bad_fr >= 1 and any("stale value in FR" in ln for ln in lines_fr)


def test_audit_workflow_classify_parse_gates_and_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Build tiny synthetic repo for classify_python_repo
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "repro_ab_claims.py").write_text("import json\n", encoding="utf-8")
    (tmp_path / "ext_mod.py").write_text("import numpy\nfrom qiskit import QuantumCircuit\n", encoding="utf-8")
    (tmp_path / "broken.py").write_text("def bad(:\n", encoding="utf-8")
    (tmp_path / "plain.py").write_text("import math\n", encoding="utf-8")
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "skip.py").write_text("x = 1\n", encoding="utf-8")

    inv = AWF.classify_python_repo(tmp_path)
    assert inv["total_py_files"] == 4
    assert inv["tier1_active_core_modules"] == 1
    assert inv["tier2_optional_dep_gated_files"] == 1
    assert inv["other_stdlib_scripts_and_tests"] == 2

    # parse_coverage_json normal & zero-statement edge
    parsed = AWF.parse_coverage_json({
        "totals": {"num_statements": 100, "covered_lines": 96, "num_branches": 20, "covered_branches": 18},
        "files": {
            "a.py": {"summary": {"num_statements": 100, "covered_lines": 96, "percent_covered": 95.0}},
            "empty.py": {"summary": {"num_statements": 0, "covered_lines": 0, "percent_covered": 100.0}},
        },
    })
    assert parsed["statement_coverage_pct"] == 96.0
    assert parsed["combined_line_branch_pct"] == 95.0
    assert parsed["per_file"]["empty.py"]["statement_pct"] == 0.0

    # run_command_gate pass & fail + env_extra
    ok_g = AWF.run_command_gate("ok", [sys.executable, "-c", "import os; print(os.environ['W25_TEST'])"], cwd=tmp_path, env_extra={"W25_TEST": "hi"})
    assert ok_g["passed"] is True and "hi" in ok_g["tail"][-1]
    fail_g = AWF.run_command_gate("fail", [sys.executable, "-c", "import sys; sys.exit(2)"], cwd=tmp_path)
    assert fail_g["passed"] is False and fail_g["returncode"] == 2

    # evaluate_gates pass and failure modes
    v_ok = AWF.evaluate_gates([ok_g], parsed, min_stmt_pct=95.0, min_combined_pct=90.0)
    assert v_ok["all_passed"] is True
    v_bad = AWF.evaluate_gates(
        [fail_g],
        {"statement_coverage_pct": 80.0, "combined_line_branch_pct": 75.0},
        min_stmt_pct=95.0,
        min_combined_pct=90.0,
    )
    assert not v_bad["all_passed"]
    assert len(v_bad["failed_gates"]) == 3

    # _find_tool fallback
    assert AWF._find_tool("definitely_nonexistent_tool_xyz_2026") == "definitely_nonexistent_tool_xyz_2026"

    # CLI main() wrapper without recursive pytest invocation
    stub_report = {
        "repo_inventory": inv,
        "coverage": parsed,
        "verdict": v_ok,
    }
    monkeypatch.setattr(AWF, "run_workflow", lambda **_kw: stub_report)
    assert AWF.main(["--skip-rust"]) == 0


def test_audit_workflow_run_workflow_with_stubbed_gates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Exercise run_workflow() orchestration and SHA-256 receipt emission without recursive pytest."""
    (tmp_path / "lean" / "CatCircuits").mkdir(parents=True)
    (tmp_path / "lean" / "CatCircuits" / "M.lean").write_text("theorem t : True := trivial\n", encoding="utf-8")

    def fake_gate(name: str, cmd: list[str], cwd: Path = ROOT, env_extra=None, timeout: int = 300):
        if name == "coverage_json_export":
            out_idx = cmd.index("-o") + 1
            Path(cmd[out_idx]).write_text(
                json.dumps({
                    "totals": {"num_statements": 100, "covered_lines": 97, "num_branches": 20, "covered_branches": 19},
                    "files": {"m.py": {"summary": {"num_statements": 100, "covered_lines": 97, "percent_covered": 96.67}}},
                }),
                encoding="utf-8",
            )
        return {"gate": name, "cmd": cmd, "returncode": 0, "passed": True, "tail": ["ok"]}

    monkeypatch.setattr(AWF, "run_command_gate", fake_gate)
    out_receipt = tmp_path / "receipt.json"
    rep = AWF.run_workflow(root=tmp_path, skip_rust=False, out_path=out_receipt)
    assert rep["verdict"]["all_passed"] is True
    assert out_receipt.exists() and out_receipt.with_suffix(".sha256").exists()
    assert any(g["gate"].startswith("cargo_test_") for g in rep["gates"])
