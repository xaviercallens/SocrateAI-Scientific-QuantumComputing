#!/usr/bin/env python3
"""QC-W21: build 32 CPU hard-negative tasks (4 families x 8 parameters), each executed against an objective oracle:
the chosen code must pass the harness, the rejected code (planted bug) must FAIL it. Producer script; independent
leakage verification is in independent_leakage_w21.py. Output: shards_candidate/wave21_hardneg_cpu.jsonl (+ .sha256.json)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
OUT = HERE / "shards_candidate" / "wave21_hardneg_cpu.jsonl"


def fam_carry(w: int) -> tuple[str, str, str, str, str, str]:
    n = 10
    prompt = f"Write `add_mod(a, b)` adding two {n}-bit unsigned integers with an explicit ripple-carry loop over bits 0..{n-1} and returning (a+b) mod 2**{n}."
    good = f"def add_mod(a, b):\n    r, c = 0, 0\n    for i in range({n}):\n        x, y = (a >> i) & 1, (b >> i) & 1\n        r |= (x ^ y ^ c) << i\n        c = (x & y) | (c & (x ^ y))\n    return r\n"
    bad = good.replace("        c = (x & y) | (c & (x ^ y))\n", f"        c = (x & y) | (c & (x ^ y))\n        if i == {w}:\n            c = x & y\n")
    a = (1 << (w + 1)) - 1 if w < n - 1 else 0x3FF
    test = f"assert add_mod(0, 0) == 0\nassert add_mod(3, 4) == 7\nassert add_mod({a}, 1) == ({a} + 1) % 1024\nassert add_mod(1023, 1023) == 1022\n"
    return f"w21_carry_drop_bit{w}", "carry_chain", prompt, good, bad, test


def fam_hamming(p: int) -> tuple[str, str, str, str, str, str]:
    prompt = "Write `correct(word)` for the Hamming(7,4) code (positions 1..7, parity at 1,2,4, list of 7 bits): compute the syndrome s = XOR of the positions of set bits, flip bit s if s != 0, return the corrected word."
    good = "def correct(word):\n    w = list(word)\n    s = 0\n    for i, b in enumerate(w, 1):\n        if b:\n            s ^= i\n    if s != 0:\n        w[s - 1] ^= 1\n    return w\n"
    bad = good.replace("    if s != 0:\n", f"    if s != 0 and s != {p}:\n")
    test = "cw = [0] * 7\nfor pos in range(1, 8):\n    w = cw[:]\n    w[pos - 1] ^= 1\n    assert correct(w) == cw, pos\n"
    return f"w21_hamming_skip_pos{p}", "syndrome", prompt, good, bad, test


def fam_hamming_offbyone() -> tuple[str, str, str, str, str, str]:
    _tid, dom, prompt, good, _bad, test = fam_hamming(1)
    bad = good.replace("w[s - 1] ^= 1", "w[s % 7] ^= 1")
    return "w21_hamming_index_offbyone", dom, prompt, good, bad, test


def fam_window(k: int) -> tuple[str, str, str, str, str, str]:
    prompt = f"Write `fold(bits)` returning the list of majority votes over every full sliding window of length {k} (windows start at 0..len-{k}); a window votes 1 iff strictly more than half its bits are 1."
    good = f"def fold(bits):\n    out = []\n    for s in range(len(bits) - {k} + 1):\n        out.append(1 if 2 * sum(bits[s:s + {k}]) > {k} else 0)\n    return out\n"
    bad = good.replace(f"len(bits) - {k} + 1", f"len(bits) - {k}")
    test = f"bits = [1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 1, 0, 0, 1, 1, 0, 1]\nexp = [1 if 2 * sum(bits[s:s + {k}]) > {k} else 0 for s in range(len(bits) - {k} + 1)]\nassert fold(bits) == exp\nassert len(fold(bits)) == len(bits) - {k} + 1\n"
    return f"w21_window_fold_k{k}", "window", prompt, good, bad, test


def fam_frame(n: int) -> tuple[str, str, str, str, str, str]:
    prompt = f"Write `cz_chain(x, z)` propagating a Pauli frame (x, z bit lists of length {n}) through CZ gates on pairs (i, i+1) for i = 0..{n-2} in order: for each CZ(a, b): z[a] ^= x[b]; z[b] ^= x[a]. Return the new z (x unchanged)."
    good = f"def cz_chain(x, z):\n    z = list(z)\n    for i in range({n} - 1):\n        z[i] ^= x[i + 1]\n        z[i + 1] ^= x[i]\n    return z\n"
    bad = good.replace("        z[i + 1] ^= x[i]\n", f"        if i < {n} - 2:\n            z[i + 1] ^= x[i]\n")
    test = f"x = [1] * {n}\nz = [0] * {n}\nexp = [0] * {n}\nfor i in range({n} - 1):\n    exp[i] ^= x[i + 1]\n    exp[i + 1] ^= x[i]\nassert cz_chain(x, z) == exp\n"
    return f"w21_cz_frame_n{n}", "pauli_frame", prompt, good, bad, test


def run(code: str, test: str) -> bool:
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
        f.write(code + "\n" + test)
        p = f.name
    try:
        r = subprocess.run([sys.executable, p], capture_output=True, timeout=30, check=False)
        return r.returncode == 0
    finally:
        Path(p).unlink(missing_ok=True)


def all_tasks() -> list[tuple[str, str, str, str, str, str]]:
    tasks = [fam_carry(w) for w in range(1, 9)] + [fam_hamming(p) for p in range(1, 8)]
    tasks.append(fam_hamming_offbyone())
    tasks += [fam_window(k) for k in range(3, 11)] + [fam_frame(n) for n in range(3, 11)]
    return tasks


def main(
    out_path: Path | None = None,
    tasks: list[tuple[str, str, str, str, str, str]] | None = None,
) -> int:
    task_list = all_tasks() if tasks is None else tasks
    rows: list[dict[str, Any]] = []
    bad = 0
    for tid, dom, prompt, good, badc, test in task_list:
        ok_g, ok_b = run(good, test), run(badc, test)
        if not ok_g or ok_b:
            bad += 1
            print("ORACLE FAIL", tid, "chosen_pass=", ok_g, "rejected_pass=", ok_b)
        rows.append({
            "task_id": tid,
            "domain": dom,
            "language": "python",
            "split": "train",
            "wave": 21,
            "prompt": prompt,
            "chosen_code": good,
            "rejected_turn1_code": badc,
            "test_harness": test,
            "oracle_verified": bool(ok_g and not ok_b),
            "turn1_diagnostic_category": "planted_rare_bug",
            "negative_control": "rejected code must fail the harness",
        })
    if bad:
        return 1
    target = OUT if out_path is None else out_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
    h = hashlib.sha256(target.read_bytes()).hexdigest()
    Path(str(target) + ".sha256.json").write_text(
        json.dumps({"file": target.name, "sha256": h, "n_tasks": len(rows), "cpu_only": True}, indent=1) + "\n",
        encoding="utf-8",
    )
    print(len(rows), "tasks", h)
    return 0


if __name__ == "__main__":
    sys.exit(main())
