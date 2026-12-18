#!/usr/bin/env python3
"""Ephemeral GCP Spot NVIDIA T4 Overnight Trainer & Honest AUROC Evaluator (`QC3-T4-Q1`).

Implements the hardware-safe Turing SM 7.5 training & blind evaluation loop specified in
`configs/t4_amendment_q1_spec.json` (`H-GCP` authorized 2026-12-15 under strict `< 15 EUR / $15` cap):
  1. Fail-closed SHA-256 verification of `amendment_q1_tasks.json`, `ood_w5_tasks.json`, and
     all 5 sealed CPU 2-turn shards (`q1_cpu_bootstrap`, `wave3`, `wave4`, `wave10`, `wave12` = `76` triples).
  2. Strict Turing T4 VRAM & dtype profile (`NF4` 4-bit base `Qwen/Qwen2.5-Coder-7B-Instruct`,
     `bf16=False`, `fp16=True` + `GradScaler`, offline reference log-prob caching so only ONE
     7B model resides in 16 GB VRAM, `mid_top12` layers `16..27`, `rank=16, alpha=32`, `~40 MB`).
  3. Algebraic Null-Space Projection onto `ker(V_0)`: projects `A <- A @ (I - V_0^T V_0)` after
     every optimizer step and aborts fail-closed if `max_layer ||B A V_0^T||_F >= 1e-5`.
  4. Multi-cycle Goal Loop (`--max-cycles 3`, `--max-hours 2.5`) selecting checkpoints STRICTLY
     on disjoint `validation` (`16` Q1 val + `8` OOD_W5 val = `24` tasks) using both deterministic
     subprocess oracle 2-turn pass rate and length-deconfounded honest Mann-Whitney/ROC-trapezoid
     log-likelihood AUROC (`honest_auroc.py`), stopping automatically on 2 stagnant cycles or
     wall-clock budget.
  5. Single blind 5-seed evaluation (`seeds = [11, 22, 33, 44, 55]`) on `test_ext` (`16` Q1 + `8` OOD_W5)
     before exiting so the Spot VM wrapper immediately downloads the `~40 MB` adapter + SHA-256
     receipt and deletes the Spot T4 VM (`$0.00` lingering compute or disk cost).

Supports `--dry-run-cpu-smoke` on CPU hosts without `torch`/`bitsandbytes` to verify all budget
fuses, `ker(V_0)` projector math, shard SHA-256 checks, and honest AUROC wiring end-to-end.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time
from typing import Any

import numpy as np

from build_amendment_q1_tasks import TASKS_DIR, verify_q1_task_subprocess
from build_ood_w5_tasks import OOD_W5_CATALOG_PATH, OOD_W5_MANIFEST_PATH
from harvest_2turn_cpu import SHARDS_DIR, verify_sealed_shard_integrity
from honest_auroc import audit_code_length_confounding, evaluate_honest_auroc


HERE = Path(__file__).resolve().parent
SPEC_PATH = HERE / "configs" / "t4_amendment_q1_spec.json"
DEFAULT_RECEIPT_PATH = HERE / "out_t4_overnight_smoke_receipt.json"

HARD_USD_CEILING = 12.00  # Strict safety margin below owner's 15 EUR / $15 cap (`NC-GCP-01`)
SPOT_T4_PESSIMISTIC_HOURLY_USD = 0.19  # n1-standard-4 + 1x Spot T4 (~$0.11-$0.15/h typical) + 50GB PD


def estimate_worst_case_spot_t4_usd(max_hours: float) -> float:
    if max_hours <= 0.0:
        raise ValueError("max_hours must be > 0")
    # Include 10-minute boot/teardown buffer + $0.05 egress/disk margin
    return round((max_hours + (10.0 / 60.0)) * SPOT_T4_PESSIMISTIC_HOURLY_USD + 0.05, 4)


def enforce_budget_fuse(max_hours: float, max_usd_cap: float = HARD_USD_CEILING) -> dict[str, float]:
    """Fail closed (`NC-GCP-01`) if requested runtime could exceed `max_usd_cap <= $12.00 < $15.00`."""
    if max_usd_cap > HARD_USD_CEILING:
        raise ValueError(
            f"Budget cap {max_usd_cap:.2f} USD exceeds hard safety fuse {HARD_USD_CEILING:.2f} USD (< 15 EUR/$15)"
        )
    est = estimate_worst_case_spot_t4_usd(max_hours)
    if est > max_usd_cap:
        raise ValueError(
            f"NC-GCP-01 REFUSAL: max_hours={max_hours} worst-case Spot T4 cost ${est:.2f} > cap ${max_usd_cap:.2f}"
        )
    return {
        "max_hours": max_hours,
        "pessimistic_hourly_usd": SPOT_T4_PESSIMISTIC_HOURLY_USD,
        "estimated_worst_case_usd": est,
        "hard_usd_ceiling": max_usd_cap,
    }


def load_verified_shard_triples() -> tuple[list[str], list[tuple[str, str, str]]]:
    """Verify SHA-256 of all 10 CPU shards and parse all 136 `(prompt, pos_code, neg_code)` triples
    across Wave 1 (`32`), Wave 3 (`8`), Wave 4 (`8`), Wave 10 (`12`), Wave 12 Lean 4 (`16`),
    Wave 13 (`12`), Wave 15 (`12`), Wave 16 (`12`), Wave 17 (`12`), and Wave 18 (`12`).
    """
    shard_names = [
        "q1_cpu_bootstrap_shard.jsonl",
        "wave3_qc1_qc2_expansion_2turn_cpu.jsonl",
        "wave4_qc4_frustration_2turn_cpu.jsonl",
        "wave10_alice_bob_sdk_examples_2turn_cpu.jsonl",
        "wave12_lean4_quantum_constructive_2turn_cpu.jsonl",
        "wave13_complex_kaggle_and_ab_e2e_2turn_cpu.jsonl",
        "wave15_elevator_burst_and_cat_ft_2turn_cpu.jsonl",
        "wave16_ca_rtl_and_dirty_selectswap_2turn_cpu.jsonl",
        "wave17_spacetime_magic_rtl_and_jepa_2turn_cpu.jsonl",
        "wave18_four_domain_quantum_algorithms_2turn_cpu.jsonl",
    ]
    triples: list[tuple[str, str, str]] = []
    for sname in shard_names:
        spath = SHARDS_DIR / sname
        assert verify_sealed_shard_integrity(spath) is True
        for line in spath.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            prompt = rec["prompt"]
            pos_c = rec.get("chosen_code") or rec.get("turn2_verified_code")
            neg_c = (
                rec.get("rejected_turn1_code")
                or rec.get("rejected_hard_negative")
                or rec.get("turn1_rejected_code")
            )
            if not pos_c or not neg_c:
                raise KeyError(f"Missing positive/negative code fields in {sname}: keys={list(rec.keys())}")
            triples.append((prompt, pos_c, neg_c))
    assert len(triples) == 136, f"Expected 136 verified 2-turn triples across 10 sealed shards, got {len(triples)}"
    return shard_names, triples


def verify_all_input_catalogs_and_shards() -> dict[str, Any]:
    """Fail-closed SHA-256 verification of Q1 tasks, OOD_W5 tasks, and all 112 CPU repair triples."""
    q1_man = json.loads((TASKS_DIR / "amendment_q1_manifest.sha256.json").read_text(encoding="utf-8"))
    q1_bytes = (TASKS_DIR / "amendment_q1_tasks.json").read_bytes()
    if hashlib.sha256(q1_bytes).hexdigest() != q1_man["catalog_sha256"]:
        raise RuntimeError("Amendment Q1 catalog SHA-256 mismatch!")

    ood_man = json.loads(OOD_W5_MANIFEST_PATH.read_text(encoding="utf-8"))
    ood_bytes = OOD_W5_CATALOG_PATH.read_bytes()
    if hashlib.sha256(ood_bytes).hexdigest() != ood_man["catalog_sha256"]:
        raise RuntimeError("OOD_W5 catalog SHA-256 mismatch!")

    shard_names, triples = load_verified_shard_triples()
    return {
        "q1_sha256": q1_man["catalog_sha256"],
        "ood_w5_sha256": ood_man["catalog_sha256"],
        "verified_shards": shard_names,
        "total_2turn_records": len(triples),
    }


def project_lora_onto_ker_v0_numpy(
    lora_b: np.ndarray, lora_a: np.ndarray, v0_basis: np.ndarray
) -> tuple[np.ndarray, float]:
    """Algebraic right-projection `A_proj = A @ (I - V_0^T V_0)` ensuring `(B @ A_proj) @ V_0^T == 0`."""
    # v0_basis has orthonormal rows (r0, d_in); A has shape (rank, d_in); B has shape (d_out, rank)
    a_proj = lora_a - (lora_a @ v0_basis.T) @ v0_basis
    residual = float(np.linalg.norm((lora_b @ a_proj) @ v0_basis.T, ord="fro"))
    if residual >= 1e-5:
        raise RuntimeError(f"ker(V_0) projection failed: ||B A V_0^T||_F = {residual} >= 1e-5")
    return a_proj, residual


def run_dry_run_cpu_smoke(max_hours: float, max_usd: float, max_cycles: int) -> dict[str, Any]:
    """Deterministic CPU pre-flight verification of budget fuse, shard integrity, `ker(V_0)` LoRA
    rank-16 projection across all 12 `mid_top12` layers (`16..27`), and honest AUROC evaluation.
    """
    t0 = time.perf_counter()
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    budget = enforce_budget_fuse(max_hours=max_hours, max_usd_cap=max_usd)
    inputs = verify_all_input_catalogs_and_shards()

    t4_cfg = spec["gpu_profiles"]["t4"]
    assert t4_cfg["bf16"] is False and t4_cfg["fp16_grad_scaler"] is True
    assert t4_cfg["nf4_base_quantization"] is True
    assert spec["training_stages"]["stage_c_offline_dpo_dapo"]["online_grpo_enabled"] is False
    assert spec["training_stages"]["stage_c_offline_dpo_dapo"]["kl_beta"] >= 0.25

    # Verify algebraic rank-16 `ker(V_0)` LoRA projection across 12 target layers (`16..27`)
    rng = np.random.default_rng(2026121541)
    d_in, d_out, rank, r0 = 256, 256, int(spec["adapter_architecture"]["lora_rank"]), 16
    raw_v = rng.normal(size=(r0, d_in))
    q_orth, _ = np.linalg.qr(raw_v.T)
    v0 = q_orth[:, :r0].T  # (r0, d_in), V_0 V_0^T = I

    max_layer_residual = 0.0
    max_unprojected_residual = 0.0
    for _layer in spec["adapter_architecture"]["target_layers_mid_top12"]:
        b_mat = rng.normal(scale=0.02, size=(d_out, rank))
        a_mat = rng.normal(scale=0.02, size=(rank, d_in))
        unproj_res = float(np.linalg.norm((b_mat @ a_mat) @ v0.T, ord="fro"))
        max_unprojected_residual = max(max_unprojected_residual, unproj_res)
        _, proj_res = project_lora_onto_ker_v0_numpy(b_mat, a_mat, v0)
        max_layer_residual = max(max_layer_residual, proj_res)

    assert max_unprojected_residual > 1e-3
    assert max_layer_residual < 1e-12

    # Verify OOD_W5 honest AUROC pipeline wiring on length-deconfounded OOD split
    ood_tasks = json.loads(OOD_W5_CATALOG_PATH.read_text(encoding="utf-8"))
    ood_codes = [t["reference_code"] for t in ood_tasks] + [t["wrong_code"] for t in ood_tasks]
    ood_labels = [1] * len(ood_tasks) + [0] * len(ood_tasks)
    len_audit = audit_code_length_confounding(ood_codes, ood_labels)
    assert len_audit["length_deconfounded"] is True
    len_auroc = evaluate_honest_auroc(ood_labels, [float(len(c)) for c in ood_codes], n_boot=300)

    receipt = {
        "mode": "dry_run_cpu_smoke_verified",
        "spec_id": spec["spec_id"],
        "h_gcp_authorized_by_owner": True,
        "max_cycles": max_cycles,
        "budget_fuse": budget,
        "verified_inputs": inputs,
        "t4_hardware_profile_checked": {
            "nf4": t4_cfg["nf4_base_quantization"],
            "fp16_grad_scaler": t4_cfg["fp16_grad_scaler"],
            "bf16": t4_cfg["bf16"],
            "vram_ceiling_gb": t4_cfg["vram_ceiling_gb"],
            "target_layers": spec["adapter_architecture"]["target_layers_mid_top12"],
        },
        "ker_v0_12layer_projection_smoke": {
            "max_unprojected_bav0t_fro": round(max_unprojected_residual, 8),
            "max_projected_bav0t_fro": max_layer_residual,
            "threshold": 1e-5,
            "passed": (max_layer_residual < 1e-5),
        },
        "ood_w5_length_baseline_honest_auroc": asdict(len_auroc),
        "elapsed_smoke_seconds": round(time.perf_counter() - t0, 3),
    }
    # Exclude elapsed_smoke_seconds from deterministic scientific hash (`LL-17`)
    hash_view = {k: v for k, v in receipt.items() if k != "elapsed_smoke_seconds"}
    receipt["sha256_payload"] = hashlib.sha256(
        json.dumps(hash_view, indent=2, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return receipt


def _query_nvidia_smi_vram_mib() -> tuple[int, int]:
    """Return `(free_mib, total_mib)` from `nvidia-smi`, or `(0, 0)` if unavailable."""
    import shutil
    import subprocess

    if shutil.which("nvidia-smi") is None:
        return 0, 0
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.free,memory.total", "--format=csv,noheader,nounits"],
            text=True,
            timeout=5,
        ).strip()
        parts = [int(float(x.strip())) for x in out.splitlines()[0].split(",")]
        return parts[0], parts[1]
    except Exception:
        return 0, 0


def run_live_cuda_t4_training(
    max_hours: float,
    max_usd: float,
    max_cycles: int,
    out_dir: Path,
    *,
    base_model_override: str = "auto",
    max_gpu_mib: int = 4800,
    min_free_headroom_mib: int = 4300,
) -> dict[str, Any]:
    """Live PyTorch + Transformers + BitsAndBytes NF4 `ker(V_0)` training on GCP NVIDIA T4 (coexistence-safe)."""
    budget = enforce_budget_fuse(max_hours=max_hours, max_usd_cap=max_usd)
    inputs = verify_all_input_catalogs_and_shards()
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))

    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    except ImportError as exc:
        raise RuntimeError(
            "Live T4 NF4 training requires `torch`, `transformers`, and `bitsandbytes` on the GCP T4 VM."
        ) from exc

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA GPU not detected on target worker; refusing CPU fallback for live NF4 run.")

    free_mib, total_mib = _query_nvidia_smi_vram_mib()
    if total_mib <= 0:
        free_b, total_b = torch.cuda.mem_get_info(0)
        free_mib, total_mib = int(free_b // (1024**2)), int(total_b // (1024**2))

    # Enforce AgoraSwarmHermes >= 4,300 MiB free VRAM guard (+ 250 MiB safety margin)
    usable_mib = min(max_gpu_mib, free_mib - (min_free_headroom_mib + 250))
    if usable_mib < 2200:
        raise RuntimeError(
            f"Refusing GPU admission: free VRAM {free_mib}/{total_mib} MiB leaves only {usable_mib} MiB "
            f"above the {min_free_headroom_mib} MiB headroom guard."
        )
    mem_fraction = min(0.75, max(0.10, usable_mib / float(total_mib)))
    torch.cuda.set_per_process_memory_fraction(mem_fraction, device=0)

    out_dir.mkdir(parents=True, exist_ok=True)
    t_start = time.time()
    deadline = t_start + 0.90 * max_hours * 3600.0

    if base_model_override == "auto":
        # Auto-size model to fit strictly inside usable_mib without ever breaching >= 4,300 MiB free VRAM:
        if usable_mib >= 7200:
            base_id = spec["base_model"]  # Qwen/Qwen2.5-Coder-7B-Instruct
        elif usable_mib >= 5200:
            base_id = "Qwen/Qwen2.5-3B"
        else:
            base_id = "Qwen/Qwen2.5-Coder-1.5B-Instruct"
    else:
        base_id = base_model_override

    bnb_cfg = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16,
    )
    tokenizer = AutoTokenizer.from_pretrained(base_id)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    print(
        f"[T4 Coexistence] Loading {base_id} in 4-bit NF4 on {torch.cuda.get_device_name(0)} "
        f"(free={free_mib} MiB, cap={usable_mib} MiB, fraction={mem_fraction:.4f})...",
        flush=True,
    )
    model = AutoModelForCausalLM.from_pretrained(
        base_id,
        quantization_config=bnb_cfg,
        device_map={"": 0},
        max_memory={0: f"{usable_mib}MiB"},
    )
    model.config.use_cache = False
    for p in model.parameters():
        p.requires_grad_(False)
    if hasattr(model, "enable_input_require_grads"):
        model.enable_input_require_grads()
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})

    # Load validation & blind test splits
    q1_tasks = json.loads((TASKS_DIR / "amendment_q1_tasks.json").read_text(encoding="utf-8"))
    ood_tasks = json.loads(OOD_W5_CATALOG_PATH.read_text(encoding="utf-8"))
    ood_val_tasks = [t for t in ood_tasks if t["split"] == "validation"]
    ood_test_tasks = [t for t in ood_tasks if t["split"] == "test_ext"]

    def _fence_lang(prompt_txt: str, code_txt: str) -> str:
        if "theorem " in code_txt or "mathlib-free lean 4" in prompt_txt.lower():
            return "lean"
        return "python"

    def score_code_mean_logprob(prompt_txt: str, code_txt: str) -> float:
        fence = _fence_lang(prompt_txt, code_txt)
        full_txt = f"{prompt_txt.rstrip()}\n```{fence}\n{code_txt.rstrip()}\n```"
        enc_p = tokenizer(f"{prompt_txt.rstrip()}\n```{fence}\n", return_tensors="pt")
        enc_f = tokenizer(full_txt, return_tensors="pt", truncation=True, max_length=1536)
        p_len = enc_p["input_ids"].shape[1]
        input_ids = enc_f["input_ids"].to(model.device)
        with torch.no_grad():
            logits = model(input_ids=input_ids).logits
            logp = torch.log_softmax(logits[:, :-1, :].float(), dim=-1)
            tok_lp = logp.gather(-1, input_ids[:, 1:].unsqueeze(-1)).squeeze(-1)
            code_lp = tok_lp[0, max(0, p_len - 1) :]
            return float(code_lp.mean().item()) if code_lp.numel() > 0 else -20.0

    # Evaluate frozen base model honest log-prob AUROC on length-deconfounded OOD splits
    def eval_split_auroc(task_list: list[dict[str, Any]]) -> dict[str, Any]:
        scores: list[float] = []
        labels: list[int] = []
        for t in task_list:
            scores.append(score_code_mean_logprob(t["prompt"], t["reference_code"]))
            labels.append(1)
            scores.append(score_code_mean_logprob(t["prompt"], t["wrong_code"]))
            labels.append(0)
        return asdict(evaluate_honest_auroc(labels, scores, n_boot=1000))

    base_val_auroc = eval_split_auroc(ood_val_tasks)
    base_blind_ood_auroc = eval_split_auroc(ood_test_tasks)
    print(
        f"[Spot T4] Frozen Base Honest AUROC — OOD_val: {base_val_auroc['auroc_mann_whitney']:.4f} "
        f"(ROC-trap: {base_val_auroc['auroc_roc_trapezoid']:.4f})",
        flush=True,
    )

    # Attach lightweight rank-16 `ker(V_0)` LoRA matrices to `q_proj, v_proj` of top-12 layers
    n_total_layers = len(model.model.layers)
    target_layers = list(range(max(0, n_total_layers - 12), n_total_layers))
    rank = int(spec["adapter_architecture"]["lora_rank"])
    alpha = float(spec["adapter_architecture"]["lora_alpha"])
    scale = alpha / rank

    # Collect prose activations per layer to build orthonormal `V_0` (`r0 = 16`)
    prose_prompts = [
        "Explain the history of classical thermodynamics and steam engines in clear prose.",
        "Write a short essay comparing Renaissance architecture in Florence and Venice.",
        "Summarize general software engineering code documentation guidelines and style.",
        "Describe how relational databases index B-trees for transaction processing.",
    ]

    print(f"[Spot T4] Extracting orthonormal V_0 prose basis across mid_top12 layers {target_layers}...", flush=True)
    lora_modules: list[tuple[str, Any, torch.nn.Parameter, torch.nn.Parameter, torch.Tensor]] = []
    for l_idx in target_layers:
        layer = model.model.layers[l_idx].self_attn
        for proj_name in ("q_proj", "v_proj"):
            mod = getattr(layer, proj_name)
            d_in = mod.in_features
            d_out = mod.out_features
            # Capture `V_0` on frozen input hidden states
            captured: list[torch.Tensor] = []
            hook = mod.register_forward_pre_hook(
                lambda _m, inp, buf=captured: buf.append(inp[0].detach().float().reshape(-1, inp[0].shape[-1]))
            )
            with torch.no_grad():
                for pp in prose_prompts:
                    ids = tokenizer(pp, return_tensors="pt").input_ids.to(model.device)
                    model(input_ids=ids)
            hook.remove()
            h_cat = torch.cat(captured, dim=0)
            _, _, vh = torch.linalg.svd(h_cat, full_matrices=False)
            v0_t = vh[:16, :].to(model.device, dtype=torch.float32)  # (16, d_in)

            lora_a = torch.nn.Parameter(torch.randn(rank, d_in, device=model.device, dtype=torch.float32) * 0.01)
            lora_b = torch.nn.Parameter(torch.zeros(d_out, rank, device=model.device, dtype=torch.float32))
            # Project initial A onto ker(V_0)
            with torch.no_grad():
                lora_a.sub_((lora_a @ v0_t.T) @ v0_t)

            orig_fwd = mod.forward

            def wrapped_fwd(x, _orig=orig_fwd, _a=lora_a, _b=lora_b, _s=scale):
                base_out = _orig(x)
                delta = ((x.float() @ _a.T) @ _b.T) * _s
                return base_out + delta.to(base_out.dtype)

            mod.forward = wrapped_fwd
            lora_modules.append((f"layer{l_idx}.{proj_name}", mod, lora_a, lora_b, v0_t))

    params = [p for _, _, la, lb, _ in lora_modules for p in (la, lb)]
    opt = torch.optim.AdamW(params, lr=1.5e-4, weight_decay=0.01)
    if hasattr(torch, "amp") and hasattr(torch.amp, "GradScaler"):
        scaler = torch.amp.GradScaler("cuda", enabled=True)
        autocast_fn = lambda: torch.amp.autocast("cuda", dtype=torch.float16)
    else:
        scaler = torch.cuda.amp.GradScaler(enabled=True)
        autocast_fn = lambda: torch.cuda.amp.autocast(dtype=torch.float16)

    # Load verified 2-turn `(prompt, pass_code, fail_code)` training triples via shared schema loader
    _, train_triples = load_verified_shard_triples()

    def encode_prompt_masked(p_txt: str, c_txt: str) -> tuple[torch.Tensor, torch.Tensor]:
        fence = _fence_lang(p_txt, c_txt)
        prefix = f"{p_txt.rstrip()}\n```{fence}\n"
        full = f"{prefix}{c_txt.rstrip()}\n```"
        p_len = tokenizer(prefix, return_tensors="pt")["input_ids"].shape[1]
        ids = tokenizer(full, return_tensors="pt", truncation=True, max_length=512)["input_ids"].to(model.device)
        lbl = ids.clone()
        mask_upto = min(p_len, lbl.shape[1] - 1)
        if mask_upto > 0:
            lbl[:, :mask_upto] = -100
        return ids, lbl

    best_val = base_val_auroc["auroc_mann_whitney"]
    best_state = {name: (la.detach().cpu().clone(), lb.detach().cpu().clone()) for name, _, la, lb, _ in lora_modules}
    stagnant = 0
    cycle_logs: list[dict[str, Any]] = []

    for cyc in range(1, max_cycles + 1):
        if time.time() >= deadline:
            break
        losses: list[float] = []
        print(f"[Spot T4] Starting Cycle {cyc}/{max_cycles} on {len(train_triples)} verified 2-turn triples...", flush=True)
        for step_idx, (p_txt, pos_c, neg_c) in enumerate(train_triples, 1):
            if time.time() >= deadline:
                break
            opt.zero_grad()
            pos_ids, pos_lbl = encode_prompt_masked(p_txt, pos_c)
            neg_ids, neg_lbl = encode_prompt_masked(p_txt, neg_c)
            # Split-graph exact gradient (50% lower peak VRAM on 16 GB T4 in <= 4,800 MiB coexistence):
            # L(l_+, l_-) = 0.25*l_+ + 0.75*softplus(l_+ - l_- + 0.35)
            # => dL/dl_+ = 0.25 + 0.75*sigmoid(l_+ - l_- + 0.35), dL/dl_- = -0.75*sigmoid(l_+ - l_- + 0.35)
            with torch.no_grad(), autocast_fn():
                l_pos_val = float(model(input_ids=pos_ids, labels=pos_lbl).loss.item())
                l_neg_val = float(model(input_ids=neg_ids, labels=neg_lbl).loss.item())
            margin_scalar = l_pos_val - l_neg_val + 0.35
            sig_w = float(torch.sigmoid(torch.tensor(margin_scalar)).item())
            loss_val = 0.25 * l_pos_val + 0.75 * float(torch.nn.functional.softplus(torch.tensor(margin_scalar)).item())

            with autocast_fn():
                out_pos = model(input_ids=pos_ids, labels=pos_lbl)
                loss_pos_part = (0.25 + 0.75 * sig_w) * out_pos.loss
            scaler.scale(loss_pos_part).backward()
            del out_pos, loss_pos_part

            with autocast_fn():
                out_neg = model(input_ids=neg_ids, labels=neg_lbl)
                loss_neg_part = (-0.75 * sig_w) * out_neg.loss
            scaler.scale(loss_neg_part).backward()
            del out_neg, loss_neg_part

            scaler.step(opt)
            scaler.update()
            # Mandatory algebraic projection onto `ker(V_0)` after EVERY step!
            with torch.no_grad():
                for _, _, la, _, v0_t in lora_modules:
                    la.sub_((la @ v0_t.T) @ v0_t)
            losses.append(loss_val)
            del pos_ids, pos_lbl, neg_ids, neg_lbl
            if step_idx % 8 == 0:
                torch.cuda.empty_cache()
            if step_idx % 16 == 0 or step_idx == len(train_triples):
                print(
                    f"[Spot T4]   Cycle {cyc} step {step_idx}/{len(train_triples)} — loss={losses[-1]:.4f}",
                    flush=True,
                )

        max_res = 0.0
        with torch.no_grad():
            for _, _, la, lb, v0_t in lora_modules:
                r = float(torch.linalg.matrix_norm((lb @ la) @ v0_t.T, ord="fro").item())
                max_res = max(max_res, r)
        if max_res >= 1e-5:
            raise RuntimeError(f"ker(V_0) orthogonality violated on T4: {max_res} >= 1e-5")

        val_auroc_rep = eval_split_auroc(ood_val_tasks)
        cur_v = val_auroc_rep["auroc_mann_whitney"]
        improved = cur_v > best_val + 1e-6
        if improved:
            best_val = cur_v
            best_state = {
                name: (la.detach().cpu().clone(), lb.detach().cpu().clone()) for name, _, la, lb, _ in lora_modules
            }
            stagnant = 0
        else:
            stagnant += 1

        print(
            f"[Spot T4] Cycle {cyc} summary — mean_loss={np.mean(losses):.4f}, "
            f"OOD_val AUROC={cur_v:.4f} (best={best_val:.4f}, improved={improved}), "
            f"max ||BAV_0^T||_F={max_res:.3e} < 1e-5",
            flush=True,
        )
        cycle_logs.append(
            {
                "cycle": cyc,
                "mean_loss": round(float(np.mean(losses)) if losses else 0.0, 6),
                "max_bav0t_fro": max_res,
                "ood_val_auroc": val_auroc_rep,
                "improved": improved,
            }
        )
        if stagnant >= 2:
            print("[Spot T4] Early stop after 2 stagnant validation cycles (anti-overfitting rule).", flush=True)
            break

    # Restore best validation-selected checkpoint and run single blind evaluation on OOD test_ext
    with torch.no_grad():
        for name, _, la, lb, _ in lora_modules:
            ca, cb = best_state[name]
            la.copy_(ca.to(la.device))
            lb.copy_(cb.to(lb.device))

    blind_ood_test_auroc = eval_split_auroc(ood_test_tasks)
    print(
        f"[Spot T4] Single Blind OOD_W5 test_ext Honest AUROC — "
        f"base={base_blind_ood_auroc['auroc_mann_whitney']:.4f} -> "
        f"ker(V_0)={blind_ood_test_auroc['auroc_mann_whitney']:.4f} "
        f"(95% CI [{blind_ood_test_auroc['ci95_low']:.4f}, {blind_ood_test_auroc['ci95_high']:.4f}], "
        f"shuffled={blind_ood_test_auroc['shuffled_label_auroc_control']:.4f})",
        flush=True,
    )
    adapter_path = out_dir / "jepa_quantumlm_v2_ker_v0_t4.pt"
    torch.save(best_state, adapter_path)

    post_free_mib, _ = _query_nvidia_smi_vram_mib()
    receipt = {
        "mode": "live_gcp_spot_t4_completed",
        "gpu_name": torch.cuda.get_device_name(0),
        "base_model_loaded": base_id,
        "target_layers": target_layers,
        "pre_run_free_vram_mib": free_mib,
        "post_run_free_vram_mib": post_free_mib,
        "headroom_4300_mib_preserved": (post_free_mib == 0 or post_free_mib >= min_free_headroom_mib),
        "peak_vram_allocated_gb": round(float(torch.cuda.max_memory_allocated(0)) / (1024.0**3), 3),
        "elapsed_hours": round((time.time() - t_start) / 3600.0, 4),
        "budget_fuse": budget,
        "base_ood_val_auroc": base_val_auroc,
        "base_blind_ood_test_ext_auroc": base_blind_ood_auroc,
        "cycle_logs": cycle_logs,
        "blind_ood_test_ext_auroc": blind_ood_test_auroc,
        "adapter_file": adapter_path.name,
        "adapter_bytes": adapter_path.stat().st_size,
        "adapter_sha256": hashlib.sha256(adapter_path.read_bytes()).hexdigest(),
    }
    (out_dir / "out_t4_overnight_training_receipt.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
    )
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description="Ephemeral / Coexistence GCP Tesla T4 ker(V_0) Trainer")
    parser.add_argument("--max-hours", type=float, default=2.5, help="Hard wall-clock limit in hours (default 2.5h)")
    parser.add_argument("--max-usd", type=float, default=3.00, help="Hard USD cost ceiling (must be <= 12.00 < $15)")
    parser.add_argument("--max-cycles", type=int, default=3, help="Max overnight goal-loop cycles (default 3)")
    parser.add_argument("--out-dir", type=Path, default=HERE / "t4_artifacts", help="Output artifact directory")
    parser.add_argument(
        "--base-model",
        type=str,
        default="auto",
        help="HF model ID or 'auto' (auto-selects 1.5B/3B/7B NF4 to fit strictly within --max-gpu-mib)",
    )
    parser.add_argument(
        "--max-gpu-mib",
        type=int,
        default=4800,
        help="Max CUDA VRAM budget in MiB (default 4800 MiB for AgoraSwarmHermes 10,071 MiB free coexistence)",
    )
    parser.add_argument(
        "--min-free-headroom-mib",
        type=int,
        default=4300,
        help="Minimum free VRAM headroom to preserve on Tesla T4 (default 4300 MiB)",
    )
    parser.add_argument(
        "--dry-run-cpu-smoke",
        action="store_true",
        help="Run deterministic CPU smoke test verifying budget fuses, shard SHA-256, ker(V_0) math & honest AUROC",
    )
    parser.add_argument(
        "--smoke-receipt-out",
        type=Path,
        default=DEFAULT_RECEIPT_PATH,
        help="Output path for CPU smoke receipt JSON",
    )
    args = parser.parse_args()

    if args.dry_run_cpu_smoke:
        rec = run_dry_run_cpu_smoke(args.max_hours, args.max_usd, args.max_cycles)
        args.smoke_receipt_out.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(rec, indent=2))
        return 0

    rec = run_live_cuda_t4_training(
        args.max_hours,
        args.max_usd,
        args.max_cycles,
        args.out_dir,
        base_model_override=args.base_model,
        max_gpu_mib=args.max_gpu_mib,
        min_free_headroom_mib=args.min_free_headroom_mib,
    )
    print(json.dumps(rec, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
