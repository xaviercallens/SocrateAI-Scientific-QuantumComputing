# Technical Q&A — the two questions we expect first

Everything below is backed by a script or an archived receipt in this repository.
All error-rate figures are **in-silico (emulation) results**; none of them is a hardware measurement.

---

## Q1. "Are your numbers realistic with respect to the noise of a real readout chain?"

**Short answer.** Not yet established — and this is precisely what we would like to test together.
Our published figures come from emulations (the `EMU:40Q:PHYSICAL_CATS` noise models, synthetic biased Pauli noise,
synthetic readout-glitch models). They are fully reproducible in silico. They have **not** been confronted with
measured drift, leakage-state I/Q clouds or temporal correlations from a real device.

**What we did to anticipate the question.** We ran a pre-registered stress test
([`prereg/EXT-NOISE-ROBUSTNESS-01.json`](../prereg/EXT-NOISE-ROBUSTNESS-01.json), written and tagged before the code)
comparing the integer $E_8$ decoder against a $\mathbb{Z}^8$ per-coordinate rounding baseline of **identical point density**,
under channels that go beyond i.i.d. Gaussian noise.

Reproduce (about 15 s, Python 3 standard library only, deterministic seed):

```bash
python3 external_brief/noise_robustness_study.py
sha256sum -c external_brief/noise_robustness_receipt.sha256
```

Results (10,000 trials per cell; $\mathrm{SER}$ = lattice-point error rate; ratio = baseline / ours, so values below 1 mean **we are worse**):

| Channel (8 consecutive slices) | $E_8$ int. SER | $\mathbb{Z}^8$ SER | Ratio | Reading |
|---|---|---|---|---|
| i.i.d. Gaussian, σ = 0.15 / 0.20 / 0.25 | 0.35% / 7.69% / 27.51% | 0.62% / 10.06% / 31.03% | 1.77 / 1.31 / 1.13 | Better, but the σ = 0.15 intervals overlap (the pre-registered "separated intervals" test is **not** met there) |
| Common-mode drift δ = 0.05 / 0.10 / 0.15 (same offset on all slices) | 0.93% / 3.45% / 12.67% | 1.16% / 3.16% / 7.89% | 1.25 / **0.92** / **0.62** | **Advantage lost, then inverted** for the $S=4$ integer core (not inverted in full precision, see correction below) |
| Same-norm offset in a random direction | 0.69% / 2.49% / 9.59% | 1.19% / 4.04% / 13.25% | 1.72 / 1.62 / 1.38 | Advantage kept |
| Correlated noise (AR(1) over slices), ρ = 0 / 0.5 / 0.9 | 7.34% / 9.47% / 17.21% | 9.49% / 8.96% / 4.96% | 1.29 / 0.95 / **0.29** | **Strongly correlated noise is much worse for $E_8$** |
| Leakage-like outliers, p = 0.01 / 0.03 per slice | 4.48% / 12.83% | 5.98% / 15.21% | 1.33 / 1.19 | Advantage kept |
| Neighbour crosstalk, ε = 0.02 / 0.05 | 0.50% / 1.53% | 0.89% / 3.45% | 1.78 / 2.25 | Advantage kept (signal-dependent; see receipt) |

Negative controls all passed (σ = 0 gives 0 errors; σ = 0.60 gives ratio 1.00; $\mathbb{Z}^8$ points fed to the $E_8$ decoder give about 50% errors).

**Note on the two $\mathbb{Z}^8$ comparators.** The **2.45×** figure quoted in the 1-page summaries and slides compares $E_8$ decoding on 240-root bosonic constellations against *coordinatewise hard slicing* of $\mathbb{Z}^8$ at high noise. The equal-density $\mathbb{Z}^8$ rounding baseline in the table above is a different, stricter comparator and yields **1.77 / 1.31 / 1.13** with the $S=4$ integer core (and about **3.1–3.2×** at σ = 0.20 in full precision).

**What this tells an engineer**

1. The gain is **regime dependent**. It survives leakage-like outliers, crosstalk and random-direction offsets.
2. A slowly varying **common-mode offset** or strongly **temporally correlated noise** *removes or reverses* the advantage of the
   **$S=4$ integer core** (the $E_8$ lattice has a smaller margin than $\mathbb{Z}^8$ along the all-ones direction: 0.25 vs 0.5 per slice).
   **Correction after second-path replay (see below):** with full-precision input, common-mode drift up to δ = 0.15 does *not* invert the
   advantage (ratio about 1.8); only strongly correlated noise (ρ = 0.9, ratio about 0.30) is intrinsic to the $E_8$ geometry. The drift inversion
   above comes from the $S=4$ grid / decoder implementation, not from the lattice alone.
   On a real device this must be handled by calibration / offset tracking before the decoder, or by choosing the slice grouping so that
   slow drift is not aligned across the 8 slices. Whether this is a real issue depends on measured drift spectra — a pilot item.
