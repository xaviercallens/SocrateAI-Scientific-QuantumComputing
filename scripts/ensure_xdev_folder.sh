#!/usr/bin/env bash
# scripts/ensure_xdev_folder.sh — Idempotently ensures ~/xdev/<repo-name> exists across sessions.
#
# Remote sessions mount connected GitHub repositories at /home/antigravity/<owner>/<repo>.
# This helper ensures $HOME/xdev/SocrateAI-Scientific-QuantumComputing (and any sibling
# SocrateAI repositories under $HOME/xaviercallens) is always linked under $HOME/xdev/<repo>
# so commands and future sessions expecting ~/xdev/<git-repo-name> work seamlessly.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_NAME="$(basename "${REPO_ROOT}")"
XDEV_DIR="${XDEV_ROOT:-${HOME}/xdev}"

mkdir -p "${XDEV_DIR}"

if [[ ! -e "${XDEV_DIR}/${REPO_NAME}" ]]; then
  ln -s "${REPO_ROOT}" "${XDEV_DIR}/${REPO_NAME}"
fi

PARENT_DIR="$(dirname "${REPO_ROOT}")"
if [[ -d "${PARENT_DIR}" && "${PARENT_DIR}" != "${XDEV_DIR}" ]]; then
  for sib in "${PARENT_DIR}"/*; do
    [[ -d "${sib}/.git" ]] || continue
    sib_name="$(basename "${sib}")"
    if [[ ! -e "${XDEV_DIR}/${sib_name}" ]]; then
      ln -s "${sib}" "${XDEV_DIR}/${sib_name}"
    fi
  done
fi

if [[ -d "/shared/user" && -w "/shared/user" ]]; then
  mkdir -p "/shared/user/xdev"
  if [[ ! -e "/shared/user/xdev/${REPO_NAME}" ]]; then
    ln -s "${REPO_ROOT}" "/shared/user/xdev/${REPO_NAME}"
  fi
fi

echo "[xdev] Verified project path: ${XDEV_DIR}/${REPO_NAME} -> $(readlink -f "${XDEV_DIR}/${REPO_NAME}")"
