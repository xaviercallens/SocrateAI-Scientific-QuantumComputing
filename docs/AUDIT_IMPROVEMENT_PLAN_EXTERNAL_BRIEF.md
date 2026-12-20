# Plan d'amélioration issu de l'audit du dossier externe (`external_brief/`)

> Statut : **proposé** (auto-audit du producteur ; vérification indépendante non faite) — `proposed tier N (awaiting review)`.
> Sources : `LL.md` LL-41 / LL-42, PR #31, session du 2026-12-20.
> Les modifications de `AGENTS.md` ci-dessous sont des **propositions** pour `T0-Architect` / le propriétaire ; elles ne sont pas appliquées.

## 1. Problèmes constatés, cause racine, prévention

| # | Problème constaté | Cause racine | Prévention mise en place (✔) / proposée (☐) |
|---|---|---|---|
| P1 | Contrôle négatif NC-3 pré-enregistré `SER > 0,5` alors que la valeur attendue est ≈ 0,5 (pile ou face) | Seuil fixé sans calcul de l'espérance ni essai à blanc | ✔ `scripts/prereg_lint.py` (avertit sur tout seuil à `0,5`) ; ✔ skill `prereg-negative-results` (calcul d'espérance obligatoire avant tag) ; ✔ amendement tracé `-a1` avant tout code |
| P2 | H-1 « intervalles séparés » non tenue à σ = 0,15 : les deux SER sont proches de 0 | Puissance statistique non calculée (cellule trop facile pour les deux décodeurs) | ✔ skill : formule de taille d'échantillon `n ≈ 16·p̄(1−p̄)/Δ²` à écrire dans le prereg ; ☐ choisir les cellules où le SER attendu est ≥ 2 % |
| P3 | Gain annoncé sans condition de régime ; inversions sous dérive de mode commun (0,62) et bruit corrélé (0,29) | Résultats présentés avant d'être soumis aux « 2 questions des 10 premières minutes » | ✔ skill `external-brief-gate` (liste de questions hostiles + test de stress avant envoi) ; ✔ documents EN/FR/slides/Q&R corrigés |
| P4 | Coût de quantification de l'entrée `S = 4` (3,04× → 1,31×) découvert tard | Paramètre de conception (échelle d'entrée / CAN) traité comme une constante | ☐ tout banc de décodeur doit balayer l'échelle d'entrée `S ∈ {4, 8, 16}` (exploratoire d'abord) ; ☐ nouveau prereg `EXT-QUANT-SCALE-01` avant de construire un cœur à entrée plus large (porte `H-GO-3`) |
| P5 | Risque de fuite de périmètre (PR internes, projet crypto, reçu GPU en repli CPU, audit non finalisé) dans un document externe | Pas de garde automatique ; dépend de la vigilance | ✔ regex partagée dans `reproduce_2_results.py` + `scripts/external_scope_lint.py --also-forbid` (exclusions par destinataire) ; ✔ tests |
| P6 | Accident de quoting shell : `bash -c "… <<EOF … \`code\` … > 0,5 …"` a exécuté les backticks, **corrompu `LL.md`** et créé un fichier parasite `0,5` | Heredoc dans une chaîne entre guillemets doubles | ✔ `scripts/repo_hygiene_check.py` (fichier parasite, texte d'erreur shell dans `LL.md`) ; ✔ skill `safe-shell-and-pr-hygiene` (outil d'écriture de fichier en mode ajout, heredoc `<<'EOF'` uniquement, jamais `bash -c "…"` avec heredoc) |
| P7 | Corps de PR corrompu par des backticks dans `--body "…"` (session précédente) | Même cause que P6 | ✔ même skill : `gh pr edit --body-file - <<'EOF'` |
| P8 | Diapositives passées de 7 à 8 pages (pied de page orphelin), essais successifs à l'aveugle ; pas de `pdfinfo` sur la VM | Aucun outil de diagnostic de pagination | ✔ `scripts/pdf_page_count.py --expect N --show-text --log-overfull` ; ✔ test des pages 1/1/7 ; ✔ skill (liste de contrôle de build LaTeX) |
| P9 | PR #30 fusionnée entre deux tours sans que l'agent le sache | État distant supposé au lieu de lu | ✔ skill : `gh pr view --json state,mergedAt` + `git fetch` avant toute action sur une PR ; ☐ règle `AGENTS.md` ci-dessous |
| P10 | Reçu « T4 » avec repli silencieux sur CPU (`cpu_exact_p0_fallback`, 0 MiB VRAM) | Aucun contrôle ne force la lecture du périphérique réellement utilisé | ✔ `scripts/gpu_receipt_check.py` (rejette repli et VRAM nulle) ; ✔ skill `gpu-receipt-validation` ; ☐ côté orchestrateur GPU : option `--require-gpu` qui **échoue** au lieu de se replier (dépôt AgoraSwarmHermes, à proposer au propriétaire) |
| P11 | 35 fichiers `prereg/*.json` sur 37 hors schéma actuel, et **`QC-W24-BIASED-NOISE-OPT-LOOP.json` n'est pas du JSON valide** (`}` au lieu de `]` ligne 25) | Pas de validation de schéma à la création ; schéma ayant dérivé | ✔ `prereg_lint.py` (rapport) ; ✔ fichier jumeau `QC-W24-BIASED-NOISE-OPT-LOOP.corrected.json` (original intact, règle 5) ; ☐ `--strict` obligatoire pour tout **nouveau** prereg (`scripts/run_audit_gates.sh --strict-prereg`) ; ☐ migration progressive des anciens, jamais de réécriture |
| P12 | Preuves Lean où `simp`/`omega` introduisent `Classical.choice` (CryptoShield, session précédente) | Tactiques automatiques non contrôlées | ☐ `#print axioms` après chaque théorème clé dans le skill Lean existant ; préférer `Nat.*_le_*`, `decide` |
| P13 | Tout l'audit est un auto-audit du producteur (règle 2 non satisfaite) | Quota / orchestration | ☐ lancer un `T1-Verifier` (modèle distinct) qui rejoue `noise_robustness_study.py` par un second chemin (ex. réimplémentation numpy du canal) avant tout passage à `H-TIER` |

## 2. Propositions de règles pour `AGENTS.md` (à valider par le propriétaire)

1. **Règle 11 — Porte « envoi externe ».** Aucun document destiné à un tiers n'est proposé à relecture avant `bash scripts/run_audit_gates.sh` vert, un test de stress sur les 2 questions les plus hostiles probables, et la présence en tête de page des mentions *in silico* et *latence cœur / bout en bout*.
2. **Règle 12 — Contrôles négatifs calculés.** Chaque contrôle négatif porte son espérance calculée à la main (ou un essai à blanc) dans le prereg ; un seuil posé sur une valeur de hasard est interdit.
3. **Règle 13 — État distant lu, jamais supposé.** Avant toute action sur une PR : `git fetch` puis `gh pr view <n> --json state,mergedAt,comments`.
4. **Règle 14 — Reçu GPU à échec fermé.** Un reçu GPU n'est citable que s'il passe `scripts/gpu_receipt_check.py` ; un repli CPU est un échec, pas un avertissement.
5. **Règle 15 — Pas de `bash -c "…"` contenant un heredoc.** Écrire les fichiers avec l'outil d'écriture (mode ajout) ou un heredoc à délimiteur entre apostrophes.

## 3. Indicateurs de suivi (honnêtes et mesurables)

| Indicateur | Cible | État au 2026-12-20 |
|---|---|---|
| `scripts/run_audit_gates.sh` | 100 % vert avant chaque PR externe | vert le 2026-12-20 sur la branche de la PR #31 (9 contrôles, 32 + 20 tests) |
| Prereg nouveaux conformes (`--strict`) | 100 % | 1/1 (`EXT-NOISE-ROBUSTNESS-01`) |
| Prereg hérités conformes | migration progressive, objectif ≥ 50 % d'ici 4 vagues | 3/38 conformes, 35 avec erreurs (rapport `prereg_lint.py`, 2026-12-20 ; inclut le nouveau prereg EXT-NOISE) — **non atteint, point de départ** |
| Incidents de quoting shell touchant des fichiers suivis | 0 | 1 (corrigé avant commit, détectable désormais) |
| Reçus GPU cités sans `gpu_receipt_check` | 0 | 1 reçu T4 (repli CPU) identifié, non cité |

## 4. Limites de cet audit
Auto-audit du producteur, sans modèle vérificateur distinct. Les contrôles ci-dessus sont des **détecteurs de pièges connus** (tripwires), pas des preuves de correction. `gpu_receipt_check.py` est heuristique (recherche de champs) ; ses faux négatifs possibles sont à étudier sur de vrais reçus.
