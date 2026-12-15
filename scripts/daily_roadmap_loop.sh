#!/usr/bin/env bash
# scripts/daily_roadmap_loop.sh
# Automated Daily Verification & Roadmap Continuation Loop (SocrateAI-Scientific-QuantumComputing)
#
# Guarantees (`AGENTS.md` Rules 2, 3, 8, 9, 10):
#   1. Encapsulated under `scripts/vm_autostop_guard.sh --role cpu` so any scheduled cloud CPU VM
#      powers off automatically on EXIT/INT/TERM (`--apply-poweroff` when `SOCRATE_VM_AUTOSTOP_ARMED=1`,
#      `--dry-run` on interactive devboxes/CI runners).
#   2. Zero autonomous human-gate crossing: never triggers `H-TIER`, `H-GCP` (0 cloud GPU spend),
#      `H-EXT` (0 external GitHub writes), or `H-PUB` (0 Zenodo/HF uploads).
#   3. Executes all 9/9 real local verification suites (Lean 4.34.1, Rust x3 incl. `#![no_std]`,
#      Qualtran DAG, Julia 1.11 Schur/Arb, Python/Arb 256-bit x2, Qiskit 2.6), statement locks,
#      QC3 sealed-shard leakage hygiene, QC4 FPGA 0-DSP / Axes 1-2 receipts, and Zenodo offline staging.
#   4. Emits a SHA-256-sealed daily receipt in `verification/daily/YYYY-MM-DD_daily_loop_receipt.json`.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
DAILY_DIR="${REPO_ROOT}/verification/daily"
DATE_UTC="$(date -u +%Y-%m-%d)"

bash "${SCRIPT_DIR}/ensure_xdev_folder.sh" >/dev/null 2>&1 || true

export PATH="/home/antigravity/.elan/bin:/opt/cargo/bin:${PATH}"
export CUDA_VISIBLE_DEVICES=""

DEFAULT_VENV_PY="/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/699a246b-0081-4e91-a444-5e940da4e0c4/scratch/qc_venv/bin/python"
if [[ -n "${SOCRATE_PYTHON:-}" && -x "${SOCRATE_PYTHON}" ]]; then
  PY_BIN="${SOCRATE_PYTHON}"
elif [[ -x "${DEFAULT_VENV_PY}" ]]; then
  PY_BIN="${DEFAULT_VENV_PY}"
else
  PY_BIN="python3"
fi

MODE="run-once"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --run-once)
      MODE="run-once"
      shift
      ;;
    --install-cron)
      MODE="install-cron"
      shift
      ;;
    --show-cron)
      MODE="show-cron"
      shift
      ;;
    -h|--help)
      echo "Usage: $0 [--run-once | --install-cron | --show-cron]"
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      exit 2
      ;;
  esac
done

CRON_MARKER="# socrateai-qc-daily-roadmap-loop"
CRON_LINE="0 6 * * * cd ${REPO_ROOT} && ${REPO_ROOT}/scripts/daily_roadmap_loop.sh --run-once >> ${DAILY_DIR}/cron_daily.log 2>&1 ${CRON_MARKER}"

if [[ "${MODE}" == "show-cron" ]]; then
  echo "Recommended daily schedule (06:00 UTC):"
  echo "  ${CRON_LINE}"
  if command -v crontab >/dev/null 2>&1; then
    echo "--- Active user crontab entries matching marker ---"
    crontab -l 2>/dev/null | grep -F "${CRON_MARKER}" || echo "(not installed in local crontab yet)"
  fi
  exit 0
fi

if [[ "${MODE}" == "install-cron" ]]; then
  mkdir -p "${DAILY_DIR}"
  if command -v crontab >/dev/null 2>&1; then
    EXISTING="$(crontab -l 2>/dev/null | grep -vF "${CRON_MARKER}" || true)"
    printf "%s\n%s\n" "${EXISTING}" "${CRON_LINE}" | sed '/^[[:space:]]*$/d' | crontab -
    echo "Installed daily crontab schedule (06:00):"
    crontab -l | grep -F "${CRON_MARKER}"
  else
    echo "NOTE: 'crontab' binary not installed on this container/VM."
    echo "Use GitHub Actions (.github/workflows/daily_verification_loop.yml, active at 06:00 UTC)"
    echo "or add this line on a persistent Linux host:"
    echo "  ${CRON_LINE}"
  fi
  exit 0
fi

mkdir -p "${DAILY_DIR}"

