# Proposition — option `--require-gpu` (échec franc au lieu d'un repli CPU silencieux)

> **Statut : proposition au propriétaire d'AgoraSwarmHermes. Aucune action n'a été faite sur ce dépôt** (règle `H-EXT` : pas de PR/commentaire sans accord). Tier **C** (proposition de conception) — critère de réfutation : si le patch ci-dessous ne fait pas échouer un lot lancé sur une VM sans GPU, il est inutile.

## Problème (P10 de `docs/AUDIT_IMPROVEMENT_PLAN_EXTERNAL_BRIEF.md`)
Le reçu T4 du lot `quantumlm` (PR #32 d'AgoraSwarmHermes) indiquait `cpu_exact_p0_fallback` et `0 MiB` de VRAM : le lot a « réussi » sans avoir utilisé le GPU. Un reçu vert ne prouve donc pas l'usage du T4.

## Changement proposé (côté orchestrateur)
1. Nouveau drapeau `--require-gpu` (et variable `AGORA_REQUIRE_GPU=1`), **actif par défaut** pour toute tâche portant le label `agora:t4`.
2. Au démarrage du lot, sonde GPU : `nvidia-smi --query-gpu=name,memory.total --format=csv,noheader` ; si la commande échoue ou renvoie 0 GPU → **exit 3** avant tout calcul, reçu `status: "refused_no_gpu"`.
3. À la fin du lot, le reçu doit contenir `device` (ex. `cuda:0 Tesla T4`) et `peak_vram_mib > 0` mesuré (`torch.cuda.max_memory_allocated()` ou `nvidia-smi`) ; sinon le statut est `failed_cpu_fallback`, pas `ok`.
4. Toute branche de code contenant `fallback` / `cpu_exact` doit, sous `--require-gpu`, lever une exception au lieu de poursuivre.
5. Le verrou GPU et l'extinction VM (`vm_autostop_guard.sh`) restent inchangés et s'exécutent aussi sur échec.

## Esquisse de patch (Python, indicative)
```python
def assert_gpu_or_die(require: bool) -> dict:
    import subprocess
    cp = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                        capture_output=True, text=True)
    ok = cp.returncode == 0 and cp.stdout.strip()
    if require and not ok:
        raise SystemExit(3)  # refused_no_gpu
    return {"device": cp.stdout.strip() or "cpu", "gpu_present": bool(ok)}
```

## Côté SocrateAI (déjà en place, indépendant du propriétaire d'AgoraSwarmHermes)
- `scripts/gpu_receipt_check.py` : rejette tout reçu avec repli CPU, VRAM nulle ou périphérique absent.
- Skill `gpu-receipt-validation` : à lire avant de citer ou fusionner un reçu GPU.
- `scripts/run_audit_gates.sh` ne cite aucun reçu GPU ; les documents externes ne mentionnent pas ces lots (`scripts/external_scope_lint.py`).

## Limites
Un contrôle de champs de reçu reste une heuristique : un reçu forgé ou mal formé peut passer. Le vrai garde-fou est le refus de démarrer sans GPU (point 2).
