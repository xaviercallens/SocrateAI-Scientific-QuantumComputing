# `solvers/riesz6` — QC Stream 1 Phase P2 (`QC1-P2`)

**Preregistration:** [`prereg/QC1-P2.json`](../../prereg/QC1-P2.json) (`git tag prereg/qc1-P2`)  
**Epistemic status:** `proposed tier N (awaiting H-TIER)` — reproducible Rust release solver with fixed PRNG seeds, exact Branch-and-Bound certificates, and full-Hilbert-space Schrödinger Analog Hamiltonian Simulation (`AHS`). Framed strictly as a **hardware/emulator verification benchmark**, never as a quantum-advantage claim (`F4`).

## Physical Parameters (`arXiv:2306.11727` & QuEra Aquila)
- $^{87}\mathrm{Rb}$ $|70S_{1/2}\rangle$ interaction constant: $C_6 / \hbar = 2\pi \times 862\,690\text{ MHz}\cdot\mu\mathrm{m}^6 \approx 5\,420\,441.131\text{ rad}/\mu\mathrm{s}\cdot\mu\mathrm{m}^6$.
- Fine triangular candidate grid spacing: $a_{\mathrm{fine}} = 4.5\,\mu\mathrm{m} \ge a_{\min} = 4.0\,\mu\mathrm{m}$ (target $1/4$-filling $A_2$ sublattice spacing $2 a_{\mathrm{fine}} = 9.0\,\mu\mathrm{m}$).
- Matched-density square $\mathbb{Z}^2$ negative-control spacing: $a_{\mathrm{sq}} = (\sqrt{3}/2)^{1/2} a_{\mathrm{fine}} \approx 4.1873\,\mu\mathrm{m} \ge 4.0\,\mu\mathrm{m}$.
- Smooth Aquila-compliant AHS schedule: $t_{\mathrm{total}} = 3.6\,\mu\mathrm{s} \le 4.0\,\mu\mathrm{s}$, $\Omega_{\max} = 2\pi \times 2.0\text{ MHz} \le 2\pi \times 2.5\text{ MHz}$, $\Delta(t) \in [-45, +92]\text{ rad}/\mu\mathrm{s}$ (`strang_steps = 12_000`).

## Build & Test
```bash
cargo test --release
```
Generates [`out_qc1_p2_riesz6_report.json`](out_qc1_p2_riesz6_report.json) for independent `T1-Verifier` second-path replay.
