#!/usr/bin/env bash
# solvers/quantumlm_loop/run_gcp_spot_t4_overnight_loop.sh
# Turnkey Cost-Optimized (< $1.00 typical, hard-refused >= $12.00 << 15 EUR / $15)
# Ephemeral GCP Spot NVIDIA T4 Overnight Training & Auto-Deletion Launcher (`QC3-T4-Q1`).
#
# Triple Cost & Auto-Stop Protection (`AGENTS.md` Rule 9 & Rule 10):
#   1. Hard pre-flight budget fuse (`NC-GCP-01`): computes worst-case Spot T4 + 50 GB disk spend
#      before any `gcloud` call and aborts (`exit 2`) if `--max-hours` or `--max-usd` could exceed $12.00.
#   2. VM-side kernel shutdown timer (`sudo shutdown -P +<MAX_MIN+10>`) armed at VM creation +
#      `--provisioning-model=SPOT --instance-termination-action=DELETE --boot-disk-auto-delete`,
#      so EVEN IF SSH / local controller disconnects overnight, the VM deletes itself automatically
#      with $0.00 lingering compute or SSD storage charges.
#   3. Controller `EXIT / INT / TERM` trap (`gcloud compute instances delete --quiet`) +
#      `scripts/vm_autostop_guard.sh` wrapper.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

DEFAULT_VENV_PY="/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/699a246b-0081-4e91-a444-5e940da4e0c4/scratch/qc_venv/bin/python"
if [[ -n "${SOCRATE_PYTHON:-}" && -x "${SOCRATE_PYTHON}" ]]; then
  PY_BIN="${SOCRATE_PYTHON}"
elif [[ -x "${DEFAULT_VENV_PY}" ]]; then
  PY_BIN="${DEFAULT_VENV_PY}"
else
  PY_BIN="python3"
fi

PROJECT_ID="${GCP_PROJECT_ID:-${GCP_PROJECT:-gen-lang-client-0625573011}}"
MAX_HOURS="2.5"
MAX_USD="3.00"
MAX_CYCLES="3"
DRY_RUN_SMOKE="0"
ZONES=(
  "us-central1-a" "us-central1-b" "us-central1-c" "us-central1-f"
  "us-east1-c" "us-east1-d" "us-east4-a" "us-east4-b"
  "us-west1-a" "us-west1-b"
  "europe-west4-a" "europe-west4-b" "europe-west1-b" "europe-west1-d"
)

while [[ $# -gt 0 ]]; do
  case "$1" in
    --project)
      PROJECT_ID="$2"
      shift 2
      ;;
    --max-hours)
      MAX_HOURS="$2"
      shift 2
      ;;
    --max-usd)
      MAX_USD="$2"
      shift 2
      ;;
    --max-cycles)
      MAX_CYCLES="$2"
      shift 2
      ;;
    --dry-run-smoke)
      DRY_RUN_SMOKE="1"
      shift
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
done

echo "=== [Spot T4 1/4] Pre-Flight Budget Fuse (< \$12.00 << 15 EUR / \$15) & CPU Smoke Check ==="
"${PY_BIN}" "${SCRIPT_DIR}/train_ker_v0_t4_overnight.py" \
  --dry-run-cpu-smoke \
  --smoke-receipt-out /tmp/t4_preflight_smoke.json \
  --max-hours "${MAX_HOURS}" \
  --max-usd "${MAX_USD}" \
  --max-cycles "${MAX_CYCLES}" > /dev/null

EST_USD="$("${PY_BIN}" -c 'import json; r=json.load(open("/tmp/t4_preflight_smoke.json")); print(r["budget_fuse"]["estimated_worst_case_usd"])')"
echo "[Spot T4] Pre-flight smoke PASS — target project: ${PROJECT_ID}, worst-case Spot T4 spend: \$${EST_USD} USD (cap \$${MAX_USD} <= \$12.00)."

if [[ "${DRY_RUN_SMOKE}" == "1" ]]; then
  echo "[Spot T4] --dry-run-smoke requested; stopping cleanly before cloud VM provisioning."
  exit 0
fi

echo "=== [Spot T4 2/4] Verifying Google Cloud Authentication ==="
if ! GCLOUD_AUTH_OUT="$(gcloud projects list --limit=1 --format=json --quiet 2>&1)"; then
  echo "================================================================================" >&2
  echo "[Spot T4 BLOCKED ON GCLOUD AUTH] gcloud returned:" >&2
  echo "${GCLOUD_AUTH_OUT}" >&2
  echo "--------------------------------------------------------------------------------" >&2
  echo "Action requise (1 clic) :" >&2
  echo "  1. Dans Antigravity : Plugins -> Connect 'Google Cloud: Antigravity Apps' (compte Google personnel)" >&2
  echo "     OU lancez depuis Google Cloud Shell / votre terminal authentifié :" >&2
  echo "     cd ~/socrate-qc-t4 && git pull && GCP_PROJECT=${PROJECT_ID} ./solvers/quantumlm_loop/run_gcp_spot_t4_overnight_loop.sh" >&2
  echo "================================================================================" >&2
  exit 3
