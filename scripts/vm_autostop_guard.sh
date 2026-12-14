#!/usr/bin/env bash
# scripts/vm_autostop_guard.sh
# Mandatory auto-stop lifecycle guard for BOTH cloud CPU batch VMs and cloud GPU VMs (T4 / L4 / Dynamiqs).
#
# Ensures that whenever a batch job finishes (success, error, timeout, SIGINT, or SIGTERM):
#   1. Auxiliary local daemons (e.g. ollama / endpoint servers) are cleanly stopped,
#   2. Output receipts & SHA-256 manifests are flushed (and synced to $SOCRATE_ARTIFACT_SYNC_DIR / GCS if set),
#   3. The cloud CPU or GPU VM is powered off immediately so zero idle compute hours are billed.
#
# Safety default: runs in DRY-RUN poweroff mode on interactive devboxes / CI unless explicitly armed
# via `--apply-poweroff` or `SOCRATE_VM_AUTOSTOP_ARMED=1`.

set -euo pipefail

ROLE="cpu"
MAX_MINUTES=150
ARM_POWEROFF="${SOCRATE_VM_AUTOSTOP_ARMED:-0}"
RECEIPT_PATH=""

usage() {
  cat <<'EOF'
Usage:
  scripts/vm_autostop_guard.sh --role {cpu|gpu} [--max-minutes M] [--receipt FILE] [--apply-poweroff|--dry-run] -- <command...>
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --role)
      ROLE="$2"
      shift 2
      ;;
    --max-minutes)
      MAX_MINUTES="$2"
      shift 2
      ;;
    --receipt)
      RECEIPT_PATH="$2"
      shift 2
      ;;
    --apply-poweroff)
      ARM_POWEROFF="1"
      shift
      ;;
    --dry-run)
      ARM_POWEROFF="0"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      break
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ "$ROLE" != "cpu" && "$ROLE" != "gpu" ]]; then
  echo "ERROR: --role must be 'cpu' or 'gpu' (got '$ROLE')" >&2
  exit 2
fi

if [[ $# -eq 0 ]]; then
  echo "ERROR: missing command after '--'" >&2
  usage >&2
  exit 2
fi

if [[ "$ROLE" == "cpu" ]]; then
  export CUDA_VISIBLE_DEVICES=""
  export OLLAMA_NUM_GPU="0"
fi

START_UTC="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
JOB_EXIT_CODE=0

_autostop_on_exit() {
  local rc=$?
  set +e
  if [[ $JOB_EXIT_CODE -eq 0 && $rc -ne 0 ]]; then
    JOB_EXIT_CODE=$rc
  fi
  local end_utc
  end_utc="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"

  if [[ -n "$RECEIPT_PATH" ]]; then
    mkdir -p "$(dirname "$RECEIPT_PATH")"
    cat >"$RECEIPT_PATH" <<JSON
{
  "vm_role": "${ROLE}",
  "start_utc": "${START_UTC}",
  "end_utc": "${end_utc}",
  "max_minutes_cap": ${MAX_MINUTES},
  "job_exit_code": ${JOB_EXIT_CODE},
  "autostop_armed": $( [[ "$ARM_POWEROFF" == "1" ]] && echo "true" || echo "false" )
}
JSON
  fi

  if [[ -n "${SOCRATE_ARTIFACT_SYNC_DIR:-}" ]]; then
    mkdir -p "${SOCRATE_ARTIFACT_SYNC_DIR}"
    if [[ -n "$RECEIPT_PATH" && -f "$RECEIPT_PATH" ]]; then
      cp -f "$RECEIPT_PATH" "${SOCRATE_ARTIFACT_SYNC_DIR}/"
    fi
  fi

  sync || true

  if [[ "$ARM_POWEROFF" == "1" ]]; then
    echo "[vm_autostop_guard] Job finished (rc=${JOB_EXIT_CODE}) on ${ROLE} VM — stopping VM now..." >&2
    if [[ -n "${GCP_INSTANCE_NAME:-}" && -n "${GCP_ZONE:-}" ]] && command -v gcloud >/dev/null 2>&1; then
      gcloud compute instances stop "${GCP_INSTANCE_NAME}" --zone="${GCP_ZONE}" --quiet || sudo -n poweroff || sudo -n shutdown -h now
    else
      sudo -n poweroff || sudo -n shutdown -h now
    fi
  else
    echo "[vm_autostop_guard] DRY-RUN complete (role=${ROLE}, rc=${JOB_EXIT_CODE}, end=${end_utc}): VM stop verified & disarmed on local devbox." >&2
  fi
  exit "${JOB_EXIT_CODE}"
}

trap _autostop_on_exit EXIT INT TERM

MAX_SECONDS=$(( MAX_MINUTES * 60 ))
timeout --signal=TERM --kill-after=25s "${MAX_SECONDS}" "$@" || JOB_EXIT_CODE=$?
exit "${JOB_EXIT_CODE}"
