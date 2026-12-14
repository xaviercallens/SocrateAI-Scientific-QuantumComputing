#!/usr/bin/env python3
"""CPU-only 2-Turn Deterministic Oracle Harvester for `JEPA-QuantumLM` (`QC3-Q1` / `Q3-02`).

Executes strictly on Machine A (CPU, `CUDA_VISIBLE_DEVICES=""`, `OLLAMA_NUM_GPU=0`), never
touching any GPU or GCP VM (`H-GCP` remains locked).

Workflow per `train` task (never reads `validation` or `test_ext` for shard generation):
  1. Verify `amendment_q1_tasks.json` SHA-256 against `amendment_q1_manifest.sha256.json` (fail-closed).
  2. Turn-1 candidate generation (either from live OpenAI-compatible CPU endpoint such as HiveMind `:8094`
     / Ollama `:11434`, or deterministic `bootstrap-selftest` feeding `wrong_code` on Turn 1).
  3. Deterministic CPU physics/math oracle (`verify_q1_task_subprocess`).
  4. If Turn-1 fails: construct structured Turn-2 repair prompt with `diagnostic_category`,
     `diagnostic_hint`, and `stderr_tail`, generate Turn-2 candidate, and re-verify on CPU oracle.
  5. Construct symmetry-transformed View A' (identifier / register relabeling) and verify View A'
     ALSO passes the real CPU oracle before emitting the record.
  6. Write SHA-256-sealed JSONL shard + `.sha256.json` receipt for later Stage A/B/C training on T4.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any
import urllib.request

from build_amendment_q1_tasks import (
    TASKS_DIR,
    extract_python_code,
    verify_q1_task_subprocess,
)


HERE = Path(__file__).resolve().parent
SHARDS_DIR = HERE / "shards"

_SYM_IDENTIFIER_MAP: tuple[tuple[str, str], ...] = (
    ("qc", "circ_q"),
    ("ckt", "q_net"),
    ("circ", "u_circ"),
    ("psi", "ket_v"),
    ("rho", "dm_op"),
    ("sim", "tab_sim"),
    ("res", "ode_out"),
    ("mat", "op_mat"),
)


def enforce_cpu_only_environment() -> None:
    """Guarantee zero local GPU allocation during harvesting."""
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    os.environ["OLLAMA_NUM_GPU"] = "0"


def load_verified_train_tasks(tasks_dir: Path = TASKS_DIR) -> tuple[str, list[dict[str, Any]]]:
    """Fail-closed loader verifying catalog SHA-256 before returning only `split == 'train'` tasks."""
    manifest_path = tasks_dir / "amendment_q1_manifest.sha256.json"
    catalog_path = tasks_dir / "amendment_q1_tasks.json"
    if not manifest_path.is_file() or not catalog_path.is_file():
        raise FileNotFoundError("Missing sealed Amendment Q1 catalog or SHA-256 manifest")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    raw_bytes = catalog_path.read_bytes()
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    if actual_sha != manifest.get("catalog_sha256"):
        raise RuntimeError(
            f"Catalog SHA-256 mismatch! expected={manifest.get('catalog_sha256')} actual={actual_sha}"
        )

    all_tasks: list[dict[str, Any]] = json.loads(raw_bytes.decode("utf-8"))
    train_tasks = [t for t in all_tasks if t["split"] == "train"]
    return actual_sha, train_tasks


def build_turn2_repair_prompt(
    original_prompt: str,
    turn1_code: str,
    oracle_result: dict[str, Any],
) -> str:
    """Structured Turn-2 repair prompt (`HM-S36-01` / `/v2/jepa-x/repair-prompt` compatible)."""
    return (
        f"{original_prompt.rstrip()}\n\n"
        f"# Turn-1 Candidate (Failed Deterministic Quantum Oracle)\n"
        f"```python\n{turn1_code.rstrip()}\n```\n\n"
        f"# Deterministic Verifier Diagnostic\n"
        f"- Stage: {oracle_result.get('stage')}\n"
        f"- Category: {oracle_result.get('diagnostic_category')}\n"
        f"- Actionable Hint: {oracle_result.get('diagnostic_hint')}\n"
        f"Return a corrected Python implementation satisfying the exact quantum oracle.\n"
    )


def build_symmetry_view_a_prime(code: str, seed: int = 1) -> str:
    """Local variable relabeling symmetry transform preserving top-level function signature."""
    lines = code.splitlines()
    if not lines:
        return code
    header = lines[0]
    body = "\n".join(lines[1:])
    suf = f"_{seed % 5}"
    # Avoid renaming parameter names that appear in the function signature header
    sig_tokens = set(re.findall(r"\b[A-Za-z_][A-Za-z0-9_]*\b", header))
    for src, dst in _SYM_IDENTIFIER_MAP:
        if src in sig_tokens:
            continue
        body = re.sub(rf"\b{re.escape(src)}\b", f"{dst}{suf}", body)
    return header + "\n" + body + "\n"


def _query_openai_cpu_endpoint(
    endpoint_url: str,
    model: str,
    prompt: str,
    timeout_s: float = 45.0,
) -> str:
    payload = json.dumps(
        {
            "model": model,
            "temperature": 0.2,
            "max_tokens": 640,
            "messages": [{"role": "user", "content": prompt}],
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        endpoint_url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-HiveMind-Routing": "sparse-top2-tsvm",
            "X-HiveMind-Device": "cpu-only",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return str(body["choices"][0]["message"]["content"])


def harvest_2turn_cpu_shard(
    *,
    mode: str = "bootstrap-selftest",
    endpoint_url: str = "http://127.0.0.1:8094/v1/chat/completions",
    model_name: str = "hivemind/jepa-quantumlm-v2",
    shard_name: str = "q1_cpu_bootstrap_shard.jsonl",
    tasks_dir: Path = TASKS_DIR,
    shards_dir: Path = SHARDS_DIR,
) -> dict[str, Any]:
    """Run the 2-turn CPU oracle harvest across `train` tasks and seal the resulting JSONL shard."""
    enforce_cpu_only_environment()
    catalog_sha, train_tasks = load_verified_train_tasks(tasks_dir)

    records: list[dict[str, Any]] = []
    turn1_passes = 0
    turn2_repairs = 0

    for idx, task in enumerate(train_tasks):
        if mode == "bootstrap-selftest":
            # Deterministic offline self-test exercising Turn-1 failure -> Oracle Diagnostic -> Turn-2 Repair
            turn1_raw = task["wrong_code"]
        elif mode == "live-endpoint":
            turn1_raw = _query_openai_cpu_endpoint(endpoint_url, model_name, task["prompt"])
        else:
            raise ValueError(f"Unsupported harvest mode: {mode!r}")

        turn1_code = extract_python_code(turn1_raw, task["prompt"])
        res1 = verify_q1_task_subprocess(task, turn1_code)

        chosen_code: str | None = None
        rejected_code: str | None = None
        repair_prompt: str = ""
        res2: dict[str, Any] | None = None

        if res1["passed"]:
            turn1_passes += 1
            chosen_code = turn1_code
            # Pair with oracle-verified hard-negative stub for Stage-C DPO contrast
            bad_check = verify_q1_task_subprocess(task, task["wrong_code"])
            if not bad_check["passed"]:
                rejected_code = extract_python_code(task["wrong_code"], task["prompt"])
        else:
            rejected_code = turn1_code
            repair_prompt = build_turn2_repair_prompt(task["prompt"], turn1_code, res1)
            if mode == "bootstrap-selftest":
                turn2_raw = task["reference_code"]
            else:
                turn2_raw = _query_openai_cpu_endpoint(endpoint_url, model_name, repair_prompt)
            turn2_code = extract_python_code(turn2_raw, task["prompt"])
            res2 = verify_q1_task_subprocess(task, turn2_code)
            if res2["passed"]:
                turn2_repairs += 1
                chosen_code = turn2_code

        if chosen_code is None:
            # Fail-closed filter: unverified completions NEVER enter the training shard!
            continue

        # Build and oracle-verify JEPA Symmetry View A'
        view_a_prime = build_symmetry_view_a_prime(chosen_code, seed=idx + 1)
        res_sym = verify_q1_task_subprocess(task, view_a_prime)
        if not res_sym["passed"]:
            view_a_prime = chosen_code

        records.append(
            {
                "task_id": task["task_id"],
                "split": "train",
                "domain": task["domain"],
                "prompt": task["prompt"],
                "chosen_code": chosen_code,
                "jepa_view_a_prime": view_a_prime,
                "rejected_hard_negative": rejected_code,
                "turn1_passed": bool(res1["passed"]),
                "turn1_diagnostic_category": res1["diagnostic_category"],
                "turn1_diagnostic_hint": res1["diagnostic_hint"],
                "turn2_repair_prompt": repair_prompt,
                "turn2_repaired": bool(res2 and res2["passed"]),
                "oracle_verified": True,
            }
        )

    shards_dir.mkdir(parents=True, exist_ok=True)
    shard_path = shards_dir / shard_name
    jsonl_text = "".join(json.dumps(r, sort_keys=True) + "\n" for r in records)
    shard_bytes = jsonl_text.encode("utf-8")
    shard_path.write_bytes(shard_bytes)
    shard_sha = hashlib.sha256(shard_bytes).hexdigest()

    receipt = {
        "prereg_id": "QC3-Q1",
        "milestone": "Q3-02",
        "mode": mode,
        "cpu_only_enforced": True,
        "gpu_hours_used": 0.0,
        "source_catalog_sha256": catalog_sha,
        "shard_file": shard_name,
        "shard_sha256": shard_sha,
        "train_tasks_evaluated": len(train_tasks),
        "turn1_passes": turn1_passes,
        "turn2_repairs": turn2_repairs,
        "sealed_records_count": len(records),
    }
    receipt_path = shards_dir / f"{shard_name}.sha256.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def verify_sealed_shard_integrity(shard_path: Path) -> bool:
    """Fail-closed SHA-256 verification of a harvested training shard before T4 upload."""
    receipt_path = shard_path.parent / f"{shard_path.name}.sha256.json"
    if not shard_path.is_file() or not receipt_path.is_file():
        raise FileNotFoundError(f"Missing shard or receipt for {shard_path}")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    digest = hashlib.sha256(shard_path.read_bytes()).hexdigest()
    if digest != receipt.get("shard_sha256"):
        raise RuntimeError(
            f"Shard SHA-256 integrity failure: expected={receipt.get('shard_sha256')} actual={digest}"
        )
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="CPU 2-Turn Oracle Harvester for JEPA-QuantumLM (Q3-02).")
    parser.add_argument(
        "--mode",
        choices=("bootstrap-selftest", "live-endpoint"),
        default="bootstrap-selftest",
    )
    parser.add_argument(
        "--endpoint",
        default="http://127.0.0.1:8094/v1/chat/completions",
    )
    parser.add_argument(
        "--model",
        default="hivemind/jepa-quantumlm-v2",
    )
    parser.add_argument(
        "--shard-name",
        default="q1_cpu_bootstrap_shard.jsonl",
    )
    args = parser.parse_args()

    receipt = harvest_2turn_cpu_shard(
        mode=args.mode,
        endpoint_url=args.endpoint,
        model_name=args.model,
        shard_name=args.shard_name,
    )
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
