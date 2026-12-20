# EXT-NOISE-ROBUSTNESS-01 — independent verifier report

**Verdict: PASS with documented discrepancies (proposed tier N — awaiting H-TIER).**
Producer's numerical claims reproduce on a second path (float-reference and integer-decoder) *provided* the transmitted-point distribution is the producer's 50/50 coset mixture. Two issues to log (see §4): (D1) the prereg wording "uniform over lattice points" is not what the producer sampled; (D2) the producer's headline *inversions* (H-2, H-3 ρ=0.5) are properties of the S=4 integer decoder, not of the E8 lattice — in float reference they do not occur (except AR(1) ρ=0.9).

> **Independence note:** the verifier is the same model family as the producer, so independence is **partial**. Mitigations: implementation written from the prereg alone (producer's study script not read until after the float path ran); different RNG (numpy PCG64 vs Python `random`), different seeds, vectorised numpy decoder (Conway–Sloane) vs producer's pure-Python; 4× trials. The integer decoder was used as a **black box** (`external_brief/reproduce_2_results.py::decode_e8_multiplier_free`) with the verifier's own quantiser. The study script was read only afterwards, to diagnose D1.

## 1. What was run

| item | value |
|---|---|
| Verifier code | `verification/ext_noise_verifier.py` (+ `ext_noise_integer_adapter.py`, `ext_noise_compare.py`, `ext_noise_decoder_check.py`, `ext_noise_coset_diag.py`, `ext_noise_halfup_test.py`) |
| Environment | python3.12 venv `/tmp/vnoise`, numpy 2.5.5 |
| Trials / cell | 40 000 (producer: 10 000); producer seed 20261226 **not** used |
| Run A (prereg-literal: uniform over lattice points in [-2,2]^8; P(D8 coset)=195313/228081) | seed 77031415, `--integer --trials 40000`, 24.4 s → `ext_noise_verifier_receipt.json` (sha256 `fe3d94bf…ee71`) |
| Run B (producer-like: 50/50 coset mixture) | seed 31415926, `--integer --trials 40000 --coset-mix 0.5`, 22.8 s → `ext_noise_verifier_receipt_coset50.json` (sha256 `30d356f8…a2b4`) |
| Decoder sanity | `ext_noise_decoder_check.py`: 200 000 random y → decoded point ∈ E8, locally optimal vs all 240 roots (max gain 0), never farther than transmitted point at σ=0.25 |

Commands: `/tmp/vnoise/bin/python verification/ext_noise_verifier.py --integer --trials 40000 --seed 77031415`; same with `--seed 31415926 --coset-mix 0.5 --out verification/ext_noise_verifier_receipt_coset50.json`; `ext_noise_compare.py [receipt]`.

## 2. Float-reference comparison (full-precision nearest-E8 point vs Z⁸ rounding)

Producer's float references exist only for iid (receipt `exploratory_not_preregistered.float_reference_cells`). Verifier values from Run B (Run A in brackets):

| σ | producer float E8 SER [Wilson] | verifier float E8 SER | inside Wilson? | producer Z8 | verifier Z8 | ratio prod → ver |
|---|---|---|---|---|---|---|
| 0.15 | 0.0003 [0.0001, 0.0009] | 0.00032 (0.00022) | yes (yes) | 0.0077 | 0.0076 (0.0071) | 25.7 → 23.2 (31.6) |
| 0.20 | 0.0306 [0.0274, 0.0342] | 0.0294 (0.0289) | yes (yes) | 0.0930 | 0.0943 (0.0951) | 3.04 → 3.20 (3.30) |
| 0.25 | 0.2039 [0.1961, 0.2119] | 0.1999 (0.1977) | yes (yes) | 0.3099 | 0.3067 (0.3079) | 1.52 → 1.53 (1.56) |

Float path **agrees** with the producer's float references (all inside Wilson intervals). Float-reference ratios for all channels (Run B / Run A): H-2 common-mode δ=.05/.10/.15 → 12.8/5.14/1.88 (15.4/5.36/1.82); random-direction 15.8/7.56/3.51 (25.6/6.66/3.49); H-3 ρ=0/.5/.9 → 3.32/1.47/0.30 (3.14/1.49/0.30); H-4 1.45/1.32 (1.47/1.36); H-5 22.4/8.2 (21.9/7.0), periodic-boundary variant of H-5 also E8 ≤ Z8.

## 3. Integer S=4 decoder (producer's `decode_e8_multiplier_free`, black box) vs producer receipt

Quantiser: verifier's own `rint(4y)`. Run B (50/50 cosets), 40 000 trials vs producer's 10 000; z = pooled two-proportion statistic.

| cell | prod E8 SER | ver E8 SER | z | prod Z8 | ver Z8 | z |
|---|---|---|---|---|---|---|
| H1 σ=.15 | 0.0035 | 0.0033 | −0.27 | 0.0062 | 0.0076 | +1.42 |
| H1 σ=.20 | 0.0769 | 0.0708 | **−2.12** | 0.1006 | 0.0943 | −1.92 |
| H1 σ=.25 | 0.2751 | 0.2779 | +0.56 | 0.3103 | 0.3067 | −0.70 |
| H2 common δ=.05 | 0.0093 | 0.0080 | −1.23 | 0.0116 | 0.0115 | −0.06 |
| H2 common δ=.10 | 0.0345 | 0.0352 | +0.32 | 0.0316 | 0.0301 | −0.81 |
| H2 common δ=.15 | 0.1267 | 0.1231 | −0.96 | 0.0789 | 0.0754 | −1.19 |
| H2 rand-dir δ=.05 | 0.0069 | 0.0073 | +0.47 | 0.0119 | 0.0130 | +0.90 |
| H2 rand-dir δ=.10 | 0.0249 | 0.0250 | +0.07 | 0.0404 | 0.0414 | +0.45 |
| H2 rand-dir δ=.15 | 0.0959 | 0.0939 | −0.63 | 0.1325 | 0.1254 | −1.90 |
| H3 ρ=0 | 0.0734 | 0.0704 | −1.05 | 0.0949 | 0.0950 | +0.02 |
| H3 ρ=.5 | 0.0947 | 0.0972 | +0.76 | 0.0896 | 0.0872 | −0.77 |
| H3 ρ=.9 | 0.1721 | 0.1659 | −1.49 | 0.0496 | 0.0462 | −1.42 |
| H4 p=.01 | 0.0448 | 0.0465 | +0.72 | 0.0598 | 0.0578 | −0.74 |
| H4 p=.03 | 0.1283 | 0.1274 | −0.25 | 0.1521 | 0.1541 | +0.49 |
| H5 ε=.02 | 0.0050 | 0.0049 | −0.16 | 0.0089 | 0.0084 | −0.49 |
| H5 ε=.05 | 0.0153 | 0.0170 | +1.22 | 0.0345 | 0.0350 | +0.22 |

31/32 comparisons within 2σ; the single exceedance (H1 σ=.20 E8, z = −2.12, with Z8 at −1.92 in the same cell) is marginal among 32 tests and not systematic. Ratios (integer): producer 1.77/1.31/1.13 (H1), common-mode 1.25/0.92/0.62, ρ-sweep 1.29/0.95/0.29 — verifier 2.27/1.33/1.10, 1.43/0.86/0.61, 1.35/0.90/0.28.

Run A (prereg-literal uniform over points, 85.7 % integer coset): integer E8 SERs are **significantly lower** than producer's in 9 cells (e.g. σ=.20: 0.0608 vs 0.0769, z=−5.9; ρ=.9: 0.1434 vs 0.1721, z=−7.2) — see D1. Full tables: `ext_noise_compare_uniform.md`, `ext_noise_compare_coset50.md`.

Int-vs-float on identical quantised input: 0 strictly-suboptimal decodes in all cells (producer's claim of 0 mismatches reproduced); differing decoded points occur only at exactly equal distance (grid ties; 23 234 in Run A, tie-break differences only).

## 4. Discrepancies and findings (to be logged in LL.md by T0/human — verifier does not edit it)

- **D1 — transmitted-point distribution.** Prereg: "uniform over lattice points with every coordinate in [-2,2]". Producer samples the D8 and D8+½ cosets 50/50 (`sample_e8_point`) and, within a coset, picks the last coordinate conditionally on parity (not exactly uniform within the coset). Uniform over points would be 85.7 %/14.3 %. This **matters for the integer decoder** because its SER is coset-dependent (σ=.20, 40 000 trials each, `ext_noise_coset_diag.py`): integer coset 0.0564, half-integer coset 0.0849 (full-precision float: 0.0284 / 0.0307, no asymmetry). Producer's integer numbers reproduce only under the 50/50 mix. Likely cause (not isolated): the `d0 <= d1` tie-break favours the integer coset on the 1/4 grid; `ext_noise_halfup_test.py` shows the asymmetry is not due to half-up vs half-even rounding. Recommendation: state the 50/50 mixture in the prereg/receipt, or re-run with uniform-over-points; report per-coset SER.
- **D2 — headline inversions are decoder-implementation effects.** In full precision, common-mode drift does **not** invert at δ ≤ 0.15 (ratio 1.82/1.88 vs producer's integer 0.62), and AR(1) ρ=0.5 does not invert (float 1.47–1.49 vs integer 0.90–0.95). Only AR(1) ρ=0.9 inversion (0.30) is lattice-intrinsic. H-1 at σ=.15 (Wilson overlap in the producer's 10 000-trial integer run: E8 upper 0.00486 vs Z8 lower 0.00484) is a power issue: at 40 000 trials intervals are disjoint (E8 int 0.0028–0.0039 vs Z8 0.0067–0.0084). The producer's receipt reports `H-1 supported: false` and `H-6 supported: false` honestly; but external wording must not attribute drift-inversion to E8 geometry alone — it is E8 geometry **plus** the S=4 quantisation/tie rule. This affects H-2's stated rationale ("E8 margin 0.25 per coordinate along all-ones") — the verifier's float runs show margin-based inversion would need δ > 0.15.
- **D3 — H-6 fails at the prereg threshold** in both paths: float 0.029 vs integer 0.071 at σ=.20 → gap ≈ 4.1 pp (Run B) / 3.2 pp (Run A) vs producer 4.86 pp; prereg threshold ≤ 0.5 pp. Confirmed (H-6 not supported). S=4 costs ~2.4× SER at σ=.20.

## 5. Hypothesis verdicts (verifier, float reference unless noted)

| H | verifier result | agrees with producer? |
|---|---|---|
| H-1 | float: E8 < Z8, non-overlapping at all σ (also int @ 40 000 trials). Producer integer @ 10 000: overlap at σ=.15 | yes (producer reported "not supported" because of that overlap) |
| H-2 | ratio decreases monotonically with δ (yes); inversion at δ ≥ 0.10: **integer yes (0.86, 0.61), float no (5.1, 1.9)**; random-direction milder: yes | partly (D2) |
| H-3 | ratio decreases with ρ: yes; inverts at ρ=.9: yes (0.30); inverts at ρ=.5: integer yes (0.90), float no (1.47) | yes / D2 |
| H-4 | E8 ≤ Z8 at both p (float and int) | yes |
| H-5 | E8 ≤ Z8 at both ε (non-periodic and periodic boundary) | yes |
| H-6 | fails (gap 3–4 pp > 0.5 pp) | yes |

## 6. Negative controls (all runs)

| NC | Run A | Run B | criterion |
|---|---|---|---|
| NC-1 σ=0 | 0 / 0 errors (E8 float, Z8, E8 int 0) | 0 / 0 (int 0) | 0 errors — PASS |
| NC-2 σ=.60 | E8 0.9823, Z8 0.9853, ratio 1.003 (int 0.9805) | 0.9827, 0.9844 (int 0.9840) | both > 0.9, ratio ∈ [0.9, 1.1] — PASS |
| NC-3 Z⁸ points via E8 decoder, σ=.15 | 0.5031 | 0.4968 | ≥ 0.45 (amended a1) — PASS |

## 7. Tier statement

All numerical claims remain Tier N (emulation only, in-silico). Verifier **proposes** tier N for the study — awaiting H-TIER; no promotion performed. No existing file edited; nothing committed or pushed. Verifier files are untracked in `verification/`.
