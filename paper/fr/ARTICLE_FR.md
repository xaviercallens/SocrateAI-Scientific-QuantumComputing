# Le Quantum Optimisé par Frustration et le Décodeur `Astrolabe-QEC` $E_8$

**Sous-titre :** Preuves au noyau Lean 4.34.1, synthèse FPGA ouverte sans multiplieur sous $50\,\mathrm{ns}$, certification Dual-Scale Arb 256 bits et pont avec les fluides quantiques bidimensionnels  
**Auteur :** Xavier Callens — SocrateAI Lab (Association Loi 1901), France  
**Date :** 15 décembre 2026  
**Statut :** Prépublication mise en attente hors-ligne (`paper/dist/zenodo_staged_bundle_v1/`, **non publiée sur Zenodo** — porte `H-PUB` verrouillée ; jeton `ZENODO_TOKEN` pris en charge par variable d'environnement locale).  
**PDF compilé :** [`astrolabe_frustration_quantum_fr.pdf`](astrolabe_frustration_quantum_fr.pdf) · **Source LaTeX :** [`astrolabe_frustration_quantum_fr.tex`](astrolabe_frustration_quantum_fr.tex) · **English edition :** [`../en/ARTICLE_EN.md`](../en/ARTICLE_EN.md)

---

## Résumé

Les architectures quantiques tolérantes aux pannes affrontent simultanément deux contraintes antagonistes : un système trop isolé ou figé par le désordre ne relaxe plus vers un attracteur utile tandis qu'un bruit non structuré dissout la cohérence, et le flux continu de lectures analogiques $(I,Q)$ issues des résonateurs micro-ondes doit être décodé en moins d'une microseconde sans sacrifier l'information souple par un seuillage binaire brutal. Cet article présente les résultats vérifiés des Vagues 1 à 4 du programme `SocrateAI-Scientific-QuantumComputing`, gouvernés par six registres épistémiques étanches (**Tiers A, A-cond, B, L, N/X, C**) et une séparation stricte *Producteur $\neq$ Vérificateur*.

Au cœur du Volet `QC4` (*Le Quantum Optimisé par Frustration*), soixante théorèmes sont vérifiés par le noyau **Lean 4.34.1** (`0 sorry`, `0 native_decide`, dépendant uniquement des axiomes standards `propext`, `Classical.choice` et `Quot.sound`) :
1. **Règle de dualité particule–vortex falsifiable** inspirée des films 2D d'$^4\mathrm{He}$ sur graphite (*Bras V* quantique sur la 2e couche face au contrôle négatif thermique de Kosterlitz–Thouless *Bras 0*) ;
2. **Triade algébrique $H_8 = [8,4,4] \leftrightarrow \mathrm{Steane}\,[[7,1,3]] \leftrightarrow E_8$** ($240$ racines minimales par Construction A) ;
3. **Optimalité euclidienne globale** du décodeur entier sans multiplication `Astrolabe-QEC` $E_8$ via une table constante de cinq carrés $\{0,1,4,9,16\}$, et restauration exacte d'un état propre sous parasite isolé d'une tranche temporelle ($|\delta|\le 2$ à l'échelle $S=4$) ;
4. **Encadrement énergétique dual $[E_{\mathrm{bas}}, E_{\mathrm{haut}}]$** par triangles élémentaires sur $A_2$ et annulation du taux de fuite sur état sombre de Lindblad.

Abaissé en Rust `#![no_std]` (`0` opération flottante, `0` multiplieur, latence médiane CPU **$95,81\,\mathrm{ns}$**) puis synthétisé en Verilog-2005 pipeliné sur FPGA ouvert **Lattice ECP5** (`Yosys 0.33 + nextpnr-ecp5 0.6`, $2\,247/2\,247$ vecteurs exacts au cycle près), le circuit matériel consomme **`0` bloc DSP** (`MULT18X18D = 0`), $4\,775$ `LUT4`, et atteint une latence déterministe routée de **$45,79\,\mathrm{ns}$** à $F_{\max}=43,68\,\mathrm{MHz}$ (**$21,84\times$** sous le budget de $1\,\mu\mathrm{s}$). Sur un modèle Lindblad à deux photons de qubit de chat (`QuTiP 5.3.1`, $8\times 100\,\mathrm{ns}$), le décodage temporel $E_8$ réduit de **$652\times$** l'erreur logique sous parasites d'une tranche ($0,05\,\%$ contre $32,60\,\%$) et détecte les sauts de phase à mi-mesure avec $F_1 = 0,9977$ (qui chute à $0,0531$ sous le contrôle négatif de permutation temporelle `NC-QC4-02`).

---

## Tableau de synthèse des résultats vérifiés (Vagues 1 à 4)

| Volet / Jalon | Objet & Méthode | Résultat quantitatif vérifié | Registre |
|---|---|---|---|
| `QC4-P1/P2` (Lean 4) | Triade $H_8$/Steane/$E_8$, `decodeE8Int`, borne $A_2$ | `60/60` théorèmes, `0 sorry`, axiomes standards | **Tier A** |
| `QC4-P2` (FPGA ECP5) | RTL Verilog-2005 pipeliné 2 cycles (`Yosys`/`nextpnr`) | **`0` DSP**, `4 775` LUT4, **$45,79\,\mathrm{ns}$** (`21,84×` $< 1\,\mu\mathrm{s}$) | **Tier B / N (X)** |
| `QC4-P1` (Chat 8 tr.) | Lecture Lindblad 2-photons + permutation `NC-QC4-02` | **`652×`** réd. parasites ; saut $F_1 : 0,9977 \to 0,0531$ | **Tier B / N (X)** |
| `QC4-P2` (`Cat-LLR`) | Décodage souple par décalages binaires sur $H_8$ | LER bloc `0,91 %` vs `11,05 %` dur (**gain `12,11×`**) | **Tier N (X)** |
| `QC4-P2` (Axes 1–2) | Encadrement dual $A_2$ + contrôle homologique $C_6=0$ | $E_{\mathrm{bas}}=-7,0=E_{\mathrm{gs}}$ ; $\beta_1(C_6=0) = 0$ (`100 %`) | **Tier A / N (X)** |
| `QC2-W4` (`schar-code`) | Commutation Lean 4 `DelayedMBU` + audit DAG Qualtran | `0 sorry` ; `4,81×` réduction portes `Phaseup` | **Tier A / B** |
| `QC2-W1` (`cat_minimax`) | Calibration RSA-2048/FeMoco & regret minimax $\Phi_{\mathrm{chip}}$ | Écart $\le 0,09\,\%$ (`13` pts) ; accord Rust/Py `4,25e-10` | **Tier N / C** |
| `QC2-W3` (`dislou_schur`) | Schur ordonné hybride + boules Arb `first_passage` | Surcoût `1,20 %` ; erreur EP `7,15e-16` ; `15/15` Arb | **Tier B / N** |
| `QC2-W2` (Siegel $\mathbb{H}_3$) | Obstruction GKP 3-modes $\Phi_6^{\mathrm{amb,Sp}}$ & puce $A_2$ | $\Phi_6^{\mathrm{amb,Sp}} \ge 0,48461653 > 0$ ; `-47,5 %` regret vs $A_2^{\oplus 3}$ | **Tier B / N** |
| `QC1-P1..P4` (Riesz/Grille) | Lean `GatedImageCM` + enveloppe Arb 256 bits | $E_{A_2}(d) < E_{\mathbb{Z}^2}(d) < E_{\mathrm{hex}}(d)$ (`30/30` Arb) | **Tier A / B / N** |
| `QC3` + Boucle 24h | `9/9` suites locales CPU + shards scellés SHA-256 | `64` tâches + `40` traces 2-tours (`difflib <= 0,482`) | **Tier N** |

---

## Périmètre des chiffres du décodeur et test de robustesse au bruit (mise à jour post-audit)

- **45,79 ns est la latence du seul cœur RTL $S=4$ du décodeur** (timing statique ECP5, `0` DSP, `4 775` LUT4 / `3 248` LUT Artix-7). Numérisation/démodulation, mise à l'échelle et rétroaction sont exclues ; la latence de bout en bout n'est pas mesurée.
- **« In silico » uniquement.** Tous les taux d'erreur proviennent d'émulations ; aucun n'a été confronté à de la dérive, de la fuite ou des corrélations temporelles mesurées.
- **Test de robustesse pré-enregistré** (`EXT-NOISE-ROBUSTNESS-01`, tier N proposé ; reçu `external_brief/noise_robustness_receipt.json`) : face à un arrondi $\mathbb{Z}^8$ de même densité, le gain est conservé sous valeurs aberrantes de type fuite, diaphonie et décalage de direction aléatoire ; il est perdu par le cœur entier $S=4$ sous forte dérive de mode commun et bruit corrélé. En précision flottante seul un bruit fortement corrélé ($\rho=0{,}9$, rapport environ 0,30) inverse l'avantage : l'inversion sous dérive est un effet de la grille d'entrée $S=4$, pas du seul réseau. La grille $S=4$ coûte environ 2,4× en taux d'erreur symbole à $\sigma=0{,}20$ (H-6 non soutenue).
- **Étude d'échelle de quantification & décalage RTL $S=4$ vs $S=8/16$** (`EXT-QUANT-SCALE-01`, tier N proposé ; reçu `external_brief/quant_scale_receipt.json`) : sous les deux conventions d'échantillonnage (mélange de cosets 50/50 et uniforme exacte sur les 228 081 points de $E_8$ dans $[-2,2]^8$), à $\sigma=0{,}20$ le rapport contre $\mathbb{Z}^8$ à densité égale passe de **1,30× / 1,51×** ($S=4$) à **2,35× / 2,71×** ($S=8$) et **3,04× / 3,15×** ($S=16$, contre 3,24× / 3,15× en flottant ; H-Q1–H-Q4 et NC-1–NC-3 validées dans les deux conventions ; 0/240 000 écarts avec le cœur entier $S=4$). **Limite matérielle explicite :** le RTL à entrée élargie ($S=8$ ou $S=16$) **n'est pas encore conçu ni synthétisé** (porte `H-GO-3` verrouillée ; coût LUT/latence inconnu) et constitue explicitement l'étape d'ingénierie suivante conditionnelle aux résultats du pilote sur traces réelles.
- **Vérifications reproductibles — indépendance partielle uniquement** (`verification/EXT-NOISE-ROBUSTNESS-01_verifier_report.md`, `verification/EXT-QUANT-SCALE-01_verifier_report.md`) : les rejeux ont été exécutés par des implémentations séparées dans la **même famille de modèle** (à ne pas présenter comme un audit tiers indépendant, mais comme des vérifications reproductibles par l'interlocuteur). Les reçus historiques provisoires du dépôt (dont 5 familles « B/N » proposées en Tier N) sont consignés dans `verification/TIER_AND_RECEIPT_AUDIT_2026-12-20.md` en attente de `H-TIER`.
- **Deux comparateurs différents.** Le facteur 2,452× du tableau de résultats est mesuré contre un tranchage dur par coordonnée de $\mathbb{Z}^8$ sur des constellations à 240 racines à fort bruit ; contre la référence $\mathbb{Z}^8$ de même densité du test de robustesse, le cœur entier $S=4$ donne des rapports i.i.d. de 1,77 / 1,31 / 1,13 à σ = 0,15 / 0,20 / 0,25. Les nombres ne sont pas interchangeables.

## Ce que cet article ne revendique pas (Quarantaine épistémique)

- Aucun avantage quantique expérimental ni aucune tolérance aux pannes universelle sur bruit physique non markovien réel ne sont revendiqués avant confrontation à de vraies traces QPU (`Boson 4`, soumises aux portes humaines `H-GCP` et `H-EXT`).
- Les anciennes conjectures internes réfutées (`QU-1`, enveloppe de Bogoliubov sur l'$^4\mathrm{He}$ et lien direct entre minimum de roton et géométrie `K3`) demeurent strictement maintenues en quarantaine.
- Le compromis asymétrique $(p_X, p_Z)$ d'un qubit de chat 1-mode n'est jamais confondu avec une involution symplectique exacte $L \leftrightarrow L^\ast$ d'un réseau bosonique GKP multimode.

---

## Figures haute résolution (300 DPI)

1. [`../../solvers/astrolabe_qec/figures/03_triade_H8_Steane_E8_et_dualite_He4.png`](../../solvers/astrolabe_qec/figures/03_triade_H8_Steane_E8_et_dualite_He4.png) — Pont $^4\mathrm{He}$ sur graphite (*Bras 0* vs *Bras V*) et triade $H_8 \leftrightarrow \mathrm{Steane}\,[[7,1,3]] \leftrightarrow E_8$.
2. [`../../solvers/astrolabe_qec/figures/01_niveau1_8_tranches_temporelles.png`](../../solvers/astrolabe_qec/figures/01_niveau1_8_tranches_temporelles.png) — Niveau 1 temporel (8 tranches) : immunité aux parasites isolés et détection des sauts à mi-mesure.
3. [`../../solvers/astrolabe_qec/figures/02_pipeline_fpga_tapis_roulant_e8.png`](../../solvers/astrolabe_qec/figures/02_pipeline_fpga_tapis_roulant_e8.png) — Architecture FPGA ouverte en 2 cycles (`0 DSP`, $45,79\,\mathrm{ns}$ sur Lattice ECP5).
