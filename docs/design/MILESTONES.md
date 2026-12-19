# MILESTONES — the walkable plan

> **Read this file at the start of every work block, and update the status boxes at the end of it.**
> It is the progress tracker. Detail and thresholds live in `docs/protocol/PROTOCOL.md` and
> `docs/design/EXECUTION_PLAN.md`. Where a number appears below it is a reminder, not the source — the
> protocol wins in any disagreement.
> A milestone is closed only when its **gate is observed passing** — never because it was "started".

**Current position: M0 ✅ · M1 ← next · then M2 → M3 → M4**
**Rule that governs the order:** the target must be measured before a mechanism is built for it. The
previous search converged to no-ops precisely because it skipped this (`PRIOR_EVIDENCE.md` §1).

---

## M0 — Foundation ✅ done (2026-12-19)

- [x] Literature collected and saved: 39 sources, URL/DOI, maturity + venue tier
- [x] Corrected framing: the problem, what it is **not**, `R = S/W`, glossary
- [x] Baseline menu (~45 rows) with cost and prior-art risk
- [x] One protocol, one history, records consolidated
- [x] Superseded programme archived with a manifest; `prompts/` untouched
- [x] Two tests specified: Test 1 geometry · Test 2 usefulness
- [x] Raw sphere installed as a **method baseline**
- [x] Word (2018) / node (2021) / KG (2026) adopted as rulers **P1–P3**

## M1 — Freeze the two tests in code (1 block)

- [ ] Test 1 runner: PIP, Gram-ρ, J@10/20/50, second-order cosine (P2), Space-Overlap@10 (P3),
      per-anchor overlap histogram (P1), **all pairs** of runs
- [ ] **Standardised variant** (z-scored dims) computed and printed beside raw
- [ ] **`R = S / W`** with a run-level bootstrap interval
- [ ] Test 2 runner: class-NN purity + clean-reference fidelity, paired delta vs raw, with the retrieval
      slot (nDCG@10, Recall@100, MRR) stubbed for the GPU stage
- [ ] Controls wired in: duplicate · rotation · noise dose σ∈{0,.02,.05,.1,.2,.4} · collapse ·
      random landmarks · central landmarks
- [ ] Seed lists frozen in the file header (search vs holdout, disjoint)

**Gate:** the archived proxy numbers reproduce to ≤1e-12 **and** the collapse control is flagged
ineligible. If a control can win, the harness is not ready.

## M2 — Measure the plain baselines (1 block)

- [ ] Raw sphere (no method, no edit) — every pair
- [ ] Replay arm → `W`
- [ ] Cross-seed arm → `S` → **first honest `R`** for the proxy
- [ ] Random-landmark and central-landmark controls at their measured ranks
- [ ] One table, one receipt, reproducible

**Gate:** the table exists and the first `R` is written down — including if `R ≈ 1`.

## M3 — Comparator intake (½ block)

- [ ] Owner's slate confirmed (L / F / custom); `BASELINE_CATALOGUE.md` questions answered
- [ ] Each comparator priced and split: **runnable on CPU proxy** vs **needs encoder**
- [ ] B38 REZE (ACL 2026) and B30 read in full (currently P– / P) and written up as implementable specs
- [ ] Decide the A1 route: supply the encoder, or approve a documented substitute

**Gate:** every comparator has a cost, an owner, and an implementation path.

## M4 — Method slate, on paper (½ block)

- [ ] 10 candidate mechanisms written as one-paragraph specs (no code yet)
- [ ] Each scored with the prior-art overlap rubric **0–3**; overlap-3 named explicitly
- [ ] Each labelled **integrated-in-training** vs **post-processing**
- [ ] Cull the highest-overlap before anything is implemented

**Gate:** 10 specs exist, each with its overlap score and the source it must beat.

## M5 — Genetic loop, cycle 1 (2 blocks)

- [ ] Implement the 10 specs under the frozen harness
- [ ] Test all 10 on the paired search seeds against the baselines
- [ ] Keep top 5 · archive the other 5 · generate exactly 5 documented offspring
- [ ] Five generations in the block; full archive of every configuration, score and cull
- [ ] Holdout seeds untouched during the whole block

**Gate:** a candidate beats the M3 comparators under frozen eligibility with quality non-inferiority —
or the honest negative result is written up. **No forced winner.**

## M6 — Ablation and the mechanism's story (1 block)

- [ ] Remove each part of the winning mechanism → the gain must disappear with it
- [ ] Rank, hubness and retrieval guardrails unchanged by the ablation
- [ ] Source attribution: which randomness source does the mechanism actually attack (P3)
- [ ] One figure: PIP-change vs quality-change, non-inferiority band drawn

**Gate:** the mechanism's active ingredient is identified, not just its net effect.

## M7 — Training-integrated implementation (1–2 blocks, CPU)

- [ ] Re-implement the winner as a **training-time** term (differentiable toy sphere encoder on CPU)
- [ ] Same two tests, same controls, same seeds — now inside training
- [ ] Post-processing version kept only as an ablation
- [ ] Portability note: what changes when it moves to a real encoder

**Gate:** the integrated version reproduces the gain; if it only worked as post-processing, that is the
finding and M8 changes shape.

## M8 — Real encoder on GPU (blocked by A1)

- [ ] Encoder pinned: checkpoint, tokenizer, pooling, dimension; datasets SciFact + NFCorpus
- [ ] Arms A–E; ≥5 seeds screening, 10 for the final table; every pair reported
- [ ] `R`, both tests, all comparators at **equal budget** (B38, B30, relational/variance family)
- [ ] Environment block printed with every number; no cross-build claim
- [ ] Falsification checklist passed (`BENCHMARKS_AND_METRICS.md` §8)

**Gate:** the claim survives §2 of `PROTOCOL.md`. Otherwise the paper becomes the measurement result —
decided by data, not preference.

## M9 — Paper package (1 block after M8)

- [ ] Tables T1–T4 and figures F1–F3 (`BENCHMARKS_AND_METRICS.md` §9)
- [ ] Claims audit against the allowed/forbidden table (`LITERATURE_REVIEW.md` §7)
- [ ] Limitations: what is T1 (statistical) vs T2 (bitwise); what the proxy could not show
- [ ] Reproduction receipt: environment, hashes, commands, noise floor

**Gate:** every sentence in the abstract is traceable to a table row.

---

## Standing rules (apply to every milestone)

- The raw sphere is in every table, at its real rank.
- Test 1 and Test 2 are never merged into one number.
- No metric or control is dropped silently.
- Nothing is called novel without a 0–3 overlap score against `SOURCE_LEDGER.md`.
- Proxy results are never described as encoder evidence.
- The report at the end of each block carries: milestone status, results table, receipt.

## Status legend

`[ ]` open · `[~]` in progress · `[x]` done and gate observed · `[!]` blocked (name the blocker)
