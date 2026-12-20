"""Compare verifier receipt with producer receipt (reading receipt JSON only). Prints a markdown table."""
import json, math, sys
V = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "verification/ext_noise_verifier_receipt.json"))["cells"]
P = json.load(open("external_brief/noise_robustness_receipt.json"))
PC = P["cells"]
pmap = {
 "H1_sigma0.15": "H1_iid_sigma_0.15", "H1_sigma0.2": "H1_iid_sigma_0.20", "H1_sigma0.25": "H1_iid_sigma_0.25",
 "H2_common_delta0.05": "H2_common_mode_delta_0.05", "H2_common_delta0.1": "H2_common_mode_delta_0.10", "H2_common_delta0.15": "H2_common_mode_delta_0.15",
 "H2_randdir_delta0.05": "H2_random_direction_delta_0.05", "H2_randdir_delta0.1": "H2_random_direction_delta_0.10", "H2_randdir_delta0.15": "H2_random_direction_delta_0.15",
 "H3_ar1_rho0.0": "H3_ar1_rho_0.0", "H3_ar1_rho0.5": "H3_ar1_rho_0.5", "H3_ar1_rho0.9": "H3_ar1_rho_0.9",
 "H4_leak_p0.01": "H4_leakage_p_0.01", "H4_leak_p0.03": "H4_leakage_p_0.03",
 "H5_xtalk_eps0.02": "H5_crosstalk_eps_0.02", "H5_xtalk_eps0.05": "H5_crosstalk_eps_0.05"}

def z(k1, n1, k2, n2):
    p = (k1 + k2) / (n1 + n2)
    if p in (0, 1): return 0.0
    return (k1 / n1 - k2 / n2) / math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))

print("| cell | prod E8int SER | ver E8int SER | z | prod Z8 SER | ver Z8 SER | z | ver E8 float SER (full-prec.) | ver E8 float-on-quantised | prod ratio (int) | ver ratio (int) | ver ratio (float) |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
fails = []
for vk, pk in pmap.items():
    v, p = V[vk], PC[pk]
    ze = z(v["k_e8_int"], v["n"], p["e8"]["errors"], p["e8"]["trials"])
    zz = z(v["k_z8"], v["n"], p["z8"]["errors"], p["z8"]["trials"])
    if abs(ze) > 2 or abs(zz) > 2: fails.append((vk, round(ze, 2), round(zz, 2)))
    rint_ = v["k_z8"] / v["k_e8_int"] if v["k_e8_int"] else float("nan")
    print(f"| {vk} | {p['e8']['ser']:.4f} | {v['ser_e8_int']:.4f} | {ze:+.2f} | {p['z8']['ser']:.4f} | {v['ser_z8']:.4f} | {zz:+.2f} | {v['ser_e8']:.5f} | {v['ser_e8_floatq']:.5f} | {p['ratio_z8_over_e8']:.3f} | {rint_:.3f} | {v['ratio']:.3f} |")
print("\n|z|>2 cells (int E8 or Z8):", fails)
print("\nFloat-reference cells vs producer's EXPL float refs (Wilson):")
fr = P["exploratory_not_preregistered"]["float_reference_cells"]
for s, vk in ((0.15, "H1_sigma0.15"), (0.20, "H1_sigma0.2"), (0.25, "H1_sigma0.25")):
    f = fr[f"float_reference_iid_sigma_{s:.2f}"]
    lo, hi = f["e8"]["wilson95"]; v = V[vk]
    zf = z(v["k_e8"], v["n"], f["e8"]["errors"], f["e8"]["trials"])
    print(f"sigma {s}: producer float E8 {f['e8']['ser']:.4f} [{lo:.4f},{hi:.4f}]  ver float E8 {v['ser_e8']:.5f}  inside_wilson={lo<=v['ser_e8']<=hi}  z={zf:+.2f}; Z8 prod {f['z8']['ser']:.4f} ver {v['ser_z8']:.4f}; ratio prod {f['ratio_z8_over_e8']:.2f} ver {v['ratio']:.2f}")
h6 = P["h6_float_reference_cell"]
v = V["H1_sigma0.2"]
print("H6 producer float ref cell (sigma .2):", h6["e8"]["ser"], " verifier float:", v["ser_e8"], " verifier int:", v["ser_e8_int"], " producer int:", PC["H1_iid_sigma_0.20"]["e8"]["ser"])
print("mismatch int vs float on same quantised input (all cells, total decodes):", sum(c.get("mismatch_int_vs_float_on_quantised", 0) for c in V.values() if isinstance(c, dict) and "n" in c))