3. **Front-end quantisation matters — and creates an explicit RTL gap ($S=4$ built vs. $S=8/S=16$ software gain).** The verified decoder RTL core works on a fixed grid of 1/4 lattice unit ($S=4$).
   We ran a pre-registered input-scale study ([`prereg/EXT-QUANT-SCALE-01.json`](../prereg/EXT-QUANT-SCALE-01.json),
   [`quant_scale_study.py`](quant_scale_study.py), 20,000 paired trials/cell, SHA-256 in [`quant_scale_receipt.sha256`](quant_scale_receipt.sha256))
   under **both** sampling conventions (50/50 coset mix and exact uniform over all 228,081 $E_8$ points in $[-2, 2]^8$):
   - **50/50 coset mix (σ = 0.20):** $\mathbb{Z}^8$ 9.43%, $S=4$ 7.24% (1.30×), $S=8$ 4.02% (2.35×), $S=16$ 3.10% (3.04×), float 2.92% (3.24×). At σ = 0.25: $S=16$ reaches 1.51× (vs. 1.54× float).
   - **Uniform over box points (σ = 0.20):** $\mathbb{Z}^8$ 9.62%, $S=4$ 6.38% (1.51×), $S=8$ 3.55% (2.71×), $S=16$ 3.06% (3.15×), float 3.06% (3.15×). At σ = 0.25: $S=16$ reaches 1.59× (vs. 1.58× float).
   - All four pre-registered hypotheses (**H-Q1** to **H-Q4**) and all three negative controls passed under **both** conventions. The verified $S=4$ integer core matches the $S=4$ quantised reference with 0 mismatches in every cell (5,000 checks/cell).
   - The coset asymmetry shrinks sharply with input resolution (at σ = 0.20, 50/50 mix: $D_8$ vs. $D_8+\tfrac{1}{2}$ gap drops from 2.46 pp at $S=4$ to 1.25 pp at $S=8$ and 0.72 pp at $S=16$).
   - **Important hardware boundary:** the ~3× equal-density gain at σ = 0.20 is a **software** result at $S=8/S=16$; **a wider-input ($S=8$ or $S=16$) RTL core has not been designed or synthesised yet**, so its FPGA LUT count and latency are unknown (no number invented here). Widening input quantisation is explicitly the **next engineering step**, conditional on pilot trials on real or partner-simulated traces confirming practical interest.

Archive: [`noise_robustness_receipt.json`](noise_robustness_receipt.json) (SHA-256 in [`noise_robustness_receipt.sha256`](noise_robustness_receipt.sha256)) and [`quant_scale_receipt.json`](quant_scale_receipt.json) (SHA-256 in [`quant_scale_receipt.sha256`](quant_scale_receipt.sha256)).
Status: **Tier N, proposed (awaiting review)**. These are per-lattice-point error rates at equal density in synthetic channels —
not logical error rates of a full cat-qubit code and not hardware measurements. No external archive has been published (offline staging only) and no tier is formally signed off.

**What we do *not* claim.** No live-QPU traces. No measured drift or leakage statistics. No $S=8/S=16$ FPGA synthesis numbers yet. No claim that the logical-error-rate gains quoted
elsewhere in this folder carry over unchanged to a real device.

---

## Q2. "Is 45.79 ns the real latency of the decoder in the loop — and does it apply to $S=8/S=16$?"

**Short answer.** No on both counts. 45.79 ns is the deterministic latency of the **$S=4$ decoder-core RTL only**.

- **What it is.** Two pipeline cycles at 43.68 MHz for the **$S=4$ input core** (post-route static timing, open-source `Yosys` + `nextpnr-ecp5`, Lattice ECP5 target, `4,775` LUT4 / `3,248` Artix-7 LUTs, `0` DSPs), i.e. 2 / 43.68 MHz = 45.79 ns.
  The cycle-exact RTL and gate-level simulations (2,247 and 747 vectors, all matching) check function of that $S=4$ core, not wall-clock time on a board.
