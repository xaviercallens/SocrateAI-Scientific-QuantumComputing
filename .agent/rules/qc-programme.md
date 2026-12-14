# Règles d'espace de travail Antigravity — SocrateAI-Scientific-QuantumComputing

Appliquer intégralement [`AGENTS.md`](../../AGENTS.md) à la racine du dépôt, puis [`GEMINI.md`](../../GEMINI.md).

Points non négociables :
1. **Planification avant implémentation** : aucune implémentation de code (Lean, Rust, Julia, Python QPU) tant que `H-GO-1` / `H-GO-2` ne sont pas levées et que `prereg/<id>.json` n'est pas commité et tagué.
2. **Producteur ≠ vérificateur** : aucun agent ne valide son propre code ni sa propre preuve.
3. **Aucune promotion de tier sans verdict humain (`H-TIER`)** ; distinguer strictement **A** (inconditionnel, ex. W4 `schar-code`) et **A-cond** (conditionnel à `openai/math`, QC Stream 1).
4. **Aucun nombre sans source** ; toute divergence ou erreur va immédiatement dans [`LL.md`](../../LL.md).
5. **Porte humaine externe (`H-EXT`)** : aucune PR, issue, commentaire ou contact vers `Alice-Bob-SW` ou les laboratoires Paris-Saclay / École Polytechnique sans accord explicite du propriétaire.
6. **`rm -rf` interdit** : déplacer les fichiers obsolètes à part.
