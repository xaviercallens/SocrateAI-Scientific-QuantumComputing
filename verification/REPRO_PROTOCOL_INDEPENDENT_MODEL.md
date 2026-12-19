# Protocole de rejeu par un modèle indépendant (papiers de présentation Alice & Bob, FR/EN)

**Statut : en attente.** Le producteur de ces papiers et des correctifs (LL-39) est l'agent Gemini/Antigravity. La Règle 2 (`AGENTS.md`) exige un vérificateur *distinct* ; l'agent producteur ne peut pas lancer lui-même Claude Sonnet. Ce document permet à X. Callens de lancer le rejeu avec **Claude Sonnet** (ou tout autre modèle) sans partager le raisonnement du producteur. Aucun palier n'est promu ici.

## Consigne à donner au modèle vérificateur (copier-coller)
> Tu es `T1-Verifier` (lecture seule sauf `verification/QC_AB_PAPERS_VERIFIER_REPORT.md`). Lis `AGENTS.md`. Sans lire `LL.md` ni le raisonnement du producteur :
> 1. Pour chaque nombre de `paper/en/astrolabe_frustration_quantum_en.tex` (résumé, tableaux `tab:fpga_en`, `tab:summary_en`, sections 4 et « Update ») retrouve sa source dans un reçu JSON ou un script ; liste tout nombre sans source.
> 2. Compare la version FR (`paper/fr/…_fr.tex`) à l'EN : mêmes nombres, mêmes réserves.
> 3. Rejoue : `python3 scripts/repro_ab_claims.py` ; `cd solvers/astrolabe_qec/rust_nostd && cargo test --release` ; `python3 solvers/astrolabe_qec/rtl/parity_rust_rtl_w20.py` ; `python3 -m pytest -q paper solvers/cat_noise_models`.
> 4. Écris ta propre vérification indépendante (≥ 3 chiffres, par un chemin différent : par ex. recalcule `1000/latence`, les facteurs de réduction à partir des taux bruts, la distribution des poids de Golay).
> 5. Signale toute formulation interdite (`garant*`, `zéro axiome`, `entièrement vérifié`, `prouve l'avantage quantique`) et tout claim sans palier.
> 6. Verdict : `PASS (proposed tier X — awaiting H-TIER)` ou `FAIL`, avec preuves.

## Critères
- Un FAIL ou un écart > 5 % entre deux chemins : arrêt, entrée `LL.md`.
- La latence CPU est dépendante de la machine : le rejeu doit rester dans le même ordre de grandeur (< 1000 ns), pas identique.
