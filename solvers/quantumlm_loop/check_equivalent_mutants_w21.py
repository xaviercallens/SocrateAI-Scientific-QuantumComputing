#!/usr/bin/env python3
"""QC-W21 self-audit (producer-side, NOT an independent verification): equivalent-mutant check for all 32 tasks.
For each task, chosen and rejected are exec'd and compared on 5000 random inputs generated per family. A task whose
outputs never differ would be an equivalent mutant (invalid hard negative)."""
import json, random, sys
from pathlib import Path
SHARD = Path(__file__).resolve().parent / 'shards_candidate' / 'wave21_hardneg_cpu.jsonl'

def gen(tid, rng):
    if tid.startswith('w21_carry'):
        return ('add_mod', (rng.randrange(1024), rng.randrange(1024)))
    if tid.startswith('w21_hamming'):
        return ('correct', ([rng.randint(0, 1) for _ in range(7)],))
    if tid.startswith('w21_window'):
        return ('fold', ([rng.randint(0, 1) for _ in range(rng.randint(12, 24))],))
    n = int(tid.rsplit('_n', 1)[1])
    return ('cz_chain', ([rng.randint(0, 1) for _ in range(n)], [rng.randint(0, 1) for _ in range(n)]))

def main():
    rng = random.Random(20261222)
    bad, report = [], {}
    for line in SHARD.read_text().splitlines():
        r = json.loads(line)
        g, b = {}, {}
        exec(r['chosen_code'], g); exec(r['rejected_turn1_code'], b)
        diffs = 0
        for _ in range(5000):
            fn, args = gen(r['task_id'], rng)
            import copy
            if g[fn](*copy.deepcopy(args)) != b[fn](*copy.deepcopy(args)):
                diffs += 1
        report[r['task_id']] = diffs
        if diffs == 0:
            bad.append(r['task_id'])
    print(json.dumps({'min_diffs_of_5000': min(report.values()), 'zero_diff_tasks': bad, 'per_task': report}, indent=0))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