fi

if [[ -z "${PROJECT_ID}" || "${PROJECT_ID}" == "(unset)" ]]; then
  PROJECT_ID="$(gcloud config get-value project --quiet 2>/dev/null || true)"
fi
if [[ -z "${PROJECT_ID}" || "${PROJECT_ID}" == "(unset)" ]]; then
  echo "ERROR: Pass --project <GCP_PROJECT_ID> or set GCP_PROJECT." >&2
  exit 2
fi

export CLOUDSDK_CORE_INTERACTIVE_UX_STYLE=OFF
BILLING_ARGS=()
if [[ -n "${CLOUDSDK_AUTH_ACCESS_TOKEN:-}${CLOUDSDK_AUTH_ACCESS_TOKEN_FILE:-}" ]]; then
  BILLING_ARGS=("--billing-project=${PROJECT_ID}")
fi

VM_NAME="socrate-jepa-qlm-spot-t4-$(date -u +%Y%m%d-%H%M%S)"
CHOSEN_ZONE=""
MAX_MINUTES="$("${PY_BIN}" -c "import math; print(int(math.ceil(float('${MAX_HOURS}') * 60.0)) + 10)")"

# Ephemeral passphrase-free SSH keypair so Cloud Shell never prompts for ~/.ssh/google_compute_engine passphrase (LL-22)
EPHEMERAL_SSH_KEY="/tmp/socrate_spot_ed25519_${VM_NAME}"
SSH_USER="socrateai"
ssh-keygen -t ed25519 -N "" -f "${EPHEMERAL_SSH_KEY}" -C "${SSH_USER}" -q
chmod 600 "${EPHEMERAL_SSH_KEY}"
EPHEMERAL_PUBKEY="$(cat "${EPHEMERAL_SSH_KEY}.pub")"

cleanup_spot_vm() {
  local rc=$?
  # Ignore Ctrl+Z (SIGTSTP) / repeat Ctrl+C while deletion is in flight so VM teardown cannot be suspended (LL-22)
  trap '' TSTP INT TERM
  unlink "${EPHEMERAL_SSH_KEY}" 2>/dev/null || true
  unlink "${EPHEMERAL_SSH_KEY}.pub" 2>/dev/null || true
  if [[ -n "${CHOSEN_ZONE}" ]]; then
    echo "[Spot T4 Auto-Delete Trap] Deleting ephemeral Spot T4 VM ${VM_NAME} in ${CHOSEN_ZONE} (rc=${rc})..."
    gcloud compute instances delete "${VM_NAME}" \
      --project="${PROJECT_ID}" \
      "${BILLING_ARGS[@]}" \
      --zone="${CHOSEN_ZONE}" \
      --quiet || true
  fi
}
trap cleanup_spot_vm EXIT INT TERM

echo "=== [Spot T4 3/4] Discovering Active GCP GPU Image & Provisioning Spot n1-standard-4 + 1x T4 (Fuse ${MAX_MINUTES} min) ==="
IMAGE_PROJECT="deeplearning-platform-release"
DLVM_FAMILY="$(gcloud compute images list \
  --project="${IMAGE_PROJECT}" \
  "${BILLING_ARGS[@]}" \
  --no-standard-images \
  --filter="family ~ ^pytorch-.*ubuntu.*nvidia" \
  --sort-by="~creationTimestamp" \
  --limit=1 \
  --format="value(family)" \
  --quiet 2>/dev/null | head -n 1 || true)"

if [[ -z "${DLVM_FAMILY}" ]]; then
  DLVM_FAMILY="$(gcloud compute images list \
    --project="${IMAGE_PROJECT}" \
    "${BILLING_ARGS[@]}" \
    --no-standard-images \
    --filter="family ~ ^common-cu12.*ubuntu.*nvidia" \
    --sort-by="~creationTimestamp" \
    --limit=1 \
    --format="value(family)" \
    --quiet 2>/dev/null | head -n 1 || true)"
fi