- **Gap between current RTL ($S=4$) and the wider-input gain ($S=8/S=16$).** Recovering the ~2.35–3.15× equal-density SER gain at σ = 0.20 (see Q1 item 3) requires $S=8$ or $S=16$. **That wider-input RTL is not yet designed or synthesised**, so its LUT budget and cycle time are not yet measured (wider bit-widths and a larger squared-residual LUT will change area and timing). Widening the input core is explicitly the planned next engineering step **if** the real-trace pilot confirms practical benefit.
- **What it excludes.** ADC sampling, demodulation / integration window, I/Q-to-integer scaling, input FIFOs and clock-domain crossings,
  and the feedback path (decoded result → control pulse). On the same footing, the Rust `#![no_std]` figure (95.81 ns median, 205.05 ns p99) is a **CPU** timing of the $S=4$ core function, not a system latency.
- **Why it still matters.** With a total budget of $1\,\mu s$ the $S=4$ core uses about 4.6% of it, leaving about 954 ns for acquisition, scaling, feedback, and headroom for a wider-input core if needed.
- **Not yet measured (to be measured in a pilot, no number invented here):** end-to-end latency from the last readout sample to the feedback trigger on the target board;
  achievable clock on the target part (UltraScale+ / RFSoC) rather than ECP5; LUT/timing cost of a wider-input ($S=8/S=16$) core; resource use after integration with the real front end.

| Latency / hardware component | Status | Source |
|---|---|---|
| Decoder core ($S=4$), ECP5 post-route static timing | **45.79 ns** (2 cycles at 43.68 MHz, `0` DSP, `4,775` LUT4) | archived synthesis receipt, re-checked by `reproduce_2_results.py` |
| Decoder core ($S=4$), Rust CPU model | 95.81 ns median / 205.05 ns p99 | archived benchmark receipt |
| Wider-input decoder core ($S=8$ or $S=16$) | **not yet designed or synthesised** (LUT / ns unknown) | planned next step if pilot confirms value |
| ADC + demodulation / integration window | to be measured on the target chain | pilot |
| I/Q scaling, FIFO, clock-domain crossings | to be measured on the target chain | pilot |
| Feedback path to control pulse | to be measured on the target chain | pilot |
| Total vs. $1\,\mu s$ budget | to be measured on the target chain | pilot |

---

## Q3. "Why $E_8$ / integer BP rather than a 1-line median/clipping filter — and how was `EMU:40Q` actually used?"

**Short answers.**

1. **Single-qubit glitch stress (`652×`) vs. median/clipping filters.** The `652×` figure (`0.05%` vs. `32.60%` LER) comes from a synthetic **100 % single-slice glitch stress test** (`±8×` signal spike on 1 of 8 slices) against an **unclipped 8-slice mean** (in clean AWGN without glitches both arms give `0.0%`). A 1-line median or clipped filter would also reject isolated spikes on a single qubit; `652×` is a sanity check of the Lean-proved glitch-restoration property (`AstrolabeQEC_Temporal8_E8.lean`), **not** our main engineering pitch. The practical value for multi-qubit QEC lies in (i) the **multiplier-free integer Min-Sum BP core** (`0` multiplications, dyadic shifts, `3.69×` LER reduction vs. 1-bit hard BP) and (ii) **joint multi-mode / multi-slice soft decoding** where $E_8$ couples all 8 coordinates simultaneously (and where $S=8/S=16$ recovers ~3× at equal density in software).
2. **Exact use of `EMU:40Q:PHYSICAL_CATS` (2D LDPC-Cat `3.69×` benchmark).** `EMU:40Q:PHYSICAL_CATS` returns bitstrings, not analog I/Q traces. Our benchmark script runs `EMU:40Q:PHYSICAL_CATS` (`1,024` shots, raw mean $p_Z = 10.94\%$) **solely to calibrate the heterogeneous 40-qubit spatial $p_Z$ profile**, scales that profile into a high-stress regime (mean $p_Z = 22.85\%$), and then generates `3,000` held-out test blocks with a matched synthetic BPSK+AWGN soft-readout channel (`6-bit` quantized LLR). Replacing that synthetic soft channel with **your** Dynamiqs or measured I/Q traces is the central goal of the pilot.
3. **Heterogeneous $H_8$ (`12.11×`) and concatenated `n=234` latency (`0.171–0.201 µs`).** In the `H_8[8,4,4]` benchmark, 4 channels have $\sigma = 0.45$ and 4 have $\sigma = 0.95$; the `12.11×` gain reflects both soft amplitude information and known heterogeneous dyadic weights (confirmed by inverted-weight control collapsing to `18.91%`). In the `[[234, 26, (3,12)]]` burst study, `0.171–0.201 µs` is the **modelled mean** two-tier latency per committed round (not a routed FPGA synthesis of `n=234`), while the tail reaches **`p99 = 1.54 µs`** (`max_terhal_backlog = 3.77 µs` at $p_Z = 10^{-3}$).
4. **Open-source anchors & MPFR balls.** In the open-system solver (`solvers/dislou_schur/`), the hybrid ordered-Schur propagator ($G = U^\dagger U = I$) and its 15 outward-rounded **256-bit MPFR ball** (`BigFloat`) first-passage enclosures target `Alice-Bob-SW/DiSLOUTrajectories.jl` (commit `01860e59`). The deferred-measurement Lean proof (`DelayedMBU.lean`) and DAG audit (`solvers/schar_audit/`) target `Alice-Bob-SW/schar-code` (commit `a1098359`).

