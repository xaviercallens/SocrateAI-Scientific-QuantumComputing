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

**What this tells an engineer**

1. The gain is **regime dependent**. It survives leakage-like outliers, crosstalk and random-direction offsets.
2. A slowly varying **common-mode offset** or strongly **temporally correlated noise** *removes or reverses* the advantage of the
   **$S=4$ integer core** (the $E_8$ lattice has a smaller margin than $\mathbb{Z}^8$ along the all-ones direction: 0.25 vs 0.5 per slice).
   **Correction after independent replay (see below):** with full-precision input, common-mode drift up to δ = 0.15 does *not* invert the
   advantage (ratio about 1.8); only strongly correlated noise (ρ = 0.9, ratio about 0.30) is intrinsic to the $E_8$ geometry. The drift inversion
   above comes from the $S=4$ grid / decoder implementation, not from the lattice alone.
   On a real device this must be handled by calibration / offset tracking before the decoder, or by choosing the slice grouping so that
   slow drift is not aligned across the 8 slices. Whether this is a real issue depends on measured drift spectra — a pilot item.
3. **Front-end quantisation matters.** The verified decoder core works on a fixed grid of 1/4 lattice unit ($S=4$).
   At σ = 0.20 the same lattice with infinite input resolution reaches ratio **3.04×**, the $S=4$ integer core 1.3–1.4×
   (exploratory, *not* pre-registered; sweep with a floating-point reference on quantised input: $S=8$ → 2.3×, $S=16$ → 2.8×).
   The integer core matches the floating-point reference exactly on the same quantised input (0 mismatches in 3,000 trials).
   Choosing the ADC / scaling stage in front of the core is therefore part of the design. A wider-input verified core is **not** built yet.

Archive: [`noise_robustness_receipt.json`](noise_robustness_receipt.json) (SHA-256 in [`noise_robustness_receipt.sha256`](noise_robustness_receipt.sha256)).
Status: **Tier N, proposed (awaiting independent review)**. It is a per-lattice-point error rate at equal density in a synthetic channel —
not a logical error rate of a full cat-qubit code and not a hardware measurement.

**What we do *not* claim.** No live-QPU traces. No measured drift or leakage statistics. No claim that the logical-error-rate gains quoted
elsewhere in this folder carry over unchanged to a real device.

---

## Q2. "Is 45.79 ns the real latency of the decoder in the loop?"

**Short answer.** No. 45.79 ns is the deterministic latency of the **decoder-core RTL only**.

- **What it is.** Two pipeline cycles at 43.68 MHz (post-route static timing, open-source `Yosys` + `nextpnr-ecp5`, Lattice ECP5 target), i.e. 2 / 43.68 MHz = 45.79 ns.
  The cycle-exact RTL and gate-level simulations (2,247 and 747 vectors, all matching) check function, not wall-clock time on a board.
- **What it excludes.** ADC sampling, demodulation / integration window, I/Q-to-integer scaling, input FIFOs and clock-domain crossings,
  and the feedback path (decoded result → control pulse). On the same footing, the Rust `#![no_std]` figure (95.81 ns median, 205.05 ns p99) is a **CPU** timing of the core function, not a system latency.
- **Why it still matters.** With a total budget of $1\,\mu s$ the core uses about 4.6% of it, leaving about 954 ns for acquisition, scaling and feedback.
- **Not yet measured (to be measured in a pilot, no number invented here):** end-to-end latency from the last readout sample to the feedback trigger on the target board;
  achievable clock on the target part (UltraScale+ / RFSoC) rather than ECP5; resource use after integration with the real front end.

| Latency component | Status | Source |
|---|---|---|
| Decoder core, ECP5 post-route static timing | **45.79 ns** (2 cycles at 43.68 MHz) | archived synthesis receipt, re-checked by `reproduce_2_results.py` |
| Decoder core, Rust CPU model | 95.81 ns median / 205.05 ns p99 | archived benchmark receipt |
| ADC + demodulation / integration window | to be measured on the target chain | pilot |
| I/Q scaling, FIFO, clock-domain crossings | to be measured on the target chain | pilot |
| Feedback path to control pulse | to be measured on the target chain | pilot |
| Total vs. $1\,\mu s$ budget | to be measured on the target chain | pilot |

---

## Proposed bounded pilot (4–6 weeks)

**Request.** Evaluate our 0-DSP soft decoder (the integer $E_8$ decoder and/or the integer Min-Sum belief-propagation decoder)
on **your** I/Q traces — simulated (for example with Dynamiqs) or experimental — and measure, against your internal baseline decoder:
(i) logical error rate, (ii) latency and LUT / DSP / BRAM use on your FPGA target (for example Xilinx UltraScale+ or RFSoC),
(iii) sensitivity to drift, leakage and temporal correlations, using the stress test above as the starting protocol.
Deliverables: a shared protocol written before the run, negative controls, raw numbers for every condition (including those where our decoder is worse), and a joint write-up.
Stop criterion agreed in advance: if the decoder does not beat the baseline on logical error rate at equal or lower latency on your traces, we stop and publish the negative result.

## Independent replay of the stress test (partial independence)

A second implementation written from the pre-registration alone (different RNG and seeds, 40,000 trials per cell, Conway–Sloane floating-point
$E_8$ decoder plus the $S=4$ integer decoder used as a black box) reproduces the numbers above (31 of 32 integer-decoder SER comparisons within
2σ when the transmitted points are sampled 50/50 from the two $E_8$ cosets, as in the producer study; all negative controls pass; H-6 fails in both
paths). The verifier is the same model family as the producer, so independence is **partial**; verdict: pass with the limits below, still awaiting review (nothing here is promoted to a verified result).
Report: [`verification/EXT-NOISE-ROBUSTNESS-01_verifier_report.md`](../verification/EXT-NOISE-ROBUSTNESS-01_verifier_report.md).

Three findings from that replay, stated as limits:

1. **Sampling convention.** The pre-registration says "uniform over lattice points"; the study samples the two cosets 50/50 (uniform over points would be 85.7 % / 14.3 %).
   The integer decoder's error rate depends on the coset, so integer figures above hold for the 50/50 mix (for uniform-over-points the replay finds lower integer SERs, e.g. 6.1 % vs 7.7 % at σ = 0.20).
2. **Drift inversion is a property of the $S=4$ implementation**, not of the lattice alone (see correction in item 2 above).
3. **H-6 fails in both paths:** the $S=4$ input grid costs about 2.4× in SER at σ = 0.20.

