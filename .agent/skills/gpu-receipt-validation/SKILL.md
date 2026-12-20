---
name: gpu-receipt-validation
description: Use before citing, merging or summarising any GPU/GCP T4-L4 job receipt (AgoraSwarmHermes, JEPA-QuantumLM, Dynamiqs batches) in the SocrateAI quantum-computing repo. Detects silent CPU fallback and zero-VRAM runs, and enforces VM auto-stop evidence.
---

# GPU receipt validation

Born from LL-42-e: a "T4" receipt showed `cpu_exact_p0_fallback` and 0 MiB VRAM — the job ran on CPU and would have been reported as a GPU result.

## Before citing a GPU receipt
1. `python3 scripts/gpu_receipt_check.py <receipt.json> [--min-vram-mib N]` — must exit 0. It fails on any `fallback`/`cpu_exact` marker, on dry-run/smoke/mock/stub modes, on `cuda_active: false`, on missing or zero VRAM usage fields (plan fields such as `vram_ceiling_gb` are ignored), and when no device field mentions cuda/gpu/T4/L4. It is a heuristic tripwire: also read the receipt.
2. Confirm the receipt contains the device name, peak VRAM, wall-clock, seed, and the SHA-256 of inputs/outputs. Check `python3 scripts/receipt_hygiene_check.py --self-seal <receipt.json>` (flags `WARN_ELAPSED_UNSEALED` if wall-clock keys are excluded from the digest).
3. Confirm VM auto-stop evidence: run `python3 scripts/receipt_hygiene_check.py --autostop <vm_autostop_receipt.json>` (must exit 0: requires `autostop_armed: true`, `start_utc`/`end_utc`, integer `job_exit_code`; local devbox dry-run receipts with `autostop_armed: false` fail). GPU runs only after `H-GCP`.
4. Producer != verifier: the GPU producer never validates its own checkpoint; evaluation is by an independent CPU verifier.

## If the check fails
- Do not cite the receipt anywhere external; do not describe it as a GPU result.
- Log it in `LL.md`; keep the CPU result as a CPU result.
- Propose a fail-closed option in the orchestrator (`--require-gpu`: exit non-zero instead of falling back).

## Tests
`python3 scripts/test_audit_gates.py` and `python3 scripts/test_audit_gates_v2.py` cover fallback, dry-run/smoke modes, plan-ceiling VRAM fields, `cuda_active: false`, self-seals, and `autostop_armed: false`.

## Fail-closed at the source (LL-43, P10)
Validating a receipt afterwards is only a tripwire. The durable fix is that the orchestrator refuses to start without a GPU: see `docs/PROPOSAL_REQUIRE_GPU_FLAG.md` (proposal for the AgoraSwarmHermes owner, no external action taken). Until adopted, always run `python3 scripts/gpu_receipt_check.py <receipt.json>` before citing a receipt.