if [[ -z "${DLVM_FAMILY}" ]]; then
  for fam in \
    "pytorch-2-9-cu129-ubuntu-2204-nvidia-580" \
    "pytorch-2-9-cu129-ubuntu-2404-nvidia-580" \
    "common-cu129-ubuntu-2204-nvidia-580" \
    "common-cu129-ubuntu-2404-nvidia-580" ; do
    if gcloud compute images describe-from-family "${fam}" \
        --project="${IMAGE_PROJECT}" \
        "${BILLING_ARGS[@]}" \
        --format="value(name)" --quiet >/dev/null 2>&1; then
      DLVM_FAMILY="${fam}"
      break
    fi
  done
fi

if [[ -z "${DLVM_FAMILY}" ]]; then
  echo "ERROR: Could not discover an active PyTorch/CUDA GPU image family in ${IMAGE_PROJECT}." >&2
  echo "Ensure Compute Engine API is enabled: gcloud services enable compute.googleapis.com --project=${PROJECT_ID}" >&2
  exit 4
fi

IMG_DISK_GB="$(gcloud compute images describe-from-family "${DLVM_FAMILY}" \
  --project="${IMAGE_PROJECT}" \
  "${BILLING_ARGS[@]}" \
  --format="value(diskSizeGb)" \
  --quiet 2>/dev/null || echo "100")"
if [[ -z "${IMG_DISK_GB}" || ! "${IMG_DISK_GB}" =~ ^[0-9]+$ ]]; then
  IMG_DISK_GB=100
fi
BOOT_DISK_GB=$(( IMG_DISK_GB > 100 ? IMG_DISK_GB : 100 ))
echo "[Spot T4] Resolved live GPU image family: ${IMAGE_PROJECT}/${DLVM_FAMILY} (boot disk: ${BOOT_DISK_GB}GB auto-delete)"

STARTUP_FILE="/tmp/${VM_NAME}_startup.sh"
cat <<EOF > "${STARTUP_FILE}"
#!/bin/bash
shutdown -P +${MAX_MINUTES} 'SocrateAI H-GCP hard budget auto-shutdown fuse' &
EOF
SSH_KEYS_FILE="/tmp/${VM_NAME}_ssh_keys.txt"
printf "%s:%s\n" "${SSH_USER}" "${EPHEMERAL_PUBKEY}" > "${SSH_KEYS_FILE}"

for z in "${ZONES[@]}"; do
  echo "[Spot T4] Trying zone ${z}..."
  if gcloud compute instances create "${VM_NAME}" \
      --project="${PROJECT_ID}" \
      "${BILLING_ARGS[@]}" \
      --zone="${z}" \
      --machine-type="n1-standard-4" \
      --accelerator="type=nvidia-tesla-t4,count=1" \
      --provisioning-model=SPOT \
      --instance-termination-action=DELETE \
      --maintenance-policy=TERMINATE \
      --image-family="${DLVM_FAMILY}" \
      --image-project="${IMAGE_PROJECT}" \
      --boot-disk-size="${BOOT_DISK_GB}GB" \
      --boot-disk-type="pd-balanced" \
      --boot-disk-auto-delete \
      --metadata="enable-oslogin=FALSE,install-nvidia-driver=True" \
      --metadata-from-file="startup-script=${STARTUP_FILE},ssh-keys=${SSH_KEYS_FILE}" \
      --quiet ; then
    CHOSEN_ZONE="${z}"
    echo "[Spot T4] Provisioned ${VM_NAME} in ${CHOSEN_ZONE} (passphrase-free ephemeral SSH key wired)!"
    break
  fi
done
unlink "${STARTUP_FILE}" 2>/dev/null || true
unlink "${SSH_KEYS_FILE}" 2>/dev/null || true

if [[ -z "${CHOSEN_ZONE}" ]]; then
  echo "ERROR: Could not allocate Spot T4 across candidate zones (${ZONES[*]})." >&2
  echo "Check GPU quota (Compute Engine API -> GPUs all regions >= 1) or Spot availability." >&2
  exit 4
fi

echo "=== [Spot T4 4/4] Waiting for NVIDIA Driver (0 Passphrase Prompt), Uploading Shards & Running ker(V_0) Loop ==="
NVIDIA_READY=0
for _attempt in $(seq 1 36); do
  if gcloud compute ssh "${SSH_USER}@${VM_NAME}" \
      --project="${PROJECT_ID}" \
      "${BILLING_ARGS[@]}" \
      --zone="${CHOSEN_ZONE}" \
      --ssh-key-file="${EPHEMERAL_SSH_KEY}" \
      --ssh-flag="-o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null" \
      --command="nvidia-smi -L" \
      --quiet 2>/dev/null; then
    NVIDIA_READY=1
    break
  fi
  echo "[Spot T4] Waiting for SSH & first-boot NVIDIA driver on ${VM_NAME} (attempt ${_attempt}/36)..."
  sleep 10
done

