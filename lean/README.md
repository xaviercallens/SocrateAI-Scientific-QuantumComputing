# `lean/` — Bibliothèque Lean 4.34.1 `CatCircuits` (`11` Modules, `316` Théorèmes Publics)

Bibliothèque de vérification formelle Lean `v4.34.1` autonome (sans dépendance Mathlib, compilation complète `lake build` en quelques secondes, `0 sorry`, `0 admit`, `0 native_decide`). Chaque théorème public est audité au niveau de l'environnement du noyau par [`scripts/axiom_audit.py`](scripts/axiom_audit.py) (`axiomes ⊆ {propext, Classical.choice, Quot.sound}`) et verrouillé par empreinte SHA-256 dans [`docs/statement_lock.json`](docs/statement_lock.json) (`432` déclarations sur `9` modules verrouillés).

Revue complète de la littérature Lean 4 Quantum Computing (2025–2026) et architecture de la bibliothèque : [`../docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md`](../docs/LEAN4_QUANTUM_COMPUTING_LITERATURE_REVIEW.md).

## Modules (`CatCircuits.lean`)

| Module | Vague / Jalon | Théorèmes publics | Empreinte d'axiomes | Objet formalisé |
|---|---|---:|---|---|
| [`CatCircuits/DelayedMBU.lean`](CatCircuits/DelayedMBU.lean) | Vague 1 (`Q2-02`) | `4` | `⊆ {propext, Classical.choice, Quot.sound}` | Commutation exacte `delayed_mbu ≡ immediate_mbu` (`Alice-Bob-SW/schar-code`, `arXiv:2610.37839`). |
| [`CatCircuits/GatedImageCM.lean`](CatCircuits/GatedImageCM.lean) | Vague 3 (`Q1-P1`) | `83` | `⊆ {propext, Classical.choice, Quot.sound}` | Monotonie complète du noyau image sous grille métallique (Riesz & Coulomb) + contrôle négatif Rydberg-dressing. |
| [`CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean`](CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean) | Vague 4 (`Q4-01`) | `18` | `⊆ {propext, Classical.choice, Quot.sound}` | Dualité $^4\mathrm{He}$ (`Bras V` / `Bras 0`), Hamming étendu $H_8 [8,4,4]$, `240` racines $E_8$, CSS Steane $[[7,1,3]]$, parité `decodeD8Int`. |
| [`CatCircuits/AstrolabeQEC_Temporal8_E8.lean`](CatCircuits/AstrolabeQEC_Temporal8_E8.lean) | Vague 4 (`Q4-02`) | `35` | `⊆ {propext, Classical.choice, Quot.sound}` | Décodeur entier sans multiplieur `decodeE8Int` (LUT `{0,1,4,9,16}`), optimalité euclidienne globale & robustesse temporelle 8 tranches. |
| [`CatCircuits/A2TriangleBracket.lean`](CatCircuits/A2TriangleBracket.lean) | Vague 4 (`Q4-06`) | `7` | `⊆ {propext, Classical.choice, Quot.sound}` | Décomposition en triangles élémentaires sur $A_2$ et borne énergétique duale d'Anderson $[E_{\mathrm{bas}}, E_{\mathrm{haut}}]$. |
| [`CatCircuits/SteaneSoftCapacity.lean`](CatCircuits/SteaneSoftCapacity.lean) | Vague 5 (`Q4-09`) | `7` | `⊆ {propext, Quot.sound}` | Collision syndromique dure à poids 2 vs recouvrement unique à 2 effacements (Steane) et 3 effacements ($H_8$). |
| [`CatCircuits/FrustrationBridgePruning.lean`](CatCircuits/FrustrationBridgePruning.lean) | Vague 5 (`QB-01`) | `16` | `⊆ {propext, Classical.choice, Quot.sound}` | Non-propriété de Hecke des 24 Niemeier, $\tau(1..6)$ de Ramanujan, élagage certifié sans faux rejet & cellules $s\cdot E_8$. |
| [`CatCircuits/SymplecticPauliCatFrame.lean`](CatCircuits/SymplecticPauliCatFrame.lean) | Vague 11A (`Q2-21`) | `47` | `⊆ {propext, Quot.sound}` (`0 Classical.choice`) | Algèbre symplectique de Pauli à $n$ qubits, suivi de trame de Clifford et théorème de préservation du bruit biaisé $\{I, Z\}$ des portes de qubits de chat (`NC-LEAN-W11A-01`, `NC-LEAN-W11A-02`). |
| [`CatCircuits/ProductCodeLDPCCat.lean`](CatCircuits/ProductCodeLDPCCat.lean) | Vague 11A (`Q4-14`) | `32` | `⊆ {propext, Classical.choice, Quot.sound}` | Code produit 2D LDPC-chat $H_8 [8,4,4] \otimes \mathrm{Rep}_5 [5,1,5]$ (`40` chats physiques), distance $d_Z = 20$ / poids 4, effacement d'une ligne de 8 chats & relèvement CSS (`NC-LEAN-W11A-03`, `NC-LEAN-W11A-04`). |
| [`CatCircuits/QuantumHoareResourceCalculus.lean`](CatCircuits/QuantumHoareResourceCalculus.lean) | Vague 11B (`Q2-22`) | `43` | `⊆ {propext, Quot.sound}` (`0 Classical.choice`) | AST classico-quantique `CQProg`, monoïde de coût & profondeur parallèle `Nat.max` (Frame Lemma), triplets de Hoare, survie de Bernoulli/ERUB, Table IV de Gouzien (`secp256k1`) & non-repliement `Boson 4` `Z^{2k}` (`NC-LEAN-W11B-01`). |
| [`CatCircuits/TwoPhotonCatHalfAngleAndShor.lean`](CatCircuits/TwoPhotonCatHalfAngleAndShor.lean) | Vague 11B (`Q4-15`) | `24` | `⊆ {propext, Classical.choice, Quot.sound}` | Anneau $\mathbb{Z}[i]$, lieu stationnaire du chat 2-modes $\alpha^2 g_2^* = \epsilon_d$, loi de demi-angle (`NC-LEAN-W11B-02`), compensation exacte à 4 boutons (`NC-LEAN-W11B-03`) & factorisation de Shor $N = 15$ (`NC-LEAN-W11B-04`). |

## Vérification rapide

```bash
PATH="$HOME/.elan/bin:$PATH" lake build
python3 scripts/sorry_grep.py .
python3 scripts/statement_lock.py --lock docs/statement_lock.json --check \
  CatCircuits/DelayedMBU.lean \
  CatCircuits/GatedImageCM.lean \
  CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean \
  CatCircuits/AstrolabeQEC_Temporal8_E8.lean \
  CatCircuits/A2TriangleBracket.lean \
  CatCircuits/SymplecticPauliCatFrame.lean \
  CatCircuits/ProductCodeLDPCCat.lean \
  CatCircuits/QuantumHoareResourceCalculus.lean \
  CatCircuits/TwoPhotonCatHalfAngleAndShor.lean
PATH="$HOME/.elan/bin:$PATH" python3 scripts/axiom_audit.py CatCircuits
```
