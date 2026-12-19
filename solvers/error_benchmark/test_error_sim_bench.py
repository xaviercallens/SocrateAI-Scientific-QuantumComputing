"""QC-W23: re-runs the benchmark and re-derives a few values on a different path (exact enumeration over bit patterns)."""
import itertools, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bench_error_sims as B

def test_all_hypotheses_and_negative_controls():
    r = B.run()
    assert r['H_A']['passed'] and r['NC_A']['rejected_where_required'] and r['H_B']['passed'] and r['H_B']['NC_B_rejected'] and r['H_C']['passed']

def test_exact_tail_matches_pattern_enumeration():
    for d, p in ((3, 0.1), (5, 0.2), (7, 0.05)):
        s = 0.0
        for bits in itertools.product((0, 1), repeat=d):
            if sum(bits) * 2 > d:
                s += math.prod(p if b else 1 - p for b in bits)
        assert math.isclose(s, B.exact_tail(d, p), rel_tol=1e-12)

def test_negative_control_broken_decoder_is_detected():
    import random
    rng = random.Random(1)
    d, p, n = 5, 0.1, 50000
    z = B.zscore(B.mc_ler(d, p, n, rng, decoder='first_bit'), B.exact_tail(d, p), n)
    assert abs(z) > 5
