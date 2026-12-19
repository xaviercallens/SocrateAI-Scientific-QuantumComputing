# Alice & Bob + Kaggle `< 60 s` End-to-End Surgical Demonstrator (`QC-W13`)

Pragmatic single-command CPU showcase executing three concrete, falsifiable hardware/compiler/tomography demonstrations aligned with Alice & Bob's December 2026 cat-qubit stack and Google Quantum AI's live Kaggle `kickmix` challenge (`arXiv:2610.23832`):

1. **Card A — Real-Time `< 1 µs` `0-DSP` FPGA + `OPX1000 / NVQLink` Sliding-Window Cliff Breaker**
   - Cycle-exact 2-stage `astrolabe_e8_decoder.v` simulation (`20.0 ns` @ `100 MHz`, `0` DSP48 blocks, `0` mismatches vs Lean 4 `AstrolabeFpgaPipelineEquiv.lean`).
   - Continuous `1,008`-round `d/2`-lookahead sliding-window decoding on `code3 [78, 26, 12]` (`arXiv:2401.09541` Table II / O. Ferraz Dec 12, 2026 `NVQLink` stream benchmark) at `p = 1.5e-3`: reduces amortized decode time from `> 1.0 µs/round` (single-tier cliff accumulating Terhal backlog) to `~0.20 µs/round` (FPGA fast-path hit rate `>= 85%` as asserted by the script; the measured value is in the receipt, `0.0 µs` final backlog), paired with boundary-folding negative control `NC-W13-02b`.
2. **Card B — Verifiable `kickmix` / `schar-code` `delayed_mbu` Compilation & `53q` 2D *Unfolded Distillation***
   - Bit-packed 64-lane SIMD `kickmix` compiler + salted `SHA-256` Fiat–Shamir verification across Fusion Coulomb `1/sqrt(x)` (`50.0%` Toffoli reduction), DQI `[15, 11, 3]` reversible syndrome error-uncompute (`74.44%` reduction), and FeMoco `64x6` `SelectSwap` QROM + `delayed_mbu` merged `Phaseup` (`73.81%` reduction) co-designed with Alice & Bob `53q` 2D *Unfolded Distillation* (`arXiv:2507.12511`, `873.06x` spacetime reduction vs `15-to-1` Surface Code), paired with `NC-W13-01a` (missing `CZ` phase corruption) and `NC-W13-01b` (128-shot randomized fuzzing missing a `2^-12` carry defect on `> 90%` of salts, motivating universal Lean 4 equivalence in `KickmixAndUnfoldedDistillation.lean`).
3. **Card C — `Beryllium` Full-Wafer Dead-Qubit Super-Stabilizer Detours & `ETH25` Bosonic Wigner Tomography**
   - Exact GF(2) construction of pointed weight-4 cellular-automaton LDPC-cat codes `[20, 10, 5]`, `[55, 22, 9]`, `[78, 26, 12]` + `Beryllium` `2`-dead-qubit super-stabilizer XOR merger (`0` undetected weight-1/2 faults vs naive check-drop `NC-W13-02a`, certified constructively in `CellularAutomatonWaferAndSlidingWindow.lean`).
   - `ETH25` `80D` (`N_a = 16, N_b = 5`) two-photon dissipative cat `Dynamiqs 0.3.7` vs `QuTiP 5.3.1` cross-check (`< 1e-9` trace distance) + `50%`-missing-pixel noisy Wigner reconstruction using extended-Fock (`N_ext = 64 -> 16`) displaced-parity POVMs, 8-point IQ ring affine calibration, and Kaggle 5-fold Out-of-Fold (`OOF`) FISTA spectraplex projection (`>= 0.94` Uhlmann fidelity vs `NC-W13-03a/b`).

## Quick Run (`< 60 s` on CPU)

```bash
python3 examples/alice_bob_60s_demo/run_alice_bob_60s_demo.py
```

Writes sealed receipt `examples/alice_bob_60s_demo/out_alice_bob_60s_demo_receipt.json` (`proposed tier B / N [Tier X] — awaiting H-TIER`).

## Étiquettes de palier par carte (audit QC-W20/W21 — proposition, en attente de H-TIER)

Le reçu porte un palier global (« proposed tier B / N ») ; ce tableau détaille ce que chaque carte établit réellement. Le reçu et le script n'ont pas été modifiés (reçu scellé par SHA-256).

| Carte | Contenu | Palier proposé |
|---|---|---|
| A — flux temps réel FPGA / NVQLink | débit par tour et taux de chemin rapide issus de simulations ; RTL simulé sous iverilog, synthèse Yosys (0 DSP) | **N** (simulation et synthèse ; aucune latence sur matériel réel) |
| B — réductions de ressources | valeurs publiées ou issues de scripts exacts ; source à citer carte par carte | **L / B** selon la source (à expliciter) |
| C — tomographie de Wigner ETH25 | fidélités mesurées contre une vérité synthétique produite par le script | **N** (émulation ; aucune donnée cachée) |

Le seuil du taux de chemin rapide assertionné dans le script est de 85 % (la mention « > 90 % » de la description a été alignée sur ce seuil). La contrainte « moins de 60 s » est mesurée en temps réel : elle dépend de la machine.
