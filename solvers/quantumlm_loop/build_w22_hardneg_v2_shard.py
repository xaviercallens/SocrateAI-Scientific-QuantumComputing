#!/usr/bin/env python3
"""QC-W22: hardened v2 of the W21 candidate shard (v1 is kept untouched; correction added beside it, LL-38).
Only the 8 window_fold tasks change: the planted bug now drops the LAST window only when len(bits) % k == 0
(rare boundary-fold omission), instead of always shortening the output. The harness must therefore include lengths
that are multiples of k. Output: shards_candidate/wave22_hardneg_v2_cpu.jsonl (+ .sha256.json)."""
import hashlib, json, sys
from pathlib import Path
import build_w21_hardneg_shard as V1
OUT = V1.HERE / 'shards_candidate' / 'wave22_hardneg_v2_cpu.jsonl'

def fam_window_v2(k):
    prompt = (f"Write `fold(bits)` returning the list of majority votes over every full sliding window of length {k} "
              f"(windows start at 0..len-{k}); a window votes 1 iff strictly more than half its bits are 1. "
              f"Inputs shorter than {k} give an empty list.")
    good = (f"def fold(bits):\n    out = []\n    for s in range(len(bits) - {k} + 1):\n"
            f"        out.append(1 if 2 * sum(bits[s:s + {k}]) > {k} else 0)\n    return out\n")
    bad = good.replace("    return out\n", f"    if out and len(bits) % {k} == 0:\n        out.pop()\n    return out\n")
    test = (f"import random\nrng = random.Random({k})\n"
            f"for n in (0, {k} - 1, {k}, {k} + 1, 17, 2 * {k}, 3 * {k}, 24):\n"
            f"    bits = [rng.randint(0, 1) for _ in range(n)]\n"
            f"    exp = [1 if 2 * sum(bits[s:s + {k}]) > {k} else 0 for s in range(n - {k} + 1)]\n"
            f"    assert fold(bits) == exp, n\n")
    return f"w22_window_fold_v2_k{k}", "window", prompt, good, bad, test

def main():
    tasks = [fam_window_v2(k) for k in range(3, 11)]
    tasks = [t for t in V1_tasks() if not t[0].startswith('w21_window')] + tasks
    rows, bad = [], 0
    for tid, dom, prompt, good, badc, test in tasks:
        ok_g, ok_b = V1.run(good, test), V1.run(badc, test)
        if not ok_g or ok_b:
            bad += 1; print('ORACLE FAIL', tid, ok_g, ok_b)
        rows.append({'task_id': tid, 'domain': dom, 'language': 'python', 'split': 'train', 'wave': 22, 'prompt': prompt,
                     'chosen_code': good, 'rejected_turn1_code': badc, 'test_harness': test,
                     'oracle_verified': bool(ok_g and not ok_b), 'turn1_diagnostic_category': 'planted_rare_bug',
                     'negative_control': 'rejected code must fail the harness'})
    if bad: sys.exit(1)
    OUT.write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows))
    h = hashlib.sha256(OUT.read_bytes()).hexdigest()
    Path(str(OUT) + '.sha256.json').write_text(json.dumps({'file': OUT.name, 'sha256': h, 'n_tasks': len(rows), 'cpu_only': True, 'supersedes_beside': 'wave21_hardneg_cpu.jsonl'}, indent=1) + '\n')
    print(len(rows), 'tasks', h)

def V1_tasks():
    t = [V1.fam_carry(w) for w in range(1, 9)] + [V1.fam_hamming(p) for p in range(1, 8)]
    t.append(V1.fam_hamming_offbyone())
    t += [V1.fam_window(k) for k in range(3, 11)] + [V1.fam_frame(n) for n in range(3, 11)]
    return t

if __name__ == '__main__':
    main()
