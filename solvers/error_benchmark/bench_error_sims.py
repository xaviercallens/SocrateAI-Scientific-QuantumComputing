#!/usr/bin/env python3
"""QC-W23 error-simulation benchmark (pure stdlib, CPU). See prereg/QC-W23-ERROR-SIM-BENCH.json.
Tier N, proposed (awaiting review). Validates simulator machinery and the (d+1)/2 exponent structure, not physical constants."""
import json, math, random, sys, hashlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'cat_noise_models'))
import cat_noise_models as M

SEED, SHOTS = 20261219, 100000

def exact_tail(d, p):
    return sum(math.comb(d, k) * p**k * (1 - p)**(d - k) for k in range((d + 1) // 2, d + 1))

def mc_ler(d, p, shots, rng, decoder='majority'):
    err = 0
    for _ in range(shots):
        bits = [rng.random() < p for _ in range(d)]
        out = (sum(bits) * 2 > d) if decoder == 'majority' else bits[0]
        err += out
    return err / shots

def zscore(ler_mc, ler_ex, shots):
    var = max(ler_ex * (1 - ler_ex), 1e-12) / shots
    return (ler_mc - ler_ex) / math.sqrt(var)

def slope(xs, ys):
    lx, ly = [math.log(x) for x in xs], [math.log(y) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)

def run():
    rng = random.Random(SEED)
    out = {'seed': SEED, 'shots': SHOTS, 'prereg': 'QC-W23-ERROR-SIM-BENCH', 'tier': 'N (proposed, awaiting review)'}
    # H-A and NC-A
    A, ncA = [], []
    for d in (3, 5, 7):
        for p in (0.02, 0.05, 0.1, 0.2):
            ex = exact_tail(d, p)
            m = mc_ler(d, p, SHOTS, rng); z = zscore(m, ex, SHOTS)
            nc = mc_ler(d, p, SHOTS, rng, decoder='first_bit'); znc = zscore(nc, ex, SHOTS)
            A.append({'d': d, 'p': p, 'exact': ex, 'mc': m, 'z': round(z, 3)})
            ncA.append({'d': d, 'p': p, 'z_first_bit': round(znc, 2), 'differs_by_5sigma': abs(p - ex) > 5 * math.sqrt(ex * (1 - ex) / SHOTS)})
    out['H_A'] = {'points': A, 'max_abs_z': max(abs(r['z']) for r in A), 'passed': all(abs(r['z']) < 4 for r in A)}
    must = [r for r in ncA if r['differs_by_5sigma']]
    out['NC_A'] = {'points': ncA, 'rejected_where_required': all(abs(r['z_first_bit']) > 5 for r in must), 'n_required': len(must)}
    # H-B and NC-B
    B = []
    for d in (3, 5):
        ps_small = [1e-3, 2e-3]
        ex_small = slope(ps_small, [exact_tail(d, p) for p in ps_small])
        ps_mid = [0.04, 0.06, 0.08, 0.12]
        ex_mid = slope(ps_mid, [exact_tail(d, p) for p in ps_mid])
        mc_mid = slope(ps_mid, [mc_ler(d, p, SHOTS, rng) for p in ps_mid])
        B.append({'d': d, 'model_exponent': (d + 1) // 2, 'exact_small_p_slope': round(ex_small, 4), 'exact_mid_slope': round(ex_mid, 4),
                  'mc_mid_slope': round(mc_mid, 4), 'ok_small': abs(ex_small - (d + 1) // 2) < 0.05, 'ok_mc': abs(mc_mid - ex_mid) < 0.25,
                  'nc_wrong_exponent_d_rejected': abs(ex_small - d) >= 0.05})
    out['H_B'] = {'points': B, 'passed': all(r['ok_small'] and r['ok_mc'] for r in B), 'NC_B_rejected': all(r['nc_wrong_exponent_d_rejected'] for r in B)}
    # H-C
    viol, n = 0, 0
    for d in (3, 5, 9, 15):
        for a2 in (4.0, 8.0):
            prev = None
            for k in (1e-6, 1e-5, 1e-4, 1e-3, 1e-2):
                v = M.rep_cat_ler_2302_06639(d, a2, k)
                n += 1
                if v is None:
                    prev = float('inf'); continue
                if prev is not None and (prev == float('inf') or v < prev):
                    viol += 1
                prev = v
    thr_none = M.rep_cat_ler_2302_06639(5, 8.0, 0.013 / (8.0 ** 0.86) * 1.0001) is None
    out['H_C'] = {'points': n, 'monotonicity_violations': viol, 'returns_none_at_threshold': thr_none, 'passed': viol == 0 and thr_none}
    # informational spread across profiles (not a test)
    prof = M.load_profiles(); spread = {}
    for name, v in prof.items():
        if name.startswith('_'): continue
        ks = v['k1_k2'] if isinstance(v['k1_k2'], list) else [v['k1_k2']]
        spread[name] = {'unsourced': 'UNSOURCED' in v['source'], 'ref_ler_d15_alpha2_8': [M.rep_cat_ler_2302_06639(15, 8.0, k) for k in ks]}
    out['informational_profile_spread'] = spread
    out['all_passed'] = out['H_A']['passed'] and out['NC_A']['rejected_where_required'] and out['H_B']['passed'] and out['H_B']['NC_B_rejected'] and out['H_C']['passed']
    return out

if __name__ == '__main__':
    r = run()
    path = HERE / 'out_error_sim_bench.json'
    path.write_text(json.dumps(r, indent=1, sort_keys=True) + '\n')
    (HERE / 'out_error_sim_bench.sha256').write_text(hashlib.sha256(path.read_bytes()).hexdigest() + '\n')
    print(json.dumps({k: r[k] for k in ('all_passed',)}), 'max|z|=', r['H_A']['max_abs_z'], 'H_B', r['H_B']['passed'], r['H_B']['NC_B_rejected'], 'H_C', r['H_C']['passed'], 'NC_A', r['NC_A']['rejected_where_required'], r['NC_A']['n_required'])
    sys.exit(0 if r['all_passed'] else 1)
