# `solvers/gated_envelope` — QC Stream 1 Phase P3 (`QC1-P3`)

**Preregistration:** [`prereg/QC1-P3.json`](../../prereg/QC1-P3.json) (`git tag prereg/qc1-P3`)  
**Epistemic status:**
- 256-bit `python-flint` Arb ball-arithmetic lattice energy enclosures ($A_2$ vs $\mathbb{Z}^2$ vs honeycomb across $d \in \{0.2, 0.5, 1.0, 2.0, 5.0\}$ with exact-area Voronoi outer-shell tail bounds): **`proposed tier B (awaiting H-TIER)`**.
- Homogeneous shear Hessian audit (`C_44`, `C_{11-12}`), shifted-force truncation negative control, and Lindemann operating envelope validator: **`proposed tier N (awaiting H-TIER)`**.
- Infinite-volume planar $A_2$ universal optimality among arbitrary aperiodic configurations: **`proposed tier A-cond`** on `OAI.AtomicTriangular.universal_energy_minimum` (`openai/math` `fd4aeeb2`).

## Run Tests
```bash
pytest -q solvers/gated_envelope/test_gated_envelope.py
```
Generates [`out_qc1_p3_gated_envelope.json`](out_qc1_p3_gated_envelope.json) for independent `T1-Verifier` 80-dps `mpmath` cross-checking.
