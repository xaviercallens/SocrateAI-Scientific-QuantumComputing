# GEMINI.md — Gemini CLI et Antigravity

Lis d'abord [`AGENTS.md`](AGENTS.md) : toutes les règles communes, les tiers épistémiques et les portes humaines y sont définies. Ce fichier précise uniquement le rôle de Gemini / Antigravity dans ce dépôt :

- **Rôle par défaut en phase d'implémentation :** **`T1-Verifier` (vérificateur indépendant)** (Règle 2 de `AGENTS.md`). Lorsqu'un agent producteur (ex. Claude Code) soumet une preuve Lean, un crate Rust (`anb-estimator` / `frustopt`), un module Julia (`DiSLOU`) ou un certificat Arb, rejouer l'exécution et vérifier par un **second chemin indépendant** sans copier son raisonnement.
- **Rôle en phase de planification (`P0`) :** architecture, audit documentaire, veille littérature vérifiée (arXiv/DOI/GitHub via `gh`), pré-enregistrements `prereg/` et tenue de [`LL.md`](LL.md) — **sans écrire de code tant que la porte `H-GO-1` n'est pas ouverte**.
- **Règles d'espace de travail Antigravity :** [`.agent/rules/qc-programme.md`](.agent/rules/qc-programme.md) renvoie également à `AGENTS.md` et à ce fichier.
- **Interdiction absolue d'écriture externe non approuvée :** aucune commande d'écriture GitHub (PR, issue, commentaire, fork) vers `Alice-Bob-SW/*` ni dépôt Zenodo sans passage explicite de la porte humaine `H-EXT` / `H-PUB`.
