"""QC-W22 v2: re-executes every hard-negative task (chosen passes, rejected fails), checks seal and leakage vs held-out."""
import hashlib, json, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
SHARD = HERE / 'shards_candidate' / 'wave22_hardneg_v2_cpu.jsonl'
sys.path.insert(0, str(HERE))

def _run(code, test):
    with tempfile.NamedTemporaryFile('w', suffix='.py', delete=False) as f:
        f.write(code + '\n' + test); p = f.name
    r = subprocess.run([sys.executable, p], capture_output=True, timeout=30)
    Path(p).unlink()
    return r.returncode == 0

def rows():
    return [json.loads(l) for l in SHARD.read_text().splitlines()]

def test_count_and_seal():
    r = rows()
    assert len(r) == 32 and len({x['task_id'] for x in r}) == 32
    seal = json.loads(Path(str(SHARD) + '.sha256.json').read_text())
    assert hashlib.sha256(SHARD.read_bytes()).hexdigest() == seal['sha256']

def test_oracle_chosen_passes_rejected_fails():
    for x in rows():
        assert _run(x['chosen_code'], x['test_harness']), x['task_id']
        assert not _run(x['rejected_turn1_code'], x['test_harness']), x['task_id']

def test_no_chosen_equals_rejected():
    assert all(x['chosen_code'] != x['rejected_turn1_code'] for x in rows())

def test_leakage_vs_heldout_below_threshold():
    import independent_leakage_w21 as L
    held = []
    for f in ('amendment_q1_tasks.json', 'ood_w5_tasks.json'):
        for t in json.load(open(HERE / 'tasks' / f)):
            if t['split'] in ('validation', 'test_ext') or f.startswith('ood'):
                held += [L.prep(t[k]) for k in ('reference_code', 'wrong_code') if t.get(k)]
    mx = max(L.sim(L.prep(x[k]), h) for x in rows() for k in ('chosen_code', 'rejected_turn1_code') for h in held)
    assert mx < 0.85, mx

def test_window_bug_is_rare_not_length_detectable():
    import os, subprocess
    env = dict(os.environ, W_SHARD='wave22_hardneg_v2_cpu.jsonl')
    out = subprocess.run([sys.executable, str(HERE / 'check_equivalent_mutants_w21.py')], capture_output=True, text=True, env=env).stdout
    d = json.loads(out)
    assert d['zero_diff_tasks'] == []
    assert all(v < 5000 for k, v in d['per_task'].items() if 'window' in k)
