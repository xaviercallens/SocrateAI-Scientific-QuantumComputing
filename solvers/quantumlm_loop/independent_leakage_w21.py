#!/usr/bin/env python3
"""QC-W21 independent leakage check (second path, not importing the producers' helpers).
Similarity = max(difflib ratio on AST-normalised dumps, Jaccard of token 4-shingles) after: stripping docstrings/comments,
renaming identifiers by first appearance, keeping literals. Lean/non-Python text: whitespace/comment-normalised tokens.
Pools: held-out = amendment_q1 validation + test_ext (+ ood_w5). Candidates = every shard task (chosen, rejected, repair texts).
Reports max similarity per shard vs held-out, floors val>=16 / test_ext>=16, and within-shard maxima (informational).
Exit 1 if any candidate-vs-heldout similarity >= 0.85 or a floor fails."""
import ast, difflib, glob, json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent

class Norm(ast.NodeTransformer):
    def __init__(self):
        self.m = {}
    def _n(self, name):
        return self.m.setdefault(name, f'v{len(self.m)}')
    def visit_Name(self, node):
        node.id = self._n(node.id); return node
    def visit_arg(self, node):
        node.arg = self._n(node.arg); node.annotation = None; return node
    def visit_FunctionDef(self, node):
        node.name = self._n(node.name); node.returns = None
        if node.body and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0], 'value', None), ast.Constant) and isinstance(node.body[0].value.value, str):
            node.body = node.body[1:] or [ast.Pass()]
        self.generic_visit(node); return node

def norm(text):
    try:
        t = ast.parse(text)
        t = Norm().visit(t)
        return ast.dump(t, annotate_fields=False)
    except SyntaxError:
        t = re.sub(r'--.*|/-.*?-/', ' ', text, flags=re.S)
        return ' '.join(t.split())

def shingles(s, k=4):
    toks = re.findall(r"[A-Za-z_]+|\d+|\S", s)
    return {tuple(toks[i:i + k]) for i in range(max(1, len(toks) - k + 1))}

def prep(text):
    n = norm(text)
    return (n, shingles(n))


def sim(pa, pb, ratio=True):
    """Jaccard of 4-shingles; difflib ratio only when Jaccard >= 0.5 (speed gate, declared heuristic)."""
    sa, sb = pa[1], pb[1]
    j = len(sa & sb) / max(1, len(sa | sb))
    if j < 0.5 or not ratio:
        return j
    return max(j, difflib.SequenceMatcher(None, pa[0], pb[0], autojunk=False).ratio())


def texts(row):
    out = []
    for k in ('chosen_code', 'rejected_turn1_code', 'view_a_prime_code', 'symmetry_view_a_prime'):
        v = row.get(k)
        if isinstance(v, str) and v.strip():
            out.append(prep(v))
    return out

def main():
    held, counts = [], {}
    for f, key in (('amendment_q1_tasks.json', None), ('ood_w5_tasks.json', None)):
        for t in json.load(open(HERE / 'tasks' / f)):
            counts[t['split']] = counts.get(t['split'], 0) + 1
            if t['split'] in ('validation', 'test_ext') or f.startswith('ood'):
                held.append((t['task_id'], [prep(t[k]) for k in ('reference_code', 'wrong_code') if t.get(k)]))
    floors = {'validation': counts.get('validation', 0), 'test_ext': counts.get('test_ext', 0)}
    report = {'floors': floors, 'shards': {}}
    ok = floors['validation'] >= 16 and floors['test_ext'] >= 16
    for f in sorted(glob.glob(str(HERE / 'shards' / '*.jsonl')) + glob.glob(str(HERE / 'shards_candidate' / '*.jsonl'))):
        rows = [json.loads(l) for l in open(f)]
        cand = [(r['task_id'], x) for r in rows for x in texts(r)]
        mx, who = 0.0, None
        for tid, x in cand:
            for hid, hs in held:
                for h in hs:
                    s = sim(x, h)
                    if s > mx:
                        mx, who = s, (tid, hid)
        # within-shard (informational): different tasks only
        wmx = 0.0
        for i, (ti, xi) in enumerate(cand):
            for tj, xj in cand[i + 1:]:
                if ti != tj:
                    wmx = max(wmx, sim(xi, xj, ratio=False))
        report['shards'][Path(f).name] = {'n_tasks': len(rows), 'max_vs_heldout': round(mx, 4), 'argmax': who, 'max_within_shard_info': round(wmx, 4)}
        if mx >= 0.85:
            ok = False
    print(json.dumps(report, indent=1))
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main())
