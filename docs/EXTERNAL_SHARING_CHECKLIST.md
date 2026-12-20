# Checklist interne avant partage externe (`external_brief/`)

> **Usage :** document interne uniquement (ne pas envoyer tel quel à un tiers ; contient des identifiants de portes internes `H-TIER` / `H-PUB` / `H-EXT` / `H-GO-3`).

---

## 1. Quoi envoyer (et quoi ne pas envoyer)

- **Premier contact recommandé :** s'appuyer **exclusivement** sur [`external_brief/`](../external_brief/README.md) :
  - [`external_brief/technical_one_pager_en.pdf`](../external_brief/technical_one_pager_en.pdf) (1 page EN) ;
  - [`external_brief/fiche_technique_1page_fr.pdf`](../external_brief/fiche_technique_1page_fr.pdf) (1 page FR) ;
  - [`external_brief/qec_slides_en.pdf`](../external_brief/qec_slides_en.pdf) (7 slides 16:9 EN) ;
  - [`external_brief/TECHNICAL_QA.md`](../external_brief/TECHNICAL_QA.md) + commande unique `python3 external_brief/reproduce_2_results.py` (`< 10 s`, Python 3 stdlib seul).
- **Si un interlocuteur demande les articles complets :** partager les monographies mises à jour dans [`paper/en/`](../paper/en/) et [`paper/fr/`](../paper/fr/).
- **Ne pas envoyer le dépôt entier sans filtrage :** le reste du dépôt contient des reçus historiques dont certaines étiquettes sont provisoires ou trop fortes (5 familles « B/N » à lire comme Tier N, anciens reçus smoke CPU, etc., désormais consignés dans [`verification/TIER_AND_RECEIPT_AUDIT_2026-12-20.md`](../verification/TIER_AND_RECEIPT_AUDIT_2026-12-20.md)).
- **Hors périmètre QEC :** ne pas mentionner `JEPA-QuantumLM` / PR #32, ni les audits internes Hermes/EGM, ni `CryptoShield` / PQC (garder PQC en réserve uniquement si l'interlocuteur aborde la cryptanalyse sur qubits de chat).

---

## 2. Les trois points sensibles à assumer d'emblée

1. **Décalage entre le RTL actuel ($S=4$) et le gain attractif ($S=8/S=16$)**
   - Les **45,79 ns** (ECP5, 2 cycles à 43,68 MHz, 0 DSP, 4 775 LUT4 / 3 248 LUT Artix-7) concernent **le cœur RTL $S=4$ uniquement** (hors ADC/démodulation, mise à l'échelle et rétroaction).
   - À $\sigma = 0,20$ contre le comparateur strict à densité égale ($\mathbb{Z}^8$), $S=4$ donne **1,30×–1,51×**, alors que la récupération du facteur **~2,35×–3,15×** demande $S=8$ ou $S=16$ (étude logicielle pré-enregistrée `EXT-QUANT-SCALE-01`).
   - **Le RTL élargi ($S=8$ ou $S=16$) n'est pas encore conçu ni synthétisé** (porte `H-GO-3` verrouillée ; coût LUT/latence inconnu — aucun chiffre inventé). L'élargissement de la quantification d'entrée est assumé comme **l'étape d'ingénierie suivante conditionnelle** aux essais du pilote sur traces réelles ou simulées (`Dynamiqs`).
2. **Indépendance encore partielle des rejeux**
   - Les rejeux internes (certificats SHA-256/Arb, compilation Lean, `EXT-NOISE-ROBUSTNESS-01`, `EXT-QUANT-SCALE-01`) ont été exécutés par des sous-agents / scripts de la même famille de modèle.
   - **Ne jamais les présenter comme un « audit tiers indépendant »**, mais comme des **vérifications reproductibles que leurs propres ingénieurs peuvent relancer en une commande** (`< 10 s`).
3. **Discipline des statuts (zéro sur-qualification)**
   - **Pas de dépôt Zenodo publié :** le paquet dans `paper/dist/zenodo_staged_bundle_v1/` est en **staging hors ligne uniquement** (`published_to_zenodo = false`, porte `H-PUB` verrouillée).
   - **Pas de tiers « certifiés » :** tous les résultats numériques/empiriques sont au statut `proposed tier N (awaiting review)` tant que la porte humaine `H-TIER` n'est pas validée et consignée dans [`LL.md`](../LL.md).

---

## 3. Checklist humaine avant envoi

- [ ] **Relecture visuelle des 3 PDF** (`technical_one_pager_en.pdf` 1 p., `fiche_technique_1page_fr.pdf` 1 p., `qec_slides_en.pdf` 7 p.) : vérifier que mise en page, tableaux et messages (décalage $S=4$ vs $S=8/16$, comparateurs, indépendance partielle, statuts) sont conformes à ce qui sera dit en réunion.
- [ ] **Branche par défaut à jour :** vérifier que la PR contenant les derniers PDF et scripts (`quant_scale_study.py`, `TECHNICAL_QA.md`, PDFs alignés) est **fusionnée** sur `worktree-qc-stream1-prep` avant de partager un lien GitHub vers la branche principale.
- [ ] **Gates verts :** `bash scripts/run_audit_gates.sh --check-pr` → `ALL GATES PASSED`.
- [ ] **Portes humaines respectées :** accord explicite `H-EXT` avant tout envoi externe ; `H-PUB` avant toute publication Zenodo/arXiv ; `H-TIER` avant toute promotion de tier ; `H-GO-3` avant toute conception RTL $S=8/16$.
