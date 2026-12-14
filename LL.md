# LL.md — Journal des leçons, pièges évités et corrections

Conformément à la règle 6 de [`AGENTS.md`](AGENTS.md), toute erreur détectée, piste non résolue, sur-affirmation corrigée ou divergence de vérification est consignée ici de manière horodatée. Rien n'est effacé ; les corrections s'ajoutent en suivant.

---

## 2026-12-14 — Phase QC2-P0 (Audit de cadrage Alice & Bob)

### LL-01 — Identifiant `sDPrg/deposit/25190802` introuvable en accès public
- **Constat :** requête Zenodo API (`https://zenodo.org/api/records/25190802`) → `HTTP 404: The persistent identifier is not registered` ; aucune correspondance sur GitHub, arXiv ou IACR ePrint. Les enregistrements Zenodo voisins (`25190800`, `25190808`, `25190829`) sont horodatés du 2026-12-14 entre 12h09 et 12h19 UTC, ce qui indique probablement un brouillon `/deposit/25190802` non publié ou sous embargo.
- **Correction / garde-fou :** aucune hypothèse formulée sur le contenu de ce dépôt. Création du jalon réservé **`Q2-00`** dans [`program/GOAL.md`](program/GOAL.md) pour ingestion immédiate dès fourniture du lien publié ou du PDF.

### LL-02 — Absence d'involution algébrique exacte $\alpha \leftrightarrow 1/\alpha$ sur le bruit d'un cat qubit (W1)
- **Piège détecté lors de la revue mathématique :** assimiler le compromis $|\alpha|^2$ d'un cat qubit ($p_Z \propto (\kappa_1/\kappa_2)|\alpha|^{2\times 0{,}86}$ vs $p_X \propto e^{-2|\alpha|^2} + p_X^{\text{sat}}$) à l'involution exacte $R \leftrightarrow 1/R$, $\alpha \leftrightarrow 1/\alpha$ du jouet U5 de `frustopt` serait une analogie abusive (violation de la règle 7 anti-numérologie).
- **Correction :** le transfert mathématique rigoureux depuis `frustopt` vers `anb-estimator` est la **fonctionnelle de regret minimax à deux étages** $\Phi_{\text{chip}}(\Lambda) = \inf_{\theta_{\text{fab}}} \sup_{\lambda \in \Lambda} [\log C_\lambda^\star(\theta_{\text{fab}}) - \log m_\lambda]$, distinguant les choix matériels figés à la gravure ($\theta_{\text{fab}}$) du paramètre $|\alpha|^2$ ajustable en ligne. De plus, le surcoût logique des Elevator Codes (`arXiv:2601.10786`, simulés uniquement en mémoire sans jeu de portes logiques) est explicitement isolé en **Tier C**.

### LL-03 — Distinction cat qubit 1D vs code de réseau GKP, et parité de la dimension de l'espace de phase $d = 2m$ (W2-A)
- **Piège détecté :** (i) un cat qubit à 2 composantes $\{|+\alpha\rangle, |-\alpha\rangle\}$ est un code rotationnel 1D et non un réseau GKP 2D ; (ii) l'espace de phase de $m$ modes bosoniques est $\mathbb{R}^{2m}$ (dimension toujours **paire**), donc les obstructions en dimension impaire ($d = 3, 5, 7$, dont `m.c.c.` en 3D) ne s'appliquent pas à un espace de phase bosonique complet.
- **Correction :** (i) limiter strictement l'application de la dualité symplectique de Poisson aux codes de réseau bosoniques multimodes (GKP / hybrides GKP-cat) ; (ii) cibler la **véritable obstruction paire à 3 modes ($m = 3 \implies d = 6$)**, où $E_6$ et son dual $E_6^*$ ont des minima et nombres de contact distincts ($72$ vs $54$), ce qui implique $\Phi_6^{\mathrm{Sp}} \ge \Phi_6 > 0$ ; (iii) marquer $D_4$ ($m=2$) comme **Tier N/C** (non prouvé dans la littérature) et $E_8$ ($m=4$) comme **Tier L inconditionnel** (CKMRV 2022).

### LL-04 — Anisotropie du crosstalk dipolaire $1/r^3$ entre résonateurs CPW planaires (W2-B)
- **Piège détecté :** le couplage dipolaire électromagnétique entre résonateurs coplanaires (CPW) dans un même plan suit une dépendance angulaire $(1 - 3\cos^2\theta)/r^3$, qui change de signe et n'est **pas** complètement monotone ; les corollaires Lean `D1/D1b` (Riesz $s = 3$) ne s'y appliquent donc pas directement sans hypothèse supplémentaire.
- **Correction :** restreindre l'application directe de `D1/D1b` aux **modes dipolaires verticaux hors-plan** (cavités coaxiales / stubs 3D / couplages flip-chip verticaux) ou à une **borne d'enveloppe isotrope**, et mettre au premier plan le gain **inconditionnel** de distance minimale $+7{,}46\%$ de $A_2$ sur $\mathbb{Z}^2$ (théorème de Thue, Tier L) pour le crosstalk **évanescent exponentiel** $e^{-r/\xi}$, tout en imposant un contrôle négatif d'anisotropie CPW dans `Q2-13`.
