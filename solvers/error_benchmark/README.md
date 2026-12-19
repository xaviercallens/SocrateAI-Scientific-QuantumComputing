# QC-W23 — Benchmark de simulation d'erreurs (tier N, proposed, awaiting review)

`python3 solvers/error_benchmark/bench_error_sims.py` (stdlib, CPU, ~6 s) → `out_error_sim_bench.json` (+ `.sha256`).
Pré-enregistrement : `prereg/QC-W23-ERROR-SIM-BENCH.json` (tag local `prereg/qc-w23`).

| Test | Ce qui est vérifié | Contrôle négatif |
|---|---|---|
| H-A | MC répétition (majorité, d∈{3,5,7}) = queue binomiale exacte, \|z\|<4 sur 12 points | décodeur « premier bit » rejeté (12/12) |
| H-B | exposant (d+1)/2 du modèle cat = pente log-log exacte à petit p ; pente MC cohérente | exposant d rejeté |
| H-C | modèle de référence monotone en κ1/κ2, `None` au seuil | — |

**Limite** : canal iid « code-capacity ». Valide la mécanique des simulateurs et la structure de l'exposant, **pas** les constantes physiques (5,6e-2 ; 0,86 ; 0,013), qui restent de palier L (arXiv:2302.06639 via `codes.rs`). Les profils κ1/κ2 « UNSOURCED » ne sont qu'indicatifs.
**Suite** : modèle de bruit biaisé (px≠pz) avec décodeur de correspondance, comparaison à une trace QPU réelle (`H-GCP`/`H-EXT` requis).

## QC-W24 — Boucle d'optimisation à 5 boucles + Iter 2 (`prereg/QC-W24-BIASED-NOISE-OPT-LOOP.json`)
- `python3 solvers/error_benchmark/bench_w24_loop.py` → `out_w24_loop_report.json` (+ `.sha256`) :
  - **L1** Shor biaisé $(d_X, d_Z)$ (`η ∈ {1, 10, 100, 1000}`, `50 000` tirs) : à `η = 1000`, `(1, 9)` bat `(5, 5)` de `11,96×` ; `max|z| = 2,117 < 4` ; `NC-1` ok.
  - **L2** Dimensionnement minimax chat (`arXiv:2302.06639`, `κ₁/κ₂ ∈ [1e-5, 1e-4]`) : trajectoire `d` monotone (`9, 15, 23` pour `1e-6, 1e-9, 1e-12`) ; `NC-2` nominal échoue au coin `1e-4` ; plancher `p_X^sat = 1e-8` détecté infaisable pour `1e-12`.
  - **L3** Entrelacement anti-burst (`d = 7`, `b ∈ {2, 3, 4}`, `30 000` tirs) : pour `b = 4`, `s* = 2` (`0/10` échecs) vs `NC-3` `s = 1` (`4/4` échecs).
  - **L4** `H_8=[8,4,4]` décalages dyadiques (`0` multiplieur) : **v1** bloqué à `s = 1` pour `r = 2,0` (`0,0501` vs MAP `0,0379`) ; **Iter 2** (`bench_w24_opt_iter2.py` → `out_w24_opt_iter2.json`) atteint `s = 2` (`0,0379`, écart MAP `0,00000`, `4,67×` vs dur). À `r = 3,0` : `0,0719` (écart `0,00055`, `4,43×` vs dur) ; `NC-4` inversé `0,6136`.
  - **L5** Caspar--Klug / normes `A_2` (`T ∈ [1, 100]`) : `36` entiers admissibles, équivalence 3 voies exacte (`NC-5` ok).
- **Statut** : `proposed tier N / B (awaiting independent verifier & H-TIER)`.
