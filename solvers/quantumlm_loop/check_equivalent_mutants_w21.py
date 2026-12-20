#!/usr/bin/env python3
"""QC-W21 self-audit (producer-side, NOT an independent verification): equivalent-mutant check for all 32 tasks.

For each task, chosen and rejected are executed in isolated dictionaries and compared on random inputs
generated per family. A task whose outputs never differ would be an equivalent mutant (invalid hard negative).
"""

from __future__ import annotations

import copy
import json
import os
import random
import sys
from pathlib import Path
from typing import Any

SHARD = Path(__file__).resolve().parent / "shards_candidate" / os.environ.get("W_SHARD", "wave21_hardneg_cpu.jsonl")


def gen(tid: str, rng: random.Random) -> tuple[str, tuple[Any, ...]]:
    if "carry" in tid:
        return ("add_mod", (rng.randrange(1024), rng.randrange(1024)))
    if "hamming" in tid:
        return ("correct", ([rng.randint(0, 1) for _ in range(7)],))
    if "window" in tid:
        return ("fold", ([rng.randint(0, 1) for _ in range(rng.randint(12, 24))],))
    n = int(tid.rsplit("_n", 1)[1])
    return ("cz_chain", ([rng.randint(0, 1) for _ in range(n)], [rng.randint(0, 1) for _ in range(n)]))


def evaluate_shard(shard_path: Path = SHARD, n_trials: int = 5000, seed: int = 20261222) -> dict[str, Any]:
    rng = random.Random(seed)
    bad: list[str] = []
    report: dict[str, int] = {}
    for line in shard_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        g: dict[str, Any] = {}
        b: dict[str, Any] = {}
        # Executes synthetic Python task snippets from local audited shards in isolated namespaces.
        exec(r["chosen_code"], g)  # noqa: S102
        exec(r["rejected_turn1_code"], b)  # noqa: S102
        diffs = 0
        for _ in range(n_trials):
            fn, args = gen(r["task_id"], rng)
            if g[fn](*copy.deepcopy(args)) != b[fn](*copy.deepcopy(args)):
                diffs += 1
        report[r["task_id"]] = diffs
        if diffs == 0:
            bad.append(r["task_id"])
    return {
        "min_diffs_of_5000": min(report.values()) if report else 0,
        "n_trials": n_trials,
        "zero_diff_tasks": bad,
        "per_task": report,
    }


def main(shard_path: Path | None = None, n_trials: int = 5000) -> int:
    target = SHARD if shard_path is None else shard_path
    res = evaluate_shard(shard_path=target, n_trials=n_trials)
    print(json.dumps(res, indent=0))
    return 1 if res["zero_diff_tasks"] else 0


if __name__ == "__main__":
    sys.exit(main())
