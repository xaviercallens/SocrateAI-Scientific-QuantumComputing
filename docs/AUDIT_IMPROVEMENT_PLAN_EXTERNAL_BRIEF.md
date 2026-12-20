# Plan d'amélioration issu de l'audit du dossier externe (`external_brief/`)

> Statut : **proposé** (auto-audit du producteur ; vérification indépendante non faite) — `proposed tier N (awaiting review)`.
> Sources : `LL.md` LL-41 / LL-42, PR #31, session du 2026-12-20.
> Les modifications de `AGENTS.md` ci-dessous sont des **propositions** pour `T0-Architect` / le propriétaire ; elles ne sont pas appliquées.

## 1. Problèmes constatés, cause racine, prévention

| # | Problème constaté | Cause racine | Prévention mise en place (✔) / proposée (☐) |
|---|---|---|---|
| P1 | Contrôle négatif NC-3 pré-enregistré `SER > 0,5` alors que la valeur attendue est ≈ 0,5 (pile ou face) | Seuil fixé sans calcul de l'espérance ni essai à blanc | ✔ `scripts/prereg_lint.py` (avertit sur tout seuil à `0,5`) ; ✔ skill `prereg-negative-results` (calcul d'espérance obligatoire avant tag) ; ✔ amendement tracé `-a1` avant tout code |
| P2 | H-1 « intervalles séparés » non tenue à σ = 0,15 : les deux SER sont proches de 0 | Puissance statistique non calculée (cellule trop facile pour les deux décodeurs) | ✔ skill : formule de taille d'échantillon `n ≈ 16·p̄(1−p̄)/Δ²` à écrire dans le prereg ; ✔ `scripts/power_calc.py` (n requis, ≥ 20 erreurs attendues par bras) + erreur `prereg_lint.py --strict` si une étude numérique n'a pas de justification de puissance |
| P3 | Gain annoncé sans condition de régime ; inversions sous dérive de mode commun (0,62) et bruit corrélé (0,29) | Résultats présentés avant d'être soumis aux « 2 questions des 10 premières minutes » | ✔ skill `external-brief-gate` (liste de questions hostiles + test de stress avant envoi) ; ✔ documents EN/FR/slides/Q&R corrigés |
| P4 | Coût de quantification de l'entrée `S = 4` (3,04× → 1,31×) découvert tard | Paramètre de conception (échelle d'entrée / CAN) traité comme une constante | ✔ prereg `EXT-QUANT-SCALE-01` (`-a1` : deux conventions d'échantillonnage) ; ✔ étude logicielle exécutée et scellée (`external_brief/quant_scale_study.py`, `quant_scale_receipt.sha256`, H-Q1..H-Q4 soutenues dans les deux conventions) ; ✔ rejeu indépendant partiel PASS (`verification/EXT-QUANT-SCALE-01_verifier_report.md`) ; ☐ cœur RTL à entrée plus large : porte `H-GO-3` + prereg séparé |
| P5 | Risque de fuite de périmètre (PR internes, projet crypto, reçu GPU en repli CPU, audit non finalisé) dans un document externe | Pas de garde automatique ; dépend de la vigilance | ✔ regex partagée dans `reproduce_2_results.py` + `scripts/external_scope_lint.py --also-forbid` (exclusions par destinataire) ; ✔ tests |
| P6 | Accident de quoting shell : `bash -c "… <<EOF … \`code\` … > 0,5 …"` a exécuté les backticks, **corrompu `LL.md`** et créé un fichier parasite `0,5` | Heredoc dans une chaîne entre guillemets doubles | ✔ `scripts/repo_hygiene_check.py` (fichier parasite, texte d'erreur shell dans `LL.md`) ; ✔ skill `safe-shell-and-pr-hygiene` (outil d'écriture de fichier en mode ajout, heredoc `<<'EOF'` uniquement, jamais `bash -c "…"` avec heredoc) |
| P7 | Corps de PR corrompu par des backticks dans `--body "…"` (session précédente) | Même cause que P6 | ✔ même skill : `gh pr edit --body-file - <<'EOF'` |
| P8 | Diapositives passées de 7 à 8 pages (pied de page orphelin), essais successifs à l'aveugle ; pas de `pdfinfo` sur la VM | Aucun outil de diagnostic de pagination | ✔ `scripts/pdf_page_count.py --expect N --show-text --log-overfull` ; ✔ test des pages 1/1/7 ; ✔ skill (liste de contrôle de build LaTeX) |
| P9 | PR #30 fusionnée entre deux tours sans que l'agent le sache (récidives LL-43 et PR #32) | État distant supposé au lieu de lu | ✔ `scripts/pr_state_check.py --current` (détecte toute PR `MERGED`/`CLOSED` sur la branche courante et le retard sur la base) + option `run_audit_gates.sh --check-pr` ; ✔ skill `safe-shell-and-pr-hygiene` ; ☐ règle `AGENTS.md` 13 (à valider) |
| P10 | Reçu « T4 » avec repli silencieux sur CPU (`cpu_exact_p0_fallback`, 0 MiB VRAM) | Aucun contrôle ne force la lecture du périphérique réellement utilisé | ✔ `scripts/gpu_receipt_check.py` durci (champs de plan exclus, modes dry-run/smoke et `cuda_active: false` rejetés) ; ✔ skill `gpu-receipt-validation` ; ✔ proposition rédigée : [`PROPOSAL_REQUIRE_GPU_FLAG.md`](PROPOSAL_REQUIRE_GPU_FLAG.md) ; ☐ adoption côté AgoraSwarmHermes (propriétaire, `H-EXT`) |
| P11 | 35 fichiers `prereg/*.json` sur 39 hors schéma canonique actuel, et **`QC-W24-BIASED-NOISE-OPT-LOOP.json` n'est pas du JSON valide** (`}` au lieu de `]` ligne 25) | Pas de validation de schéma à la création ; schéma ayant dérivé | ✔ `prereg_lint.py --legacy-summary` (rapport honnête : 4/39 canoniques, 33/39 couverts sous clés héritées, 1 JSON invalide) sans assouplir `--strict` ; ✔ jumeau `QC-W24-BIASED-NOISE-OPT-LOOP.corrected.json` ; ✔ `--strict` auto sur tout nouveau prereg + CI ; ☐ anciens fichiers non réécrits (règle 5) |
| P12 | Preuves Lean où `simp`/`omega` introduisent `Classical.choice` (CryptoShield, session précédente) | Tactiques automatiques non contrôlées | ✔ `scripts/lean_axioms_gate.py` (balayage statique + lecture de `#print axioms`, `--constructive`) + `statement_lock.py --check` branchés dans `run_audit_gates.sh` ; ✔ skill `lean-axiom-discipline` ; ☐ revue humaine avant `--update` sur `DelayedMBU.lean` / `GatedImageCM.lean` / `CatCircuits.lean` |
| P13 | Tout l'audit est un auto-audit du producteur (règle 2 non satisfaite) | Quota / orchestration | ✔ (partiel) rejeux par sous-agents de même famille de modèle (indépendance **partielle**) : `EXT-NOISE-ROBUSTNESS-01` (LL-44), certificats SHA/Arb/Lean (LL-46), `EXT-QUANT-SCALE-01` (LL-47) ; ☐ rejeu par un modèle distinct : à faire avant tout passage à `H-TIER` |

## 2. Propositions de règles pour `AGENTS.md` (à valider par le propriétaire)

1. **Règle 11 — Porte « envoi externe ».** Aucun document destiné à un tiers n'est proposé à relecture avant `bash scripts/run_audit_gates.sh` vert, un test de stress sur les 2 questions les plus hostiles probables, et la présence en tête de page des mentions *in silico* et *latence cœur / bout en bout*.
2. **Règle 12 — Contrôles négatifs calculés.** Chaque contrôle négatif porte son espérance calculée à la main (ou un essai à blanc) dans le prereg ; un seuil posé sur une valeur de hasard est interdit.
3. **Règle 13 — État distant lu, jamais supposé.** Avant toute action sur une PR ou push : `python3 scripts/pr_state_check.py --current` (ou `bash scripts/run_audit_gates.sh --check-pr`).
4. **Règle 14 — Reçu GPU à échec fermé.** Un reçu GPU n'est citable que s'il passe `scripts/gpu_receipt_check.py` ; un repli CPU ou mode smoke/dry-run est un échec, pas un avertissement.
5. **Règle 15 — Pas de `bash -c "…"` contenant un heredoc.** Écrire les fichiers avec l'outil d'écriture (mode ajout) ou un heredoc à délimiteur entre apostrophes.
6. **Règle 16 — Preuve exacte ou par intervalles pour le tier B.** Tout reçu étiqueté Tier B doit pointer vers du code exact ou d'arithmétique d'intervalles rejouable (`scripts/receipt_hygiene_check.py --tier-b`) ; sinon il est relu comme Tier N en attente de `H-TIER`.
7. **Règle 17 — Extinction VM cloud armée.** Tout reçu d'extinction de VM cloud doit porter `autostop_armed: true`, `start_utc`, `end_utc` et `job_exit_code` (`scripts/receipt_hygiene_check.py --autostop`).

## 3. Indicateurs de suivi (honnêtes et mesurables)

| Indicateur | Cible | État au 2026-12-20 |
|---|---|---|
| `scripts/run_audit_gates.sh --check-pr` | 100 % vert avant chaque PR | vert le 2026-12-20 (hygiène, scope + causal, wording, PDF 1/1/7, `reproduce_2_results.py`, tests `external_brief` + `v1` 24 + `v2` 45, Lean statique + verrou, cohérence Zenodo, `pr_state_check --current`, `prereg_lint`) |
| Prereg nouveaux conformes (`--strict`, puissance + distribution) | 100 % | 1/1 (`EXT-QUANT-SCALE-01`, 0 erreur / 0 avertissement) ; `EXT-NOISE-ROBUSTNESS-01` exempté avec raison |
| Prereg hérités conformes | migration sans réécriture | **4/39** schéma canonique ; **33/39** couverts sémantiquement sous clés héritées ; **1** JSON invalide (jumeau `.corrected.json` présent) |
| Incidents de quoting shell touchant des fichiers suivis | 0 | 1 (corrigé avant commit, détectable désormais) |
| Reçus GPU cités sans `gpu_receipt_check` | 0 | 2 reçus smoke/CPU identifiés et rejetés par le gate durci, non cités |
| Étude logicielle `EXT-QUANT-SCALE-01` (P4) | exécutée + rejouée | ✔ exécutée (`quant_scale_receipt.sha256`) et rejouée (indépendance partielle, `PASS`, H-Q1..H-Q4 soutenues) |

## 4. Limites de cet audit
Auto-audit du producteur complété par des rejeux de sous-agents de **même famille de modèle** (indépendance partielle), sans modèle vérificateur distinct. Les contrôles ci-dessus sont des **détecteurs de pièges connus** (tripwires), pas des preuves de correction. `gpu_receipt_check.py` et `receipt_hygiene_check.py` sont heuristiques (recherche de champs/motifs).

## Mise en œuvre (suites du 2026-12-20, voir LL-43 / LL-44 / LL-46 / LL-47)
- **Outils & garde-fous** : `scripts/power_calc.py`, `scripts/pr_state_check.py` (`--current`), `scripts/lean_axioms_gate.py`, `scripts/prereg_lint.py` (P15 distribution d'entrée + `--legacy-summary`), `scripts/external_scope_lint.py` (`--warn-causal` / `--strict-causal`), `scripts/gpu_receipt_check.py` (durci contre plans et modes smoke), `scripts/receipt_hygiene_check.py` (`--autostop`, `--tier-b`, `--self-seal`, `--zenodo-consistency`, `--audit-repo`), verrou `statement_lock.py --check` ; CI : `.github/workflows/audit_gates.yml` (inclut `paper/**`).
- **Résultats de rejeu & corrections** :
  - **P4 (`EXT-QUANT-SCALE-01`)** : exécutée sous les deux conventions (50/50 et uniforme exacte sur 228 081 points) ; H-Q1..H-Q4 soutenues dans les deux conventions ; 0/240 000 écarts avec le cœur `S=4` ; rejeu indépendant partiel `PASS` confirmant que les égalités exactes `D8`–`D8+½` départagées par `d0 <= d1` expliquent l'asymétrie de coset à `S` fini.
  - **P14 / P15** : attribution causale corrigée (LL-44) et note de clarification des deux comparateurs `E8` vs `Z^8` (LL-45) propagée dans `external_brief/` ; lint consultatif causal (`--warn-causal`) et contrôle strict de distribution d'entrée (`prereg_lint.py --strict`).
  - **P16 / P18** : registre non réécrivant [`verification/TIER_AND_RECEIPT_AUDIT_2026-12-20.md`](../verification/TIER_AND_RECEIPT_AUDIT_2026-12-20.md) proposant la relecture en Tier N des 5 familles « B/N » sans code exact/intervalle, listant les 2 reçus smoke/CPU rejetés, les 3 reçus `autostop_armed: false`, le digest quotidien Zenodo périmé et les 2 modules Lean non verrouillés (`DelayedMBU.lean`, `GatedImageCM.lean`).
  - **P19** : `lean/README.md` corrigé (19 modules, 528 théorèmes, `scripts/lean_axioms_gate.py`).
- **Restant à faire (portes humaines / hors périmètre de cet agent)** : validation des règles `AGENTS.md` 11–17 ; adoption de `--require-gpu` dans AgoraSwarmHermes (`H-EXT`) ; porte `H-GO-3` + prereg séparé pour un cœur RTL à entrée plus large ; décisions `H-TIER` (promotions et rétrogradations B → N proposées) ; revue humaine des déclarations Lean `UNLOCKED` avant `statement_lock.py --update` ; rejeu par un modèle distinct ; régénération du reçu quotidien lors du prochain cycle `daily_roadmap_loop.sh`.