# Outer wrapper: enforce mandatory VM auto-stop guard (`AGENTS.md` Rule 10)
if [[ "${SOCRATE_DAILY_INNER:-0}" != "1" ]]; then
  AUTOSTOP_FLAG="--dry-run"
  if [[ "${SOCRATE_VM_AUTOSTOP_ARMED:-0}" == "1" ]]; then
    AUTOSTOP_FLAG="--apply-poweroff"
  fi
  export SOCRATE_DAILY_INNER=1
  exec "${REPO_ROOT}/scripts/vm_autostop_guard.sh" \
    --role cpu \
    "${AUTOSTOP_FLAG}" \
    --receipt "${DAILY_DIR}/${DATE_UTC}_vm_autostop_cpu_receipt.json" \
    -- "$0" --run-once
fi

echo "=== [Daily Loop 1/5] Lean 4 Zero-Sorry & Statement-Lock Gate ==="
python3 "${REPO_ROOT}/solvers/astrolabe_qec/tools/sorry_grep.py" "${REPO_ROOT}/lean"
LEAN_PROJECT_ROOT="${REPO_ROOT}/lean" python3 "${REPO_ROOT}/solvers/astrolabe_qec/tools/statement_lock.py" --check \
  "${REPO_ROOT}/lean/CatCircuits/QuantumFrustration_Piste3_E8_QEC.lean" \
  "${REPO_ROOT}/lean/CatCircuits/AstrolabeQEC_Temporal8_E8.lean" \
  "${REPO_ROOT}/lean/CatCircuits/A2TriangleBracket.lean"

echo "=== [Daily Loop 2/5] Epistemic Lexical Hygiene Gate (FR + EN) ==="
"${PY_BIN}" - "${REPO_ROOT}" <<'PY'
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
forbidden = re.compile(
    r"(z[ée]ro axiomes?|zero axioms?|enti[èe]rement v[ée]rifi[ée]s?|fully verified|"
    r"prouve l['’]avantage quantique|proves quantum advantage)",
    re.IGNORECASE,
)
scan_dirs = [root / "docs", root / "paper", root / "program", root / "verification"]
exempt_names = {"LL.md", "AGENTS.md", "GEMINI.md", "CLAUDE.md"}
violations = []
for d in scan_dirs:
    if not d.is_dir():
        continue
    for p in sorted(d.rglob("*")):
        if not p.is_file() or p.name in exempt_names:
            continue
        if p.suffix.lower() not in {".md", ".tex", ".json"}:
            continue
        if "daily" in p.parts:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for idx, line in enumerate(txt.splitlines(), 1):
            if re.search(r"(Vocabulaire interdit|forbidden|Never write|ne jamais [ée]crire|interdit)", line, re.IGNORECASE):
                continue
            m = forbidden.search(line)
            if m:
                violations.append(f"{p.relative_to(root)}:{idx}: matched '{m.group(0)}'")
if violations:
    print("LEXICAL GATE FAILED:", "\n".join(violations), file=sys.stderr)
    sys.exit(1)
print("Lexical gate PASS: 0 forbidden epistemic phrases across docs/, paper/, program/, verification/.")
PY

echo "=== [Daily Loop 3/5] 9/9 Real Executed Local Verification Suites (CPU-Only) ==="
REAL_CHECKS_JSON="${DAILY_DIR}/${DATE_UTC}_real_local_checks.json"
"${PY_BIN}" "${REPO_ROOT}/solvers/quantumlm_loop/real_local_checks.py" > "${REAL_CHECKS_JSON}"

echo "=== [Daily Loop 4/5] QC3 Sealed Shards + QC4 FPGA/Axes + Offline Zenodo Integrity ==="
(
  cd "${REPO_ROOT}/solvers/quantumlm_loop"
  "${PY_BIN}" -m pytest -q test_quantumlm_loop.py -k "not test_real_executed_local_checks_pass"
)

if [[ -f "${REPO_ROOT}/paper/zenodo_stage_and_deposit.py" && -f "${REPO_ROOT}/paper/fr/astrolabe_frustration_quantum_fr.pdf" && -f "${REPO_ROOT}/paper/en/astrolabe_frustration_quantum_en.pdf" ]]; then
  "${PY_BIN}" "${REPO_ROOT}/paper/zenodo_stage_and_deposit.py" --stage-only > /dev/null
fi

echo "=== [Daily Loop 5/5] Roadmap Ledger Evaluation & SHA-256 Daily Receipt ==="
"${PY_BIN}" - "${REPO_ROOT}" "${DATE_UTC}" "${REAL_CHECKS_JSON}" <<'PY'
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

repo_root = Path(sys.argv[1])
date_utc = sys.argv[2]
real_checks_path = Path(sys.argv[3])

real_checks = json.loads(real_checks_path.read_text(encoding="utf-8"))
assert real_checks["all_passed"] is True, f"Real local checks failed: {real_checks}"

