# Independent Second-Path Verification Report — `EXT-QUANT-SCALE-01`

**Verdict: `PASS (proposed tier N — awaiting H-TIER)`**

- **Role:** `T1-Verifier` (`AGENTS.md` Rule 2: producer ≠ verifier)
- **Preregistration:** [`prereg/EXT-QUANT-SCALE-01.json`](../prereg/EXT-QUANT-SCALE-01.json) (incl. amendment `a1`, tag `prereg/EXT-QUANT-SCALE-01-a1`)
- **Producer artefacts (verified after verifier execution):**
  - Script: `external_brief/quant_scale_study.py`
  - Receipt: `external_brief/quant_scale_receipt.json` (`sha256: be1b58a87ac54f4c3b8d31e916b165a37664a391fe286bbb141ba64c1af8f37d`, checksum OK)
  - Producer seeds: `20261227` (`coset_50_50`), `20261228` (`uniform_lattice_box`), `n = 20,000` trials/cell
- **Verifier artefacts (clean-room implementation, pure Python 3.12 stdlib):**
  - Script: [`verification/ext_quant_scale_verifier.py`](ext_quant_scale_verifier.py)
  - Receipt: [`verification/ext_quant_scale_verifier_receipt.json`](ext_quant_scale_verifier_receipt.json) (`sha256: 7c43033f39c4f013272ff4641fd5c4d0c46ca9ba7cb7f8c99b05654402b28cd8`, checksum OK)
  - Checksum file: [`verification/ext_quant_scale_verifier_receipt.sha256`](ext_quant_scale_verifier_receipt.sha256)
  - Verifier seeds: `88031415` (`coset_50_50`), `99031415` (`uniform_lattice_box`), `n = 30,000` trials/cell
  - Runtime: `27.98 s`

## 1. Independence Disclosure

- **Blinding:** `external_brief/quant_scale_study.py` and `external_brief/quant_scale_receipt.json` were **not read** until after `verification/ext_quant_scale_verifier.py` was written from `prereg/EXT-QUANT-SCALE-01.json`, executed, and sealed with SHA-256. (Only the AST signature/docstring of `decode_e8_multiplier_free` in `external_brief/reproduce_2_results.py` was checked to wire the black-box cross-check, plus a single 3-vector runtime probe to unpack its `(point, dist2)` return tuple.)
- **Partial independence disclosure:** The verifier was executed by the **same model family** as the producer. Code, Conway–Sloane decoder, rejection samplers, quantisers, seeds, and sample size (`30,000` vs `20,000`) are independent, but cross-model verification was not performed here.

## 2. Structural & Black-Box Sanity Checks

1. **Exact exhaustive enumeration of $E_8 \cap [-2, 2]^8$:**
   - `N_D8 = 195313` (inside $5^8 = 390625$; `85.633%`)
   - `N_D8_half = 32768` (inside $4^8 = 65536$; `14.367%`)
   - `total = 228081` — exact match to amendment `a1` and producer receipt.
2. **Independent Conway–Sloane decoder self-check:**
   - `500` random vectors in $[-3, 3]^8$: all decoded points lie in $E_8$ (`is_valid_4e8`), `0` suboptimal vs all `240` minimal vectors (roots) of $E_8$.
