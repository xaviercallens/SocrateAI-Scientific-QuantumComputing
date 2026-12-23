#!/usr/bin/env bash
# Install Lean and build lean/ (CatCircuits) so the kernel axiom audit in
# solvers/astrolabe_qec/test_lean4_quantum_formalization.py actually runs.
#
# Until this existed, neither CI workflow installed Lean. The audit sat under
# `if shutil.which("lake") is not None:`, so on the runner it was skipped and the test passed having
# audited nothing. The test now fails closed when lake is missing; this script is what keeps it green.
#
# Cost, measured on the owner's VM: CatCircuits has no dependencies (no Mathlib), 22 build jobs,
# ~99 s and ~1.2 GB peak memory to build; ~1.5 s for the audit afterwards. The repository is public,
# so these are free GitHub Actions minutes -- nothing here touches the GCP budget.
set -euo pipefail

ELAN_VERSION="4.2.3"
# Matches the sha256 digest GitHub publishes for this release asset (gh release view v4.2.3 -R leanprover/elan).
ELAN_SHA256="df0b2b3a439961ffcbb3985214365ffe40f49bc871df04dff268c7d8e21ca8b2"
REPO_ROOT="${GITHUB_WORKSPACE:-$(cd "$(dirname "$0")/.." && pwd)}"
TMP="${RUNNER_TEMP:-/tmp}/elan-${ELAN_VERSION}"

# A pinned elan release, checked against its hash, rather than piping elan-init.sh from master.
mkdir -p "${TMP}"
curl -sSfL -o "${TMP}/elan.tar.gz" \
  "https://github.com/leanprover/elan/releases/download/v${ELAN_VERSION}/elan-x86_64-unknown-linux-gnu.tar.gz"
echo "${ELAN_SHA256}  ${TMP}/elan.tar.gz" | sha256sum -c -
tar -xzf "${TMP}/elan.tar.gz" -C "${TMP}"
# --default-toolchain none: the toolchain comes from lean/lean-toolchain, not from this script.
"${TMP}/elan-init" -y --default-toolchain none --no-modify-path

export PATH="${HOME}/.elan/bin:${PATH}"
if [[ -n "${GITHUB_PATH:-}" ]]; then echo "${HOME}/.elan/bin" >> "${GITHUB_PATH}"; fi

cd "${REPO_ROOT}/lean"
TOOLCHAIN="$(tr -d '[:space:]' < lean-toolchain)"
echo "toolchain requested by lean/lean-toolchain: ${TOOLCHAIN}"
# Also make it the default. The Q1 Lean oracles (solvers/quantumlm_loop/lean4_quantum_oracle.py) run
# a bare `lean probe.lean` inside a TemporaryDirectory, where no lean-toolchain file exists, so elan
# falls back to the default -- and with --default-toolchain none there is none:
#   error: no default toolchain configured
# That alone failed 6 tests at line 203 of scripts/roadmap_2h_pr_loop.sh.
elan default "${TOOLCHAIN}"
lake build
lake env lean --version
