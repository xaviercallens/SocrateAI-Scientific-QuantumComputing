#!/usr/bin/env python3
"""QC-W21 independent leakage check (second path, not importing the producers' helpers).

Similarity = max(difflib ratio on AST-normalised dumps, Jaccard of token 4-shingles) after:
stripping docstrings/comments, renaming identifiers by first appearance, keeping literals.
Lean/non-Python text: whitespace/comment-normalised tokens.
Pools: held-out = amendment_q1 validation + test_ext (+ ood_w5).
Candidates = every shard task (chosen, rejected, repair texts).
Reports max similarity per shard vs held-out, floors val>=16 / test_ext>=16, and within-shard maxima.
Exit 1 if any candidate-vs-heldout similarity >= 0.85 or a floor fails.
"""

from __future__ import annotations

import ast
import difflib
import glob
import json
import re
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent


def _strip_leading_docstring(body: list[ast.stmt]) -> list[ast.stmt]:
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        return body[1:] or [ast.Pass()]
    return body


class Norm(ast.NodeTransformer):
    def __init__(self) -> None:
        self.m: dict[str, str] = {}

    def _n(self, name: str) -> str:
        return self.m.setdefault(name, f"v{len(self.m)}")

    def visit_Name(self, node: ast.Name) -> ast.Name:
        node.id = self._n(node.id)
        return node

    def visit_arg(self, node: ast.arg) -> ast.arg:
        node.arg = self._n(node.arg)
        node.annotation = None
        return node

    def visit_Module(self, node: ast.Module) -> ast.Module:
        node.body = _strip_leading_docstring(node.body)
        self.generic_visit(node)
        return node

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef:
        node.name = self._n(node.name)
        node.returns = None
        node.body = _strip_leading_docstring(node.body)
        self.generic_visit(node)
        return node


def norm(text: str) -> str:
    try:
        t = ast.parse(text)
        t = Norm().visit(t)
        return ast.dump(t, annotate_fields=False)
    except SyntaxError:
        cleaned = re.sub(r"--.*|/-.*?-/", " ", text, flags=re.DOTALL)
        return " ".join(cleaned.split())


def shingles(s: str, k: int = 4) -> set[tuple[str, ...]]:
    toks = re.findall(r"[A-Za-z_]+|\d+|\S", s)
    return {tuple(toks[i : i + k]) for i in range(max(1, len(toks) - k + 1))}


def prep(text: str) -> tuple[str, set[tuple[str, ...]]]:
    n = norm(text)
    return (n, shingles(n))


def sim(pa: tuple[str, set[tuple[str, ...]]], pb: tuple[str, set[tuple[str, ...]]], ratio: bool = True) -> float:
    """Jaccard of 4-shingles; difflib ratio only when Jaccard >= 0.5 (speed gate, declared heuristic)."""
    sa, sb = pa[1], pb[1]
    j = len(sa & sb) / max(1, len(sa | sb))
    if j < 0.5 or not ratio:
        return j
    return max(j, difflib.SequenceMatcher(None, pa[0], pb[0], autojunk=False).ratio())


def texts(row: dict[str, Any]) -> list[tuple[str, set[tuple[str, ...]]]]:
    out = []
    for k in ("chosen_code", "rejected_turn1_code", "view_a_prime_code", "symmetry_view_a_prime"):
        v = row.get(k)
        if isinstance(v, str) and v.strip():
            out.append(prep(v))
    return out


def run_leakage_audit(
    tasks_dir: Path | None = None,
    shard_paths: list[Path] | None = None,
) -> tuple[bool, dict[str, Any]]:
    t_dir = (HERE / "tasks") if tasks_dir is None else tasks_dir
    held: list[tuple[str, list[tuple[str, set[tuple[str, ...]]]]]] = []
    counts: dict[str, int] = {}
    for fname in ("amendment_q1_tasks.json", "ood_w5_tasks.json"):
        with (t_dir / fname).open(encoding="utf-8") as fh:
            for t in json.load(fh):
                counts[t["split"]] = counts.get(t["split"], 0) + 1
                if t["split"] in ("validation", "test_ext") or fname.startswith("ood"):
                    held.append((t["task_id"], [prep(t[k]) for k in ("reference_code", "wrong_code") if t.get(k)]))
    floors = {"validation": counts.get("validation", 0), "test_ext": counts.get("test_ext", 0)}
    report: dict[str, Any] = {"floors": floors, "shards": {}}
    ok = floors["validation"] >= 16 and floors["test_ext"] >= 16
    if shard_paths is None:
        files = [
            Path(p)
            for p in sorted(
                glob.glob(str(HERE / "shards" / "*.jsonl")) + glob.glob(str(HERE / "shards_candidate" / "*.jsonl"))
            )
        ]
    else:
        files = list(shard_paths)
    for fpath in files:
        with fpath.open(encoding="utf-8") as fh:
            rows = [json.loads(line) for line in fh if line.strip()]
        cand = [(r["task_id"], x) for r in rows for x in texts(r)]
        mx, who = 0.0, None
        for tid, x in cand:
            for hid, hs in held:
                for h in hs:
                    s = sim(x, h)
                    if s > mx:
                        mx, who = s, (tid, hid)
        wmx = 0.0
        for i, (ti, xi) in enumerate(cand):
            for tj, xj in cand[i + 1 :]:
                if ti != tj:
                    wmx = max(wmx, sim(xi, xj, ratio=False))
        report["shards"][fpath.name] = {
            "n_tasks": len(rows),
            "max_vs_heldout": round(mx, 4),
            "argmax": who,
            "max_within_shard_info": round(wmx, 4),
        }
        if mx >= 0.85:
            ok = False
    return ok, report


def main(tasks_dir: Path | None = None, shard_paths: list[Path] | None = None) -> int:
    ok, report = run_leakage_audit(tasks_dir=tasks_dir, shard_paths=shard_paths)
    print(json.dumps(report, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
