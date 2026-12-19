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
