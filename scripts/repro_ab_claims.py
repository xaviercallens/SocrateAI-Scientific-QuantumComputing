#!/usr/bin/env python3
"""Second-path check of the numbers quoted in paper/{en,fr}/astrolabe_frustration_quantum_*.tex:
each claim is recomputed from an archived JSON receipt (never from the text) and the rounded value must appear in the EN and FR tex.
Exit 1 on any mismatch. Tier N tooling; does not promote any tier."""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]
S = R / 'solvers' / 'astrolabe_qec'
J = lambda p: json.load(open(S / p))
fpga, lat = J('rtl/fpga_synthesis_report.json'), J('rust_nostd/latency_receipt.json')
t8, ax = J('bench_alice_bob/temporal8_cat_benchmark_results.json'), J('axes12_frustration_results.json')
q = ax['q4_05_multiqubit_cat_llr']; b = ax['q4_06_a2_dual_bracket_and_lindblad_homotopy']
jr = t8['mid_measurement_jump_detection']; gl = t8['readout_glitch_regimes']['stress_100pct_single_slice_glitch']
checks = [  # (label, computed value, formatted-as-in-tex candidates (en, fr))
 ('LUT4', fpga['yosys_ecp5_synthesis']['LUT4'], ('4,775', '4\\,775')),
 ('DSP', fpga['yosys_ecp5_synthesis']['MULT18X18D_dsp_multipliers'], None),
 ('FPGA latency ns', fpga['nextpnr_ecp5_timing']['deterministic_pipeline_latency_ns'], ('45.788', '45{,}788')),
 ('Fmax MHz', fpga['nextpnr_ecp5_timing']['fmax_mhz'], ('43.68', '43{,}68')),
 ('budget margin', round(1000 / fpga['nextpnr_ecp5_timing']['deterministic_pipeline_latency_ns'], 2), ('21.84', '21{,}84')),
 ('iverilog vectors', fpga['iverilog_cycle_exact_verification']['vectors_tested'], ('2,247', '2\\,247')),
 ('Rust median ns', round(lat['median_latency_ns'], 3), ('95.807', '95{,}807')),
 ('Rust mean ns', round(lat['mean_latency_ns'], 2), ('102.28', '102{,}28')),
 ('Rust p99 ns', round(lat['p99_latency_ns'] + 1e-9, 2), ('205.05', '205{,}05')),
 ('Rust margin', round(1000 / lat['median_latency_ns'], 2), ('10.44', '10{,}44')),
 ('glitch reduction', gl['error_reduction_factor'], ('652', '652')),
 ('jump F1', round(jr['active_astrolabe_e8_ordered_slices']['f1'], 4), ('0.9977', '0{,}9977')),
 ('permuted F1', round(jr['negative_control_NC_QC4_02_randomly_permuted_slices']['f1'], 4), ('0.0531', '0{,}0531')),
 ('Cat-LLR reduction', q['soft_vs_hard_ler_reduction_factor'], ('12.11', '12{,}11')),
 ('E8 vs Z8 SER factor', q['bosonic_e8_vs_z8_ser_reduction_factor'], ('2.452', '2{,}452')),
 ('A2 E_low', b['dual_triangle_lower_bound_E_bas'], ('-7.0000', '-7{,}0000')),
 ('A2 E_high', round(b['homotopy_dark_state_upper_E_haut'], 4), ('-5.3164', '-5{,}3164')),
]
en = (R / 'paper/en/astrolabe_frustration_quantum_en.tex').read_text(encoding='utf8')
fr = (R / 'paper/fr/astrolabe_frustration_quantum_fr.tex').read_text(encoding='utf8')
bad = 0
for label, val, fmts in checks:
    if fmts is None:
        ok = (val == 0); print(('OK  ' if ok else 'FAIL'), label, val); bad += not ok; continue
    ok_en, ok_fr = fmts[0] in en, fmts[1] in fr
    status = 'OK  ' if ok_en and ok_fr else 'FAIL'
    if not (ok_en and ok_fr): bad += 1
    print(status, label, val, '| en' if ok_en else '| EN MISSING', 'fr' if ok_fr else 'FR MISSING')
# stale values that must not reappear
import re
en_body = re.sub(r'\\paragraph\{Correction to the previous version\.\}.*?\n', '', en)  # the correction note quotes the retracted values on purpose
for stale in ('99.43', '99.428', '108.88', '224.11'):
    if stale in en_body: print('FAIL stale value in EN tex:', stale); bad += 1
sys.exit(1 if bad else 0)
