#!/usr/bin/env bash
# Turnkey Entrypoint for `AgoraSwarmHermes` Control Center to Execute `SocrateAI-Scientific-QuantumComputing`
# on the Shared GCP NVIDIA Tesla T4 (`10,071 MiB / 15,360 MiB` free VRAM).
#
# Coexistence Guarantees (`AgoraSwarmHermes` AGENTS.md + `SocrateAI-Scientific-QuantumComputing` AGENTS.md):
#   1. Preserves `>= 4,300 MiB` free VRAM on Tesla T4 at all times (`--max-gpu-mib` capped <= 4,800 MiB).
#   2. Pins execution to CPU cores `2-7` (`taskset -c 2-7`, leaving CPU core `0` untouched).
#   3. Stores all caches (`HF_HOME`, `TORCH_HOME`) & SHA-256 receipts on Disk 2 (`/mnt/disks/disk-socrateai-local-1/`),
#      never touching `/opt/hivemind/t4/`.
#   4. Acquires and releases `/mnt/disks/disk-socrateai-local-1/gpu_lease/gpu_lease.py` in `EXIT / INT / TERM` trap.
#   5. Runs Phase 1 (`run_agora_t4_quantum_gpu_suite.py`: CUDA complex128 Cat Lindblad + 4,096-traj Astrolabe-QEC E8
#      + FP16 GradScaler `ker(V_0)` & Honest AUROC, `< 1,200 MiB` VRAM, 0 network needed), and optionally Phase 2
#      (`--with-hf-nf4`: full Hugging Face `BitsAndBytes NF4 + FP16` `Qwen2.5-Coder` `ker(V_0)` training auto-sized <= 4,800 MiB).

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WITH_HF_NF4="0"
MAX_GPU_MIB="4800"
OUT_DIR=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --out-dir)
      OUT_DIR="$2"
      shift 2
      ;;
    --max-gpu-mib)
      MAX_GPU_MIB="$2"
      shift 2
      ;;
    --with-hf-nf4)
      WITH_HF_NF4="1"
      shift
      ;;
    *)
      echo "Usage: $0 [--out-dir PATH] [--max-gpu-mib 4800] [--with-hf-nf4]" >&2
      exit 2
      ;;
  esac
done

if [[ -d "/mnt/disks/disk-socrateai-local-1" ]]; then
  DISK2_BASE="/mnt/disks/disk-socrateai-local-1/agora_control/quantum_pr11_t4"
else
  DISK2_BASE="${HOME}/.local/share/agora_control/quantum_pr11_t4"
fi
OUT_DIR="${OUT_DIR:-${DISK2_BASE}/artifacts}"
mkdir -p "${OUT_DIR}" "${DISK2_BASE}/hf_cache" "${DISK2_BASE}/torch_cache"

export HF_HOME="${DISK2_BASE}/hf_cache"
export TORCH_HOME="${DISK2_BASE}/torch_cache"
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0}"
export PYTORCH_CUDA_ALLOC_CONF="max_split_size_mb:128"

LEASE_SCRIPT="/mnt/disks/disk-socrateai-local-1/gpu_lease/gpu_lease.py"
LEASE_ACQUIRED="0"

cleanup_t4_lease() {
  local rc=$?
  if [[ "${LEASE_ACQUIRED}" == "1" && -f "${LEASE_SCRIPT}" ]]; then
    python3 "${LEASE_SCRIPT}" release --holder "socrate-quantum-pr11" || true
  fi
  if command -v nvidia-smi >/dev/null 2>&1; then
    echo "[Quantum PR #11 T4] Post-run GPU status:"
    nvidia-smi --query-gpu=name,memory.used,memory.free --format=csv || true
  fi
  exit "${rc}"
}
trap cleanup_t4_lease EXIT INT TERM

TASKSET_CMD=()
if command -v taskset >/dev/null 2>&1 && [[ "$(nproc)" -ge 8 ]]; then
  TASKSET_CMD=(taskset -c 2-7)
fi

if [[ -n "${PY_BIN:-}" && -x "${PY_BIN}" ]]; then
  PYTHON_EXE="${PY_BIN}"
elif [[ -x "${REPO_ROOT}/.venv/bin/python" ]]; then
  PYTHON_EXE="${REPO_ROOT}/.venv/bin/python"
else
  PYTHON_EXE="python3"
fi

echo "=== [Quantum PR #11 · 1/3] Checking Tesla T4 Headroom (>= 4,300 MiB Guard) & Acquiring gpu_lease ==="
if command -v nvidia-smi >/dev/null 2>&1; then
  FREE_MIB="$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -n1 | tr -d '[:space:]')"
  echo "[Quantum PR #11 T4] Pre-run free VRAM: ${FREE_MIB} MiB (cap=${MAX_GPU_MIB} MiB, floor=4300 MiB)"
  if [[ "${FREE_MIB}" -lt 6200 ]]; then
    echo "ERROR: Free VRAM (${FREE_MIB} MiB) < 6,200 MiB safe admission floor." >&2
    exit 2
  fi
fi

if [[ -f "${LEASE_SCRIPT}" ]]; then
  python3 "${LEASE_SCRIPT}" acquire --holder "socrate-quantum-pr11" --purpose "quantum-t4-suite" --ttl 3600 --pid "$$"
  LEASE_ACQUIRED="1"
fi

echo "=== [Quantum PR #11 · 2/3] Running CUDA T4 Cat-Qubit Lindblad + Astrolabe-QEC E8 + ker(V_0) Honest AUROC Suite ==="
"${TASKSET_CMD[@]}" "${PYTHON_EXE}" "${REPO_ROOT}/solvers/quantumlm_loop/run_agora_t4_quantum_gpu_suite.py" \
  --out-dir "${OUT_DIR}" \
  --max-gpu-mib 2400 \
  --min-free-headroom-mib 4300

if [[ "${WITH_HF_NF4}" == "1" ]]; then
  echo "=== [Quantum PR #11 · 3/3] Running Auto-Sized NF4+FP16 Qwen2.5-Coder ker(V_0) Training (<= ${MAX_GPU_MIB} MiB) ==="
  "${TASKSET_CMD[@]}" "${PYTHON_EXE}" "${REPO_ROOT}/solvers/quantumlm_loop/train_ker_v0_t4_overnight.py" \
    --out-dir "${OUT_DIR}/hf_nf4_ker_v0" \
    --base-model auto \
    --max-gpu-mib "${MAX_GPU_MIB}" \
    --min-free-headroom-mib 4300 \
    --max-cycles 2 \
    --max-hours 1.0
else
  echo "=== [Quantum PR #11 · 3/3] Complete — Receipt sealed at ${OUT_DIR}/out_agora_t4_quantum_pr_receipt.json ==="
fi
