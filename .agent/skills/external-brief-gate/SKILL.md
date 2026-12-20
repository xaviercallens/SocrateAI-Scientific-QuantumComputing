---
name: external-brief-gate
description: Use before sharing ANY material with a third party (briefs, slides, READMEs, e-mail drafts, partner pitches) in the SocrateAI quantum-computing repo. Enforces scope exclusions, the "first 10 minutes" hostile questions, in-silico and core-vs-end-to-end caveats, a bounded pilot request, lint gates, PDF page checks and human visual review.
---

# External brief gate

Born from LL-41 / LL-42. Producer self-audit only: never claim the gate proves correctness.

## 1. Before writing
1. Fetch remote state: `git fetch origin` (own command), then `gh pr view <n> --json state,mergedAt,comments`. PRs may have been merged between turns.
2. List the **scope exclusions** for this audience and write them down (default: no internal PR numbers, no unrelated projects such as post-quantum crypto unless asked, no GPU receipts, no "independent audit" claim unless the verifier comment is actually posted, no internal jargon: Hermes, Agora, Elenchus, ratchet, Wave N, LL-N, H-TIER...).
3. Pick at most 2 results; every number must come from an archived receipt or a script in the repo.

## 2. Hostile questions to answer IN the material (not only orally)
- **Noise realism**: are numbers in silico? Say so on page 1. Run a pre-registered stress test (drift = common-mode offset, temporally correlated noise, leakage-like outliers, crosstalk) against an equal-density baseline. **Publish the cells where we are worse.**
- **Latency**: state that the quoted nanoseconds are the decoder CORE only; list excluded stages (ADC, demodulation, scaling, FIFO/CDC, feedback) as "to be measured", never invent numbers.
- **Input quantisation / scaling** is a design parameter: sweep it before claiming a gain.
- **What we do not claim**: no live-QPU traces, no on-board silicon timing, no peer-reviewed audit.

## 3. Ask (the "demande")
One bounded paragraph: 4–6 weeks, partner's own traces (simulated or experimental), metrics (logical error rate + latency + LUT/DSP/BRAM on their FPGA target) against **their** baseline, protocol written beforehand, negative controls, all raw numbers published, stop criterion agreed in advance.

## 4. Gates (all must pass)
```
bash scripts/run_audit_gates.sh --check-pr
python3 scripts/external_scope_lint.py <files> --warn-causal --also-forbid '<audience-specific regex>'
python3 scripts/pdf_page_count.py file.pdf --expect N --show-text --log-overfull
python3 scripts/receipt_hygiene_check.py --zenodo-consistency
```
- Use `scripts/receipt_hygiene_check.py --tier-b <receipt> --source <producer.py>` before citing any Tier B claim (LL-46 / P16) and `--self-seal <receipt>` to verify wall-clock fields are not silently excluded.
- Forbidden vocabulary: never write "guarantee*", "garant*", "zero axioms", "fully verified", "proves quantum advantage". Write "depends only on propext, Classical.choice, Quot.sound".
- Tiers: use "proposed tier X (awaiting review)"; no self-promotion.

## 5. LaTeX build checklist (VM has no poppler, no lmodern/enumitem/titlesec/beamer)
- Two `pdflatex -interaction=nonstopmode -halt-on-error` passes; read `Output written on ... (N pages)` and count `Overfull` in the `.log`.
- If a slide deck gains a page, it is almost always the `\vfill` footer pushed by a slightly too tall last slide: run `pdf_page_count.py --show-text` to find the orphan page, then trim text, do not shrink fonts.
- Delete aux files with Python `Path.unlink()` (never `rm -rf`); rerun `scripts/repo_hygiene_check.py`.

## 6. Hand-off
Give the user the blob links of the PDFs on the PR branch AND say they are unmerged. Human visual review is mandatory (the agent cannot render the PDFs). No outreach to third parties without `H-EXT`/`H-PUB`.
