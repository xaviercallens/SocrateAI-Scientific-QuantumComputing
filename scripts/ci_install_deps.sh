#!/usr/bin/env bash
# Single dependency set for every CI workflow in this repository.
#
# It exists because the two loops drifted. roadmap_2h_pr_loop.yml and daily_verification_loop.yml
# run the same file -- solvers/quantumlm_loop/test_quantumlm_loop.py -- from two different install
# lines, and the daily one never installed the Alice&Bob provider. Its oracle runs the candidate in
# a subprocess, so the failure surfaced as a physics assertion rather than a missing package:
#
#   RuntimeError: Wave 4 reference repair failed oracle on w4_felis_physical_cat_repetition_check_r2
#     ... ModuleNotFoundError: No module named 'qiskit_alice_bob_provider'
#
# Two lists for the same tests cannot be kept in step by hand. Add a dependency here, once.
set -euo pipefail

PY="${PYTHON_BIN:-python}"

"${PY}" -m pip install --upgrade pip
# sympy caps mpmath below 1.4, so CI resolves mpmath 1.3.0 rather than 1.4.1. Everything in
# scripts/roadmap_2h_pr_loop.sh lines 192-196 was re-run against 1.3.0 and still passes, the Arb and
# gated-envelope suites included. Named here so the cap is a recorded choice and not a surprise.
"${PY}" -m pip install pytest numpy scipy qiskit qiskit-aer stim qutip python-flint mpmath \
    matplotlib gudhi pydantic requests typing-extensions tenacity \
    dynamiqs pymatching sympy qiskit-algorithms

# The provider goes in with --no-deps on purpose: its pins (qiskit-aer<0.18) would downgrade the
# versions tested above. --no-deps also skips the leaves it genuinely needs at import time, so
# those go in by hand. Without pyqir, importing the provider raises ModuleNotFoundError; IPython
# and ipywidgets are imported by remote/display.py, which __init__.py reaches.
"${PY}" -m pip install "pyqir>=0.12.6,<0.13" ipython ipywidgets

AB_SRC="${RUNNER_TEMP:-/tmp}/ab_felis_src"
rm -rf "${AB_SRC}"
git clone --depth 1 https://github.com/Alice-Bob-SW/qiskit-alice-bob-provider.git "${AB_SRC}"
(cd "${AB_SRC}" && git apply "${GITHUB_WORKSPACE:-$(pwd)}/solvers/qiskit_floor_callback/patches/qiskit_alice_bob_provider_issue81.patch")
"${PY}" -m pip install --no-deps "${AB_SRC}"

# Fail here, where the cause is, rather than several minutes later inside an oracle subprocess.
"${PY}" -c "import qiskit_alice_bob_provider, pyqir; print('provider import OK')"
"${PY}" -c "import dynamiqs, pymatching, sympy, qiskit_algorithms; print('downstream suite imports OK')"
"${PY}" -I -c "import qiskit_alice_bob_provider" \
    || { echo "::error::the provider is not importable from an isolated interpreter (-I), which is how the Q1 oracle runs candidates" >&2; exit 1; }
echo "provider import OK under -I as well"