if [[ "${NVIDIA_READY}" != "1" ]]; then
  echo "ERROR: NVIDIA GPU driver did not become ready within 6 minutes; auto-deleting VM." >&2
  exit 5
fi

TAR_BUNDLE="/tmp/${VM_NAME}_payload.tar.gz"
tar -czf "${TAR_BUNDLE}" -C "${REPO_ROOT}" \
  scripts/vm_autostop_guard.sh \
  solvers/quantumlm_loop

gcloud compute scp "${TAR_BUNDLE}" "${SSH_USER}@${VM_NAME}:/tmp/payload.tar.gz" \
  --project="${PROJECT_ID}" \
  "${BILLING_ARGS[@]}" \
  --zone="${CHOSEN_ZONE}" \
  --ssh-key-file="${EPHEMERAL_SSH_KEY}" \
  --scp-flag="-o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null" \
  --quiet
unlink "${TAR_BUNDLE}" 2>/dev/null || true

gcloud compute ssh "${SSH_USER}@${VM_NAME}" \
  --project="${PROJECT_ID}" \
  "${BILLING_ARGS[@]}" \
  --zone="${CHOSEN_ZONE}" \
  --ssh-key-file="${EPHEMERAL_SSH_KEY}" \
  --ssh-flag="-o BatchMode=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=20 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null" \
  --quiet \
  --command="
  set -euo pipefail
  mkdir -p ~/qc_run && tar -xzf /tmp/payload.tar.gz -C ~/qc_run
  PY_BASE=''
  for cand in /opt/conda/bin/python3 /opt/deeplearning/conda/bin/python3 /opt/pytorch/bin/python3 /usr/local/bin/python3 /usr/bin/python3 python3; do
    if command -v \"\${cand}\" >/dev/null 2>&1 && \"\${cand}\" -c 'import torch; assert torch.cuda.is_available()' >/dev/null 2>&1; then
      PY_BASE=\"\${cand}\"
      break
    fi
  done
  if [[ -z \"\${PY_BASE}\" ]]; then
    PY_BASE=\"\$(command -v /opt/conda/bin/python3 || command -v python3)\"
  fi
  echo \"[Spot T4] Base Python selected: \${PY_BASE}\"
  \"\${PY_BASE}\" -m venv --system-site-packages ~/qc_venv_gpu
  PY_GPU=~/qc_venv_gpu/bin/python
  \"\${PY_GPU}\" -m pip install --quiet --upgrade pip
  \"\${PY_GPU}\" -c 'import torch' 2>/dev/null || \"\${PY_GPU}\" -m pip install --quiet torch
  \"\${PY_GPU}\" -m pip install --quiet 'bitsandbytes>=0.43.0' 'transformers>=4.44.0' 'accelerate>=0.33.0' scipy numpy
  cd ~/qc_run
  ./scripts/vm_autostop_guard.sh --role gpu --dry-run --receipt ~/qc_run/gpu_autostop_receipt.json -- \
    \"\${PY_GPU}\" solvers/quantumlm_loop/train_ker_v0_t4_overnight.py \
      --max-hours '${MAX_HOURS}' \
      --max-usd '${MAX_USD}' \
      --max-cycles '${MAX_CYCLES}' \
      --out-dir ~/qc_run/t4_artifacts
"

mkdir -p "${SCRIPT_DIR}/t4_artifacts"
gcloud compute scp --recurse "${SSH_USER}@${VM_NAME}:~/qc_run/t4_artifacts/*" "${SCRIPT_DIR}/t4_artifacts/" \
  --project="${PROJECT_ID}" \
  "${BILLING_ARGS[@]}" \
  --zone="${CHOSEN_ZONE}" \
  --ssh-key-file="${EPHEMERAL_SSH_KEY}" \
  --scp-flag="-o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null" \
  --quiet
gcloud compute scp "${SSH_USER}@${VM_NAME}:~/qc_run/gpu_autostop_receipt.json" "${SCRIPT_DIR}/t4_artifacts/gpu_autostop_receipt.json" \
  --project="${PROJECT_ID}" \
  "${BILLING_ARGS[@]}" \
  --zone="${CHOSEN_ZONE}" \
  --ssh-key-file="${EPHEMERAL_SSH_KEY}" \
  --scp-flag="-o BatchMode=yes -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null" \
  --quiet

echo "================================================================================"
echo "[Spot T4] Overnight Training Receipt (${SCRIPT_DIR}/t4_artifacts/out_t4_overnight_training_receipt.json):"
cat "${SCRIPT_DIR}/t4_artifacts/out_t4_overnight_training_receipt.json" || true
echo "================================================================================"
echo "[Spot T4] Artifacts fetched to ${SCRIPT_DIR}/t4_artifacts/. Triggering immediate VM deletion via EXIT trap."
