#!/usr/bin/env python3
"""QC-W21: Rust (decode_e8_temporal8) vs RTL (iverilog) parity, tiered by input range.
Tier IN  : |y| <= 2^12 (tie classes, roots, random): must match exactly.
Tier EDGE: |y| near 2^14 / 2^15 : mismatches are REPORTED (RTL is 16-bit, Rust i32), not asserted.
Usage: parity_rust_rtl_w20.py  -> prints JSON, exit 1 if tier IN has any mismatch.
"""
import json, subprocess, sys, tempfile, random
from pathlib import Path
RTL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(RTL_DIR))
from run_fpga_flow import generate_verilog_testbench  # noqa: E402
CRATE = RTL_DIR.parent / 'rust_nostd'

def vectors(tier, seed=20261221):
    rng = random.Random(seed)
    out = []
    if tier == 'IN':
        for base in range(-16, 17, 4):                      # tie classes: residues 0/2 mod 4
            for _ in range(20):
                out.append([base + 2 * rng.randint(0, 1) + 4 * rng.randint(-1, 1) for _ in range(8)])
        for c in (-4096, -33, -2, 0, 2, 33, 4096):
            out.append([c] * 8)
        for _ in range(1500):
            out.append([rng.randint(-4096, 4096) for _ in range(8)])
    else:
        for c in (-32768, -32767, 32767, 16384, -16384, 16383, 20000):
            out.append([c] * 8)
        for _ in range(300):
            out.append([rng.choice([-32768, -32767, -20000, 16384, 20000, 32767, rng.randint(-32768, 32767)]) for _ in range(8)])
    return out

def run_tier(tier, tmp):
    ys = vectors(tier)
    p = subprocess.run(['cargo', 'run', '--release', '--quiet', '--example', 'dump_vectors'], cwd=CRATE,
                       input='\n'.join(' '.join(map(str, y)) for y in ys) + '\n', text=True, capture_output=True, check=True)
    vec = tmp / f'vec_{tier}.txt'
    vec.write_text(p.stdout)
    n = len(p.stdout.strip().splitlines())
    tb = tmp / f'tb_{tier}.v'
    generate_verilog_testbench(tb, vec, n)
    exe = tmp / f'sim_{tier}.vvp'
    subprocess.run(['iverilog', '-g2005', '-o', str(exe), str(RTL_DIR / 'astrolabe_e8_decoder.v'), str(tb)], check=True)
    r = subprocess.run(['vvp', str(exe)], text=True, capture_output=True)
    line = [line_item for line_item in r.stdout.splitlines() if 'RTL_SIM' in line_item]
    return {'n': n, 'result': line[-1] if line else r.stdout[-200:]}

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        res = {'IN': run_tier('IN', tmp), 'EDGE': run_tier('EDGE', tmp)}
    print(json.dumps(res, indent=1))
    sys.exit(0 if 'RTL_SIM_PASS' in res['IN']['result'] else 1)
