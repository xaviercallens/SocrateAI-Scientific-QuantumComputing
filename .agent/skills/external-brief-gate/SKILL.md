---
name: external-brief-gate
description: Use before sharing ANY material with a third party (briefs, slides, READMEs, e-mail drafts, partner pitches) in the SocrateAI quantum-computing repo. Enforces scope exclusions, the "first 10 minutes" hostile questions, in-silico and core-vs-end-to-end caveats, a bounded pilot request, lint gates, PDF page checks and human visual review.
---

# External brief gate

Born from LL-41 / LL-42. Producer self-audit only: never claim the gate proves correctness.

## 1. Before writing
1. Fetch remote state: `git fetch origin` (own command), then `gh pr view <n> --json state,mergedAt,comments`. PRs may have been merged between turns.
2. List the **scope exclusions** for this audience and write them down (default: no internal PR numbers, no unrelated projects such as post-quantum crypto unless asked, no GPU receipts, no "independent audit" / affirmative "third-party audit" claim, no "published on Zenodo" or "certified" tier claims before `H-PUB`/`H-TIER`, no internal jargon: Hermes, Agora, Elenchus, ratchet, Wave N, LL-N, H-TIER, H-GO-3...).
3. Pick at most 2 results; every number must come from an archived receipt or a script in the repo. For first contact, rely on `external_brief/` (plus updated monographs in `paper/` only on request) — never point a partner to the unfiltered raw repository containing historical provisional receipts (see `docs/EXTERNAL_SHARING_CHECKLIST.md`).

## 2. Hostile questions to answer IN the material (not only orally)
- **Noise realism**: are numbers in silico? Say so on page 1. Run a pre-registered stress test (drift = common-mode offset, temporally correlated noise, leakage-like outliers, crosstalk) against an equal-density baseline. **Publish the cells where we are worse.** Always distinguish comparators explicitly (e.g. hard slicing vs. equal-density rounding).
- **Latency & RTL-scale gap**: state that the quoted nanoseconds (`45.79 ns`) and LUT counts apply to the **$S=4$ decoder CORE only**; list excluded stages (ADC, demodulation, scaling, FIFO/CDC, feedback) as "to be measured", never invent numbers. Explicitly state when a stronger software gain (e.g. $S=8/S=16$) relies on wider-input RTL that is **not yet designed or synthesised**, framing it as the planned next step conditional on real-trace pilot results.
- **Input quantisation / scaling** is a design parameter: sweep it before claiming a gain.
- **Partial independence**: same-model-family / same-team replays are **not** a third-party audit; present them as reproducible checks the partner's engineers can rerun directly.
- **What we do not claim**: no live-QPU traces, no on-board silicon timing, no wider-input RTL numbers, no third-party audit, no published Zenodo archive, no certified tiers.

## 3. Ask (the "demande")
One bounded paragraph: 4–6 weeks, partner's own traces (simulated or experimental), metrics (logical error rate + latency + LUT/DSP/BRAM on their FPGA target) against **their** baseline, protocol written beforehand, negative controls, all raw numbers published, stop criterion agreed in advance, plus explicit decision point for wider-input RTL follow-on only if real traces justify it.

## 4. Gates (all must pass)
```
bash scripts/run_audit_gates.sh --check-pr
python3 scripts/external_scope_lint.py <files> --warn-causal --also-forbid '<audience-specific regex>'
python3 scripts/pdf_page_count.py file.pdf --expect N --show-text --log-overfull
python3 scripts/receipt_hygiene_check.py --zenodo-consistency
```
- Use `scripts/receipt_hygiene_check.py --tier-b <receipt> --source <producer.py>` before citing any Tier B claim (LL-46 / P16) and `--self-seal <receipt>` to verify wall-clock fields are not silently excluded.
- Forbidden vocabulary: never write "guarantee*", "garant*", "zero axioms", "fully verified", "proves quantum advantage", "published on Zenodo", "certified" / "certifié*" in external docs. Write "depends only on propext, Classical.choice, Quot.sound".
- Tiers: use "proposed tier X (awaiting review)"; no self-promotion.
- Keep **all 3 PDFs** (EN 1-pager, FR 1-pager, 7-slide deck) aligned with `README.md` and `TECHNICAL_QA.md` whenever a new study or caveat is added.

## 5. LaTeX build checklist (VM has no poppler, no lmodern/enumitem/titlesec/beamer)
- Two `pdflatex -interaction=nonstopmode -halt-on-error` passes; read `Output written on ... (N pages)` and count `Overfull` in the `.log`.
- If a slide deck gains a page, it is almost always the `\vfill` footer pushed by a slightly too tall last slide: run `pdf_page_count.py --show-text` to find the orphan page, then trim text, do not shrink fonts.
- Delete aux files with Python `Path.unlink()` (never `rm -rf`); rerun `scripts/repo_hygiene_check.py`.

## 6. Hand-off
Give the user the blob links of the PDFs on the PR branch AND say they are unmerged. Remind the user to merge the PR before sharing any main-branch link. Human visual review is mandatory (the agent cannot render the PDFs). No outreach to third parties without `H-EXT`/`H-PUB`.
