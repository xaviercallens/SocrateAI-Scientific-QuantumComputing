"""QC-W21: Python reference vs Rust (cargo example dump_grid) parity, plus explicit divergence checks."""
import json, math, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import cat_noise_models as m

CRATE = Path(__file__).resolve().parents[1] / 'cat_minimax'

def rust_grid():
    p = subprocess.run(['cargo', 'run', '--release', '--quiet', '--example', 'dump_grid'], cwd=CRATE, text=True, capture_output=True, check=True)
    return [json.loads(l) for l in p.stdout.splitlines() if l.strip()]

def test_python_matches_rust_reference_grid():
    rows = rust_grid()
    assert len(rows) == 3 * 2 * 4 * 5
    n_checked = n_none = 0
    for r in rows:
        py = m.rep_cat_ler_2302_06639(r['d'], r['alpha_sq'], r['k1_k2'], r['px_sat'])
        if r['ler'] is None:
            assert py is None; n_none += 1; continue
        assert py is not None and math.isclose(py, r['ler'], rel_tol=1e-12), (r, py)
        n_checked += 1
    assert n_checked > 60

def test_negative_control_wrong_threshold_is_detected():
    rows = [r for r in rust_grid() if r['ler'] is not None][:10]
    old = m.CONSTANTS['p_threshold_2302_06639']['value']
    m.CONSTANTS['p_threshold_2302_06639']['value'] = 0.00113
    try:
        diffs = [not math.isclose(m.rep_cat_ler_2302_06639(r['d'], r['alpha_sq'], r['k1_k2'], r['px_sat']) or 0.0, r['ler'], rel_tol=1e-6) for r in rows]
    finally:
        m.CONSTANTS['p_threshold_2302_06639']['value'] = old
    assert any(diffs)

def test_harness_variant_diverges_from_reference():
    d = m.divergence_at(5, 8.0, 1e-4)
    assert d['ratio'] is not None and abs(d['ratio'] - 1.0) > 0.1, d

def test_profiles_flag_unsourced():
    prof = m.load_profiles()
    assert prof['anb_2023_default']['k1_k2'] == 1e-5
    assert sum('UNSOURCED' in v['source'] for k, v in prof.items() if not k.startswith('_')) >= 5
