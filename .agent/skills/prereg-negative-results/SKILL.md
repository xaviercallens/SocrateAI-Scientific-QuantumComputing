---
name: prereg-negative-results
description: Use when designing or running any experimental rung in the SocrateAI quantum-computing repo that needs a prereg/<id>.json (hypotheses, negative controls, kill criterion), a seeded stdlib study, or reporting of unfavourable outcomes. Prevents chance-level thresholds, underpowered hypotheses, post-hoc edits and hidden negative results.
---

# Pre-registration and honest negative results

Born from LL-41 (NC-3 coin-flip threshold, H-1 underpowered, H-6 failure) and LL-42.

## Before any code
1. Write `prereg/<ID>.json` with: `id`, `hypotheses` (each with a **number**), `negative_controls`, `kill_criterion` (say what is retracted), `limits` (what the study does NOT show), `setup` (`seed`, `trials_*`), `tier` ("proposed ... awaiting review"), `declared`.
2. **Compute the expectation of every negative control by hand or with a 200-trial dry run** and write it next to the threshold. A threshold sitting on a chance level (e.g. `> 0.5`) is a coin flip: use a margin (`>= 0.45`) or an exact test.
3. **Power**: for two rates p1, p2 the needed n per arm is roughly `16 * pbar * (1 - pbar) / (p1 - p2)^2`. If both rates are near 0 the test cannot separate them: move the cell to an operating point where the expected rate is >= 2 % or raise n, in the prereg.
4. Say in advance how unfavourable outcomes will be reported ("inversions and negative results are published as stated limitations").
5. Lint: `python3 scripts/prereg_lint.py prereg/<ID>.json --strict` (must pass for new files).
6. `git add`, commit, then `git tag prereg/<ID>` (separate commands), push the tag. **Only then** write the code.

## Amendments
A design error found before any code: amend in a new commit, record it under `amendments` with `made_before_any_code: true`, tag `prereg/<ID>-a1`, keep the original tag. After code has run: never edit — open a new prereg. Published files are never rewritten; fixes go in a sibling file (e.g. `.corrected.json`).

## Running
- Standard library only, deterministic seeds per cell (`random.Random(f"{SEED}:{cell}")`), paired noise streams when comparing decoders, Wilson 95 % intervals.
- Two identical runs must give the same SHA-256 receipt; seal with `.sha256`; the one-command verifier recomputes at least two cells live.
- Exploratory cells added after seeing a failure go under an `exploratory_not_preregistered` key and are labelled as such.

## Reporting
- Report every cell. Cases where our method is worse (ratio < 1) go in the headline table, not in an appendix.
- Separate a **lattice/algorithm gain** from an **implementation cost** (e.g. fixed-point input grid) with a float reference on the same input; check implementation == reference on identical quantised input (0 mismatches) so the gap is not misreported as a bug.
- Add the lesson to `LL.md` immediately (next free `LL-n`), including design errors of the prereg itself.
- Never promote a tier; write "proposed tier N (awaiting review)". Producer is not the verifier: request an independent replay by a different path.

## Power and sample size (LL-43, P2)
- Before writing a two-arm hypothesis, run `python3 scripts/power_calc.py --p1 <expected> --p2 <expected> [--n N]` and write the result in `setup.sample_size_justification`. Choose cells where the expected error rate is >= ~2 % and >= 20 errors are expected per arm; otherwise drop the hypothesis or report it descriptively only.
- `python3 scripts/prereg_lint.py <file> --strict` now FAILS a numeric study (trials/shots) with no power / sample-size justification. New prereg files are auto-checked by `scripts/run_audit_gates.sh` (grandfathered files: `scripts/prereg_strict_exempt.txt`, each with a reason).
- Template to copy: `prereg/EXT-QUANT-SCALE-01.json`.

## Executable input distribution and causal claims (LL-44 / P15)
- A numeric prereg must state the input/sampling distribution in an executable form (function name or formula, with proportions), not only in words: "uniform over lattice points" was coded as a 50/50 coset mix and changed the integer decoder's SER by up to 5.9 sigma. The verifier compares prereg text to code.
- `python3 scripts/prereg_lint.py <file> --strict` now FAILS a numeric study with no input/sampling distribution field in `setup` (`input_distribution`, `sampling_distribution`, `transmitted_points`, `sampling`, `distribution`), and warns if it lacks quantitative/executable cues. Use `--legacy-summary` to inspect canonical vs legacy-alias semantic coverage without weakening `--strict`.
- Never write "because of <mechanism>" in external material unless a second, independent path confirmed it; otherwise write "observed with <implementation>; cause not isolated". Example: drift inversion came from the S=4 core, not from E8 geometry.

