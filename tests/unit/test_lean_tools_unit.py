"""Unit and counterfactual negative-control tests for Lean 4 gate tools (sorry_grep, statement_lock)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "solvers" / "astrolabe_qec" / "tools"))
import sorry_grep as SG  # noqa: E402
import statement_lock as SL  # noqa: E402


def test_sorry_grep_self_test_and_nc2_nested_comments() -> None:
    assert SG.self_test() == 0
    assert SG.main(["--self-test"]) == 0

    # NC-2: nested block comment containing sorry must be ignored; sorry after closing must be caught
    hidden = "/- outer\n/- inner sorry -/\nstill comment admit -/\ntheorem ok : True := trivial\n"
    assert not SG.BAD.search(SG.strip(hidden))

    exposed = "/- outer /- inner -/ -/\ntheorem broken : False := by sorry\n"
    assert SG.BAD.search(SG.strip(exposed))


def test_sorry_grep_scan_and_main_clean_vs_dirty(tmp_path: Path) -> None:
    clean = tmp_path / "Clean.lean"
    clean.write_text('/-- 0 sorry -/\ntheorem ok : True := trivial\n', encoding="utf-8")
    assert SG.scan([str(tmp_path)]) == []
    assert SG.main([str(tmp_path)]) == 0

    dirty = tmp_path / "Dirty.lean"
    dirty.write_text("theorem bad : True := by native_decide\n", encoding="utf-8")
    hits = SG.scan([str(tmp_path)])
    assert len(hits) == 1 and "native_decide" in hits[0]
    assert SG.main([str(tmp_path)]) == 1


def test_statement_lock_strip_and_statement_text() -> None:
    src = "/- outer /- nested -/ -/\n-- tail comment\ntheorem foo (x : Nat) (h : (x = x)) := by\n  rfl\n"
    stripped = SL.strip_comments(src)
    assert "nested" not in stripped and "tail comment" not in stripped
    # Also check line comment at EOF without trailing newline
    assert "eof" not in SL.strip_comments("def a := 1 -- eof")

    body = SL.statement_text("theorem t (a : (Nat)) : True := by trivial", 0, "theorem")
    assert body == "theorem t (a : (Nat)) : True"
    def_body = SL.statement_text("def d (x : Nat) := x + 1", 0, "def")
    assert "x + 1" in def_body


def test_statement_lock_lifecycle_update_check_changed_removed_added_unlocked(tmp_path: Path) -> None:
    f1 = tmp_path / "A.lean"
    f2 = tmp_path / "B.lean"
    lock_file = tmp_path / "lock.json"
    f1.write_text("theorem t1 : True := trivial\ndef d1 : Nat := 1\n", encoding="utf-8")
    f2.write_text("theorem t2 : True := trivial\n", encoding="utf-8")

    # Initial check before lock exists -> UNLOCKED (exit 0)
    assert SL.main(["--check", str(f1)], root=tmp_path, lock_path=lock_file) == 0

    # Lock f1 only
    assert SL.main(["--update", str(f1)], root=tmp_path, lock_path=lock_file) == 0
    assert SL.main(["--check", str(f1), str(f2)], root=tmp_path, lock_path=lock_file) == 0

    # Adding a new lemma is allowed (ADDED)
    f1.write_text("theorem t1 : True := trivial\ndef d1 : Nat := 1\nlemma helper : True := trivial\n", encoding="utf-8")
    assert SL.main(["--check", str(f1)], root=tmp_path, lock_path=lock_file) == 0

    # Changing a theorem proof body only keeps hash identical!
    f1.write_text("theorem t1 : True := by exact True.intro\ndef d1 : Nat := 1\n", encoding="utf-8")
    assert SL.main(["--check", str(f1)], root=tmp_path, lock_path=lock_file) == 0

    # Weakening a locked theorem statement -> CHANGED (exit 1)
    f1.write_text("theorem t1 : True -> True := fun h => h\ndef d1 : Nat := 1\n", encoding="utf-8")
    assert SL.main(["--check", str(f1)], root=tmp_path, lock_path=lock_file) == 1

    # Removing a locked declaration -> REMOVED (exit 1)
    f1.write_text("theorem t1 : True := trivial\n", encoding="utf-8")
    assert SL.main(["--check", str(f1)], root=tmp_path, lock_path=lock_file) == 1