3. **Black-box cross-check of `external_brief/reproduce_2_results.py::decode_e8_multiplier_free` on `S = 4` quantised inputs** (ALL `30,000` trials × `8` cells = **`240,000` vectors**, vs producer's `5,000`/cell):

| Convention | $\sigma$ | Trials | Invalid $4E_8$ | `dist2` mismatch | Exact-point mismatches | Strict-distance mismatches | Tie mismatches |
|---|---:|---:|---:|---:|---:|---:|---:|
| `coset_50_50` | 0.00 | 30,000 | 0 | 0 | 0 | 0 | 0 |
| `coset_50_50` | 0.20 | 30,000 | 0 | 0 | 0 | 0 | 0 |
| `coset_50_50` | 0.25 | 30,000 | 0 | 0 | 0 | 0 | 0 |
| `coset_50_50` | 0.60 | 30,000 | 0 | 0 | 0 | 0 | 0 |
| `uniform_lattice_box` | 0.00 | 30,000 | 0 | 0 | 0 | 0 | 0 |
| `uniform_lattice_box` | 0.20 | 30,000 | 0 | 0 | 0 | 0 | 0 |
| `uniform_lattice_box` | 0.25 | 30,000 | 0 | 0 | 0 | 0 | 0 |
| `uniform_lattice_box` | 0.60 | 30,000 | 0 | 0 | 0 | 0 | 0 |
| **Total** | — | **240,000** | **0** | **0** | **0** | **0** | **0** |

4. **Analytical $\mathbb{Z}^8$ baseline cross-check** (`1 - erf(0.5 / (sigma * sqrt(2)))^8`):
   - $\sigma = 0.20$: exact `0.09514` vs verifier `0.09457` / `0.09437` (producer `0.09430` / `0.09615`).
   - $\sigma = 0.25$: exact `0.31102` vs verifier `0.31040` / `0.31090` (producer `0.31075` / `0.31460`).
   - $\sigma = 0.60$: exact `0.98422` vs verifier `0.98473` / `0.98320` (producer `0.98545` / `0.98395`).

## 3. Overall Cell-by-Cell Comparison (`V`: `n = 30,000` vs `P`: `n = 20,000`)

`z` is the pooled two-proportion z-score `(SER_V - SER_P) / SE_pooled`. Across all **30** cells with $\sigma > 0$, **0** exceed `|z| >= 2.0` (`max |z| = 1.856`, `uniform_lattice_box`, $\sigma = 0.60$, `e8_S8`).

### 3.1 Convention (i): `coset_50_50`

Coset counts (`D8` / `D8_half`) — Producer (`20k`): `10013/9987` (0.00), `10026/9974` (0.20), `10146/9854` (0.25), `9928/10072` (0.60). Verifier (`30k`): `15114/14886` (0.00), `14895/15105` (0.20), `14919/15081` (0.25), `14984/15016` (0.60).

| $\sigma$ | Decoder | Producer SER (err) [Wilson 95%] | `R_P` | Verifier SER (err) [Wilson 95%] | `R_V` | `z` (V−P) | `D8`/`D8h` ties (V) |
|---:|---|---|---:|---|---:|---:|---:|
| 0.00 | `z8` | 0.00000 (0) [0.00000, 0.00019] | — | 0.00000 (0) [0.00000, 0.00013] | — | 0.000 | — |
| 0.00 | `e8_float` | 0.00000 (0) [0.00000, 0.00019] | — | 0.00000 (0) [0.00000, 0.00013] | — | 0.000 | 0 |
| 0.00 | `e8_S4` | 0.00000 (0) [0.00000, 0.00019] | — | 0.00000 (0) [0.00000, 0.00013] | — | 0.000 | 0 |
| 0.00 | `e8_S8` | 0.00000 (0) [0.00000, 0.00019] | — | 0.00000 (0) [0.00000, 0.00013] | — | 0.000 | 0 |
| 0.00 | `e8_S16` | 0.00000 (0) [0.00000, 0.00019] | — | 0.00000 (0) [0.00000, 0.00013] | — | 0.000 | 0 |
| 0.20 | `z8` | 0.09430 (1886) [0.09033, 0.09843] | — | 0.09457 (2837) [0.09131, 0.09793] | — | +0.100 | — |
| 0.20 | `e8_float` | 0.02915 (583) [0.02691, 0.03157] | 3.2350 | 0.02967 (890) [0.02781, 0.03165] | 3.1876 | +0.335 | 0 |
| 0.20 | `e8_S4` | 0.07240 (1448) [0.06889, 0.07607] | 1.3025 | 0.07413 (2224) [0.07122, 0.07715] | 1.2756 | +0.728 | 1,192 |
| 0.20 | `e8_S8` | 0.04015 (803) [0.03752, 0.04296] | 2.3487 | 0.04090 (1227) [0.03872, 0.04320] | 2.3121 | +0.416 | 500 |
| 0.20 | `e8_S16` | 0.03100 (620) [0.02869, 0.03349] | 3.0419 | 0.03247 (974) [0.03052, 0.03453] | 2.9127 | +0.915 | 233 |
| 0.25 | `z8` | 0.31075 (6215) [0.30437, 0.31720] | — | 0.31040 (9312) [0.30519, 0.31566] | — | −0.083 | — |
| 0.25 | `e8_float` | 0.20155 (4031) [0.19605, 0.20717] | 1.5418 | 0.20150 (6045) [0.19700, 0.20608] | 1.5404 | −0.014 | 0 |
| 0.25 | `e8_S4` | 0.27700 (5540) [0.27084, 0.28324] | 1.1218 | 0.28003 (8401) [0.27498, 0.28514] | 1.1084 | +0.741 | 3,647 |
| 0.25 | `e8_S8` | 0.22030 (4406) [0.21461, 0.22610] | 1.4106 | 0.22013 (6604) [0.21548, 0.22486] | 1.4101 | −0.044 | 1,854 |
| 0.25 | `e8_S16` | 0.20635 (4127) [0.20080, 0.21201] | 1.5059 | 0.20553 (6166) [0.20100, 0.21014] | 1.5102 | −0.221 | 894 |
| 0.60 | `z8` | 0.98545 (19709) [0.98369, 0.98702] | — | 0.98473 (29542) [0.98328, 0.98606] | — | −0.646 | — |
| 0.60 | `e8_float` | 0.98280 (19656) [0.98090, 0.98451] | 1.0027 | 0.98313 (29494) [0.98161, 0.98453] | 1.0016 | +0.282 | 0 |
| 0.60 | `e8_S4` | 0.98470 (19694) [0.98290, 0.98631] | 1.0008 | 0.98433 (29530) [0.98286, 0.98568] | 1.0004 | −0.325 | 6,690 |
| 0.60 | `e8_S8` | 0.98365 (19673) [0.98180, 0.98532] | 1.0018 | 0.98347 (29504) [0.98196, 0.98485] | 1.0013 | −0.158 | 3,846 |
| 0.60 | `e8_S16` | 0.98295 (19659) [0.98106, 0.98465] | 1.0025 | 0.98317 (29495) [0.98165, 0.98456] | 1.0016 | +0.184 | 1,981 |

### 3.2 Convention (ii): `uniform_lattice_box`

Coset counts (`D8` / `D8_half`) — Producer (`20k`): `17136/2864` (0.00), `17129/2871` (0.20), `17103/2897` (0.25), `17024/2976` (0.60). Verifier (`30k`): `25694/4306` (0.00, `D8` 85.65%), `25629/4371` (0.20, 85.43%), `25777/4223` (0.25, 85.92%), `25746/4254` (0.60, 85.82%). Theoretical fraction: `195313 / 228081 = 85.633%`.

| $\sigma$ | Decoder | Producer SER (err) [Wilson 95%] | `R_P` | Verifier SER (err) [Wilson 95%] | `R_V` | `z` (V−P) | `D8`/`D8h` ties (V) |
|---:|---|---|---:|---|---:|---:|---:|
| 0.00 | `z8` | 0.00000 (0) [0.00000, 0.00019] | — | 0.00000 (0) [0.00000, 0.00013] | — | 0.000 | — |
| 0.00 | `e8_float` | 0.00000 (0) [0.00000, 0.00019] | — | 0.00000 (0) [0.00000, 0.00013] | — | 0.000 | 0 |
| 0.00 | `e8_S4` | 0.00000 (0) [0.00000, 0.00019] | — | 0.00000 (0) [0.00000, 0.00013] | — | 0.000 | 0 |
| 0.00 | `e8_S8` | 0.00000 (0) [0.00000, 0.00019] | — | 0.00000 (0) [0.00000, 0.00013] | — | 0.000 | 0 |
| 0.00 | `e8_S16` | 0.00000 (0) [0.00000, 0.00019] | — | 0.00000 (0) [0.00000, 0.00013] | — | 0.000 | 0 |
| 0.20 | `z8` | 0.09615 (1923) [0.09214, 0.10031] | — | 0.09437 (2831) [0.09111, 0.09773] | — | −0.666 | — |
| 0.20 | `e8_float` | 0.03055 (611) [0.02825, 0.03303] | 3.1473 | 0.02940 (882) [0.02755, 0.03137] | 3.2098 | −0.740 | 0 |
| 0.20 | `e8_S4` | 0.06375 (1275) [0.06045, 0.06722] | 1.5082 | 0.06127 (1838) [0.05861, 0.06404] | 1.5403 | −1.126 | 1,223 |
| 0.20 | `e8_S8` | 0.03545 (709) [0.03298, 0.03810] | 2.7123 | 0.03300 (990) [0.03104, 0.03508] | 2.8596 | −1.481 | 453 |
| 0.20 | `e8_S16` | 0.03055 (611) [0.02825, 0.03303] | 3.1473 | 0.02957 (887) [0.02771, 0.03154] | 3.1917 | −0.632 | 216 |
| 0.25 | `z8` | 0.31460 (6292) [0.30820, 0.32107] | — | 0.31090 (9327) [0.30569, 0.31616] | — | −0.875 | — |
| 0.25 | `e8_float` | 0.19945 (3989) [0.19397, 0.20505] | 1.5773 | 0.20110 (6033) [0.19660, 0.20567] | 1.5460 | +0.451 | 0 |
| 0.25 | `e8_S4` | 0.24980 (4996) [0.24385, 0.25585] | 1.2594 | 0.25503 (7651) [0.25013, 0.26000] | 1.2191 | +1.319 | 3,662 |
| 0.25 | `e8_S8` | 0.20480 (4096) [0.19926, 0.21045] | 1.5361 | 0.20860 (6258) [0.20404, 0.21323] | 1.4904 | +1.027 | 1,792 |
| 0.25 | `e8_S16` | 0.19725 (3945) [0.19179, 0.20282] | 1.5949 | 0.19870 (5961) [0.19422, 0.20325] | 1.5647 | +0.399 | 917 |
| 0.60 | `z8` | 0.98395 (19679) [0.98211, 0.98560] | — | 0.98320 (29496) [0.98168, 0.98459] | — | −0.645 | — |
| 0.60 | `e8_float` | 0.98250 (19650) [0.98059, 0.98423] | 1.0015 | 0.98297 (29489) [0.98144, 0.98437] | 1.0002 | +0.393 | 0 |
| 0.60 | `e8_S4` | 0.98200 (19640) [0.98006, 0.98375] | 1.0020 | 0.98240 (29472) [0.98085, 0.98383] | 1.0008 | +0.332 | 6,599 |
| 0.60 | `e8_S8` | 0.98040 (19608) [0.97838, 0.98223] | 1.0036 | 0.98267 (29480) [0.98113, 0.98408] | 1.0005 | +1.856 | 3,813 |
| 0.60 | `e8_S16` | 0.98205 (19641) [0.98012, 0.98380] | 1.0019 | 0.98290 (29487) [0.98137, 0.98431] | 1.0003 | +0.711 | 1,975 |

## 4. Per-Coset SER (`D8` vs `D8_half`)

Across all **48** per-coset verifier-vs-producer comparisons ($\sigma > 0$), **1** reaches `|z| >= 2.0` (`z = -2.068`, `uniform_lattice_box`, $\sigma = 0.20$, `e8_S8`, `D8_half`), consistent with expected binomial fluctuation (`48 × 0.0455 ≈ 2.2`).

| Convention | $\sigma$ | Decoder | `D8` (P / V, `z_vp`) | `D8_half` (P / V, `z_vp`) | Verifier `D8_half − D8` (`z`) |
|---|---:|---|---|---|---|
| `coset_50_50` | 0.20 | `e8_float` | 0.02962 / 0.02934 (−0.130) | 0.02867 / 0.02999 (+0.603) | +0.00065 (+0.332) |
| `coset_50_50` | 0.20 | `e8_S4` | 0.06014 / 0.06036 (+0.069) | 0.08472 / 0.08772 (+0.827) | **+0.02736 (+9.045)** |
| `coset_50_50` | 0.20 | `e8_S8` | 0.03391 / 0.03424 (+0.140) | 0.04642 / 0.04747 (+0.383) | **+0.01323 (+5.784)** |
| `coset_50_50` | 0.20 | `e8_S16` | 0.02743 / 0.02900 (+0.734) | 0.03459 / 0.03588 (+0.542) | **+0.00688 (+3.361)** |
| `coset_50_50` | 0.25 | `e8_float` | 0.19594 / 0.20263 (+1.300) | 0.20733 / 0.20038 (−1.332) | −0.00224 (−0.484) |
| `coset_50_50` | 0.25 | `e8_S4` | 0.24315 / 0.24814 (+0.900) | 0.31185 / 0.31158 (−0.045) | **+0.06344 (+12.236)** |
| `coset_50_50` | 0.25 | `e8_S8` | 0.20057 / 0.20008 (−0.095) | 0.24061 / 0.23997 (−0.116) | **+0.03989 (+8.338)** |
| `coset_50_50` | 0.25 | `e8_S16` | 0.19348 / 0.19546 (+0.389) | 0.21961 / 0.21550 (−0.768) | **+0.02005 (+4.296)** |
| `coset_50_50` | 0.60 | `e8_float` | 0.98227 / 0.98298 (+0.420) | 0.98332 / 0.98328 (−0.022) | +0.00030 (+0.204) |
| `coset_50_50` | 0.60 | `e8_S4` | 0.98227 / 0.98138 (−0.515) | 0.98709 / 0.98728 (+0.129) | **+0.00590 (+4.115)** |
| `coset_50_50` | 0.60 | `e8_S8` | 0.98137 / 0.98178 (+0.239) | 0.98590 / 0.98515 (−0.488) | +0.00337 (+2.288) |
| `coset_50_50` | 0.60 | `e8_S16` | 0.98137 / 0.98218 (+0.472) | 0.98451 / 0.98415 (−0.226) | +0.00197 (+1.326) |
| `uniform_lattice_box` | 0.20 | `e8_float` | 0.03012 / 0.02946 (−0.397) | 0.03309 / 0.02906 (−0.974) | −0.00040 (−0.146) |
| `uniform_lattice_box` | 0.20 | `e8_S4` | 0.05873 / 0.05747 (−0.545) | 0.09370 / 0.08350 (−1.501) | **+0.02603 (+6.633)** |
| `uniform_lattice_box` | 0.20 | `e8_S8` | 0.03246 / 0.03133 (−0.651) | 0.05329 / 0.04278 (−2.068) | **+0.01145 (+3.917)** |
| `uniform_lattice_box` | 0.20 | `e8_S16` | 0.02954 / 0.02872 (−0.497) | 0.03657 / 0.03455 (−0.457) | +0.00583 (+2.103) |
| `uniform_lattice_box` | 0.25 | `e8_float` | 0.19932 / 0.19952 (+0.050) | 0.20021 / 0.21075 (+1.080) | +0.01123 (+1.688) |
| `uniform_lattice_box` | 0.25 | `e8_S4` | 0.24007 / 0.24537 (+1.252) | 0.30721 / 0.31399 (+0.607) | **+0.06862 (+9.483)** |
| `uniform_lattice_box` | 0.25 | `e8_S8` | 0.19868 / 0.20154 (+0.724) | 0.24094 / 0.25172 (+1.035) | **+0.05018 (+7.440)** |
| `uniform_lattice_box` | 0.25 | `e8_S16` | 0.19254 / 0.19401 (+0.378) | 0.22506 / 0.22733 (+0.224) | **+0.03332 (+5.030)** |
| `uniform_lattice_box` | 0.60 | `e8_float` | 0.98226 / 0.98295 (+0.534) | 0.98387 / 0.98307 (−0.261) | +0.00013 (+0.059) |
| `uniform_lattice_box` | 0.60 | `e8_S4` | 0.98126 / 0.98124 (−0.016) | 0.98622 / 0.98942 (+1.235) | **+0.00818 (+3.760)** |
| `uniform_lattice_box` | 0.60 | `e8_S8` | 0.97991 / 0.98221 (+1.719) | 0.98320 / 0.98543 (+0.754) | +0.00321 (+1.488) |
| `uniform_lattice_box` | 0.60 | `e8_S16` | 0.98161 / 0.98291 (+0.997) | 0.98454 / 0.98284 (−0.560) | −0.00007 (−0.033) |

**Mechanism note (confirmed by verifier tie counter):** `e8_float` has `0` equidistant ties between `D8` and `D8 + 1/2`, and statistically equal SER on both cosets. On the finite grid `1/S`, exact `D8`–`D8_half` ties occur frequently (e.g. `1,192 / 30,000` at `S=4`, `sigma=0.20`; `3,647 / 30,000` at `S=4`, `sigma=0.25`). Both the independent Conway–Sloane decoder and `decode_e8_multiplier_free` break exact ties in favour of `D8` (`d0 <= d1`). Consequently:
- `D8_half` suffers systematically higher SER than `D8` at every finite `S`.
- `uniform_lattice_box` (`85.63%` `D8`) shows lower overall SER at finite `S` than `coset_50_50` (`50%` `D8`).
- At `sigma = 0.25` under `uniform_lattice_box`, `e8_S16` even has a slightly lower point estimate than `e8_float` (`P: -0.00220`, `V: -0.00240`) because `D8` wins every tie (`e8_S16` `D8` = `0.19401` vs `e8_float` `D8` = `0.19952`, while `D8_half` = `0.22733` vs `0.21075`). This gap is explicitly unpowered in the prereg and reported descriptively only.

## 5. Negative Controls & Hypotheses

| Check | Criterion (`prereg/EXT-QUANT-SCALE-01.json` + `a1`) | `coset_50_50` (P / V) | `uniform_lattice_box` (P / V) | Overall |
|---|---|---|---|---|
| **NC-1** | `sigma = 0.0`: `0` errors for all decoders | PASS / PASS (0) | PASS / PASS (0) | **PASS** |
| **NC-2** | `sigma = 0.60`: `SER > 0.9` and `Z8/E8 ∈ [0.9, 1.1]` for all `S` | PASS / PASS (`R ∈ [1.0004, 1.0025]`) | PASS / PASS (`R ∈ [1.0003, 1.0036]`) | **PASS** |
| **NC-3** | `sigma = 0.20`: `e8_float SER ∈ [0.0233, 0.0333]` | PASS (`0.02915`) / PASS (`0.02967`) | PASS (`0.03055`) / PASS (`0.02940`) | **PASS** |
| **H-Q1** | `sigma = 0.20`: `SER(S=4) − SER(S=16) ≥ 0.02` & disjoint Wilson 95% CIs | **PASS**: `0.04140` / `0.04167` (disjoint) | **PASS**: `0.03320` / `0.03170` (disjoint) | **PASS** |
| **H-Q2** | `sigma = 0.20`: `Z8/E8` at `S=16` `≥ 2.5` | **PASS**: `3.0419` / `2.9127` | **PASS**: `3.1473` / `3.1917` | **PASS** |
| **H-Q3** | `sigma = 0.20`: `S4 ≥ S8 ≥ S16` and `S4 − S8 > 0.01` | **PASS**: `S4−S8 = 0.03225` / `0.03323` | **PASS**: `S4−S8 = 0.02830` / `0.02827` | **PASS** |
| **H-Q4** | `sigma = 0.25`: `Z8/E8` at `S=16` `≥ 1.3` | **PASS**: `1.5059` / `1.5102` | **PASS**: `1.5949` / `1.5647` | **PASS** |

Descriptive (unpowered, not hypotheses):
- `SER(S=16) − SER(float)` at `sigma = 0.20`: `coset_50_50` `P = +0.00185`, `V = +0.00280`; `uniform_lattice_box` `P = 0.00000`, `V = +0.00017`.
- `SER(S=16) − SER(float)` at `sigma = 0.25`: `coset_50_50` `P = +0.00480`, `V = +0.00403`; `uniform_lattice_box` `P = -0.00220`, `V = -0.00240`.
- `SER(S=8) − SER(S=16)` at `sigma = 0.20`: `coset_50_50` `P = +0.00915`, `V = +0.00843`; `uniform_lattice_box` `P = +0.00490`, `V = +0.00343`.

## 6. Minor Non-Material Audit Notes on Producer Script

1. **`_even_sum_ints(-2, 2)` in `external_brief/quant_scale_study.py` (lines 70–76):** for `D8` in `coset_50_50`, the last coordinate is drawn uniformly from 3 even choices (`{-2, 0, 2}`) vs 2 odd choices (`{-1, 1}`), giving a 3:2 prefix-parity weighting rather than strict uniformity within `D8 ∩ [-2, 2]^8`. (For `D8_half`, `[-2, 1]` has 2 even and 2 odd choices, so it is exact uniform.) Because `D8` is a lattice and all noise/quantisation offsets are translation-invariant modulo `D8`, this has zero effect on SER, confirmed empirically by exact agreement with the verifier's exact rejection sampler (`max |z| = 1.30` across all `D8` comparisons in `coset_50_50`).
2. **Rounding/CI conventions:** producer uses `z = 1.96` in `wilson()` (verifier uses `1.959963984540054`, `< 2e-5` relative diff) and `round_half_up` for quantisation (verifier uses Python `round`, half-to-even; a.s. identical on continuous Gaussian noise).
3. **Diagnostic warning on quantising the $\mathbb{Z}^8$ baseline:** both producer and verifier rightly use the unquantised continuous $\mathbb{Z}^8$ baseline (`z8_float`). As a diagnostic check, applying Python half-to-even `round()` to `S`-quantised $\mathbb{Z}^8$ noise artificially collapses `0.5 → 0` and severely understates $\mathbb{Z}^8$ SER (`0.01453` at `S=4`, `sigma=0.20`).
4. **Integer-core verification coverage:** producer checked `decode_e8_multiplier_free` on `5,000` trials/cell (`0` mismatches); verifier expanded this to all `30,000` trials/cell (`240,000` total vectors, `0` mismatches of any kind).
5. **Scope limit (preserved from prereg):** software emulation of an iid Gaussian channel only; no RTL area/latency measurement, no real I/Q traces, drift, leakage, or correlated noise, and no logical error rate claim.

## 7. Final Verdict

**`PASS (proposed tier N — awaiting H-TIER)`**

Every negative control (`NC-1`, `NC-2`, `NC-3`), every pre-registered hypothesis (`H-Q1`..`H-Q4`) under both amendment `a1` conventions, the exact box counts (`195313`, `32768`, `228081`), and the `240,000`-vector black-box cross-check of `decode_e8_multiplier_free` reproduce cleanly with no statistically significant discrepancy between producer and verifier receipts.
