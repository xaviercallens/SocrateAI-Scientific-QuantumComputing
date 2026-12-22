#!/usr/bin/env bash
# Report which interpreter installs the dependencies and which one runs the tests, and fail when
# they disagree about the Alice&Bob provider.
#
# The two can differ. ci_install_deps.sh installs with `python`, while the loop scripts choose
# PY_BIN: $SOCRATE_PYTHON if set, else a hard-coded devbox virtualenv, else `python3`. On a runner
# that virtualenv does not exist, so the tests run under `python3`, which need not be the `python`
# that pip used. The Q1 oracle then launches candidates in a third form, `python3 -I`, which drops
# PYTHONPATH and the user site directory.
#
# Any of those three can see a different set of packages, and when they do the failure surfaces as a
# physics assertion inside a subprocess rather than as an import error. This step makes that visible
# at the point where it is caused.
set -uo pipefail

DEFAULT_VENV_PY="/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/699a246b-0081-4e91-a444-5e940da4e0c4/scratch/qc_venv/bin/python"
if [[ -n "${SOCRATE_PYTHON:-}" && -x "${SOCRATE_PYTHON}" ]]; then
  PY_BIN="${SOCRATE_PYTHON}"; PY_SRC="SOCRATE_PYTHON"
elif [[ -x "${DEFAULT_VENV_PY}" ]]; then
  PY_BIN="${DEFAULT_VENV_PY}"; PY_SRC="hard-coded devbox virtualenv"
else
  PY_BIN="python3"; PY_SRC="fallback: python3 on PATH"
fi

describe() {  # $1 = label, $2 = interpreter, $3 = extra flags
  local label="$1" py="$2" flags="${3:-}"
  if ! command -v "${py}" >/dev/null 2>&1 && [[ ! -x "${py}" ]]; then
    printf '  %-26s MISSING (%s)\n' "${label}" "${py}"; return 1
  fi
  "${py}" ${flags} -c '
import sys, site, importlib.util as u
spec = u.find_spec("qiskit_alice_bob_provider")
print("    executable   :", sys.executable)
print("    version      :", sys.version.split()[0])
print("    prefix       :", sys.prefix)
print("    user site    :", "enabled" if site.ENABLE_USER_SITE else "disabled", site.getusersitepackages() if site.ENABLE_USER_SITE else "")
print("    provider     :", spec.origin if spec else "NOT IMPORTABLE")
' 2>&1 | sed "1i\\  ${label}"
}

echo "=================== interpreter report ==================="
echo "the loop will run tests under: ${PY_BIN}  (${PY_SRC})"
echo
describe "pip installed with: python" python
describe "tests run with: ${PY_BIN}" "${PY_BIN}"
describe "oracle runs with: ${PY_BIN} -I" "${PY_BIN}" "-I"
echo "=========================================================="

# The oracle launches every candidate as `${PY_BIN} -I`. If the provider is not importable there,
# every Q1 task fails as an assertion inside a subprocess, which is how this was missed before.
if ! "${PY_BIN}" -I -c "import qiskit_alice_bob_provider" >/dev/null 2>&1; then
  echo "::error::the provider is not importable under '${PY_BIN} -I', which is exactly how the Q1 oracle runs candidates. The report above shows which interpreter has it." >&2
  exit 1
fi
echo "provider is importable under '${PY_BIN} -I': the oracle will see it"