---

## Proposed bounded pilot (4–6 weeks)

**Request.** Evaluate our 0-DSP soft decoder (the integer $E_8$ decoder and/or the integer Min-Sum belief-propagation decoder)
on **your** I/Q traces — simulated (for example with Dynamiqs) or experimental — and measure, against your internal baseline decoder:
(i) logical error rate (including input quantisation sensitivity $S=4$ vs. $S=8/S=16$ in software), (ii) latency and LUT / DSP / BRAM use of the $S=4$ core on your FPGA target (for example Xilinx UltraScale+ or RFSoC),
(iii) sensitivity to drift, leakage and temporal correlations, using the stress test above as the starting protocol.
**Decision point / next step:** if the real-trace pilot confirms practical benefit over your baseline, designing and synthesising a wider-input ($S=8$ or $S=16$) verified RTL core is the planned follow-on engineering step.
Deliverables: a shared protocol written before the run, negative controls, raw numbers for every condition (including those where our decoder is worse), and a joint write-up.
Stop criterion agreed in advance: if the decoder does not beat the baseline on logical error rate at equal or lower latency on your traces, we stop and publish the negative result.

## Reproducible second-path checks (partial independence — not a third-party audit)

All internal replays below (Lean builds, archived SHA-256/Arb checks, noise-robustness replay, and `EXT-QUANT-SCALE-01` replay) were executed by separate implementations within the **same model family / team tooling**. Independence is therefore **partial**: do **not** read them as an external third-party audit, but as **reproducible checks that your own engineers can rerun directly** from this folder (`python3 external_brief/reproduce_2_results.py`, `noise_robustness_study.py`, `quant_scale_study.py`).

For the **noise-robustness stress test**, a second implementation written from the pre-registration alone (different RNG and seeds, 40,000 trials per cell, Conway–Sloane floating-point
$E_8$ decoder plus the $S=4$ integer decoder used as a black box) reproduces the numbers above (31 of 32 integer-decoder SER comparisons within
2σ when the transmitted points are sampled 50/50 from the two $E_8$ cosets, as in the producer study; all negative controls pass; H-6 fails in both
paths). Verdict: pass with the limits below, still **proposed / awaiting external review**.
Report: [`verification/EXT-NOISE-ROBUSTNESS-01_verifier_report.md`](../verification/EXT-NOISE-ROBUSTNESS-01_verifier_report.md).

Three findings from that replay, stated as limits:

1. **Sampling convention.** The pre-registration says "uniform over lattice points"; the study samples the two cosets 50/50 (uniform over points would be 85.7 % / 14.3 %).
   The integer decoder's error rate depends on the coset, so integer figures above hold for the 50/50 mix (for uniform-over-points the replay finds lower integer SERs, e.g. 6.1 % vs 7.7 % at σ = 0.20).
2. **Drift inversion is a property of the $S=4$ implementation**, not of the lattice alone (see correction in item 2 above).
3. **H-6 fails in both paths:** the $S=4$ input grid costs about 2.4× in SER at σ = 0.20.

For the **quantisation-scale study (`EXT-QUANT-SCALE-01`)**, a separate clean-room implementation (different seeds, 30,000 trials per cell, independent Conway–Sloane decoder and exact rejection samplers) agrees on all 30 overall cells (`max |z| = 1.86`), finds 0 mismatches on 240,000 black-box `S=4` integer-core checks, passes all controls and H-Q1 to H-Q4 under both conventions, and confirms that exact $D_8$–$(D_8+\tfrac{1}{2})$ ties broken into $D_8$ by `d0 <= d1` drive the higher $D_8+\tfrac{1}{2}$ error rate at finite $S$ (same model family → partial independence, proposed / awaiting external review).
Report: [`verification/EXT-QUANT-SCALE-01_verifier_report.md`](../verification/EXT-QUANT-SCALE-01_verifier_report.md).