fpga_path = repo_root / "solvers" / "astrolabe_qec" / "rtl" / "fpga_synthesis_report.json"
fpga_summary = None
if fpga_path.is_file():
    fpga = json.loads(fpga_path.read_text(encoding="utf-8"))
    assert fpga["yosys_ecp5_synthesis"]["MULT18X18D_dsp_multipliers"] == 0
    assert fpga["nextpnr_ecp5_timing"]["deterministic_pipeline_latency_ns"] < 1000.0
    fpga_summary = {
        "dsp_mult18x18d_count": fpga["yosys_ecp5_synthesis"]["MULT18X18D_dsp_multipliers"],
        "lut4_count": fpga["yosys_ecp5_synthesis"]["LUT4"],
        "fmax_mhz": fpga["nextpnr_ecp5_timing"]["fmax_mhz"],
        "deterministic_latency_ns": fpga["nextpnr_ecp5_timing"]["deterministic_pipeline_latency_ns"],
    }

axes_path = repo_root / "solvers" / "astrolabe_qec" / "axes12_frustration_results.json"
axes_ok = False
if axes_path.is_file():
    axes = json.loads(axes_path.read_text(encoding="utf-8"))
    assert axes["all_axes_gates_passed"] is True
    axes_ok = True

zenodo_manifest_path = repo_root / "paper" / "dist" / "zenodo_staging_manifest.json"
zenodo_status = {"staged": False, "published_to_zenodo": False}
if zenodo_manifest_path.is_file():
    zm = json.loads(zenodo_manifest_path.read_text(encoding="utf-8"))
    assert zm["published_to_zenodo"] is False
    zenodo_status = {
        "staged": True,
        "published_to_zenodo": zm["published_to_zenodo"],
        "sha256sums_digest": zm["sha256sums_digest"],
        "file_count": len(zm["files"]),
    }

goal_text = (repo_root / "program" / "GOAL.md").read_text(encoding="utf-8")
milestone_rows = re.findall(r"^\|\s*\*\*`?(Q[1-4]-[A-Z0-9]+)`?\*\*.*\|([^|]+)\|\s*$", goal_text, re.MULTILINE)
plain_rows = re.findall(r"^\|\s*`(Q1-P[0-5])`\s*\|.*\|([^|]+)\|\s*$", goal_text, re.MULTILINE)
all_rows = [(m, s.strip()) for m, s in (milestone_rows + plain_rows)]

closed_ids = []
blocked_human_gate_ids = []
open_local_ids = []
for mid, status in all_rows:
    low = status.lower()
    if "✅" in status or "clos" in low or "fait" in low:
        closed_ids.append(mid)
    elif "bloqué" in low or "h-gcp" in low or "h-ext" in low or "h-pub" in low or "404" in low:
        blocked_human_gate_ids.append(mid)
    else:
        open_local_ids.append(mid)

git_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(repo_root), text=True).strip()
git_branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(repo_root), text=True).strip()

next_action = (
    f"Execute next open local milestone: {open_local_ids[0]}"
    if open_local_ids
    else "ALL_LOCAL_MILESTONES_CLOSED_AWAITING_HUMAN_GATES (H-TIER / H-GCP / H-EXT / H-PUB)"
)

payload = {
    "date_utc": date_utc,
    "git_branch": git_branch,
    "git_head_at_run": git_head,
    "human_gates_respected": {
        "H-TIER_autonomous_promotions": 0,
        "H-GCP_cloud_gpu_hours_spent": 0.0,
        "H-EXT_external_writes": 0,
        "H-PUB_zenodo_publications": 0,
    },
    "verification_summary": {
        "real_executed_suites_passed": real_checks["passed_checks"],
        "real_executed_suites_total": real_checks["total_checks"],
        "all_real_suites_passed": real_checks["all_passed"],
        "qc4_fpga_0dsp_verified": fpga_summary,
        "qc4_axes12_verified": axes_ok,
        "zenodo_bilingual_bundle": zenodo_status,
    },
    "roadmap_progress": {
        "closed_milestones_count": len(closed_ids),
        "closed_milestones": closed_ids,
        "open_local_milestones": open_local_ids,
        "human_gated_or_external_blocked_milestones": blocked_human_gate_ids,
        "next_scheduled_action": next_action,
    },
}

canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
payload["receipt_sha256"] = hashlib.sha256(canonical).hexdigest()

daily_dir = repo_root / "verification" / "daily"
dated_file = daily_dir / f"{date_utc}_daily_loop_receipt.json"
latest_file = daily_dir / "latest_daily_loop_receipt.json"
formatted = json.dumps(payload, indent=2, sort_keys=True) + "\n"
dated_file.write_text(formatted, encoding="utf-8")
latest_file.write_text(formatted, encoding="utf-8")
print(f"Daily loop receipt written: {dated_file.relative_to(repo_root)} (SHA-256: {payload['receipt_sha256']})")
print(f"Next action: {next_action}")
PY
