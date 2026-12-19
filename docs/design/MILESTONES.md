# MILESTONES — the walkable plan

> **Read this file at the start of every work block, and update the status boxes at the end of it.**
> It is the progress tracker. Detail and thresholds live in `docs/protocol/PROTOCOL.md` and
> `docs/design/EXECUTION_PLAN.md`. Where a number appears below it is a reminder, not the source — the
> protocol wins in any disagreement.
> A milestone is closed only when its **gate is observed passing** — never because it was "started".

**Current position: M0–M6 ✅ · cycles 2–4 ✅ · method paper drafted ✅ · M8 (real encoder) ⚠️ opened
2026-12-19: premise verified, method does **not** transfer — see `docs/records/KAGGLE_ENCODER_RESULTS.md`**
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

## M1 — Freeze the two tests in code ✅ done (2026-12-19)

- [x] Test 1 runner: PIP, Gram-ρ, J@10/20/50, second-order cosine (P2), Space-Overlap@10 (P3),
      per-anchor overlap histogram (P1), **all pairs** of runs
- [x] **Standardised variant** (z-scored dims) computed and printed beside raw
- [x] **`R = S / W`** with a run-level bootstrap interval
- [x] Test 2 runner: class-NN purity + clean-reference fidelity, paired delta vs raw, with the retrieval
      slot (nDCG@10, Recall@100, MRR) stubbed for the GPU stage
- [x] Controls wired in: duplicate · rotation · noise dose σ∈{0,.02,.05,.1,.2,.4} · collapse ·
      random landmarks · central landmarks
- [x] Seed lists frozen in the file header (search vs holdout, disjoint)

**Gate:** the archived proxy numbers reproduce to ≤1e-12 **and** the collapse control is flagged
ineligible. If a control can win, the harness is not ready.
**Observed 2026-12-19 — PASS.** `code/m1_two_tests.py`; archived anchor PIP 1.6215926835684429 /
ρ 0.2894328536836247 / J@10 0.1709821428571429 reproduced with **zero delta**; collapse → effective rank
1.0000000000, `eligible = false`; duplicate PIP 0, rotation ≤ 4.3e-16, noise dose monotone; the harness is
reproducible (two processes → byte-identical JSON). Receipts: `logs/m1_gate_receipts.log`.
Two defects were fixed on the way and are recorded in `docs/records/M1_M2_RESULTS.md` §7.

## M2 — Measure the plain baselines ✅ done (2026-12-19)

- [x] Raw sphere (no method, no edit) — every pair
- [x] Replay arm → `W`
- [x] Cross-seed arm → `S` → **first honest `R`** for the proxy
- [x] Random-landmark and central-landmark controls at their measured ranks
- [x] One table, one receipt, reproducible

**Gate:** the table exists and the first `R` is written down — including if `R ≈ 1`.
**Observed — PASS, with the floor caveat made part of the result.** `W_exact` = 0 exactly (bit-identical
replays) → `R` *undefined*, written as undefined. `W_across_paths` ≈ 1e-8 → `R` ≈ 4.6e6–5.6e6, which
means **"spread is far above every floor this machine can build"**, *not* "R is five million". Raw beats
random- and central-landmark selectors on 2 of 3 families on every axis; the G2 near-tie is explained by
rank loss and flagged. Tables: `docs/records/M1_M2_RESULTS.md`; CSVs in `results/csv/`.

## M3 — Comparator intake ✅ done on the proxy side (2026-12-19)

- [x] **A 20-row baseline slate measured and saved** — raw, budget ladder (2×, 6×), data-frame init,
      seed/per-run sources removed, full batch, grad accumulation, EMA, heads, standardisation,
      whitening, spectral gate, bagged frame, frame shrinkage, both landmark families, the frozen M1
      anchor, the prior-art combination, and the "every source removed" floor.
- [x] Each row priced in gradient passes and split into **runs-on-CPU-proxy** (all of the above) vs
      **needs-encoder** (B38 REZE and the other real comparators — not yet runnable here).
- [ ] ⚠️ B38 REZE / B30 still not read in full and not implemented. **This remains open**; the slate
      above is the honest local bar, not the owner's comparator set.
- [ ] ⚠️ A1 route still undecided (encoder not supplied; no substitute approved).

**Gate (partially met):** every *local* comparator has a cost, an owner and an implementation path —
yes. The owner's real comparators do not yet. `docs/records/M3_M4_RESULTS.md` §2, §8.

## M4 — Method slate ✅ done (2026-12-19)

- [x] 10 atomic mechanisms specified *and implemented* as training-pipeline interventions (bagged frame,
      two-view consistency, 4-bit quantisation, rank-6 target, augmentation-averaged target, denoised
      init, three heads, lr annealing, augmentation-averaged frame, the pca+EMA reference individual)
- [x] Each carries a prior-art overlap score 0–3 in `code/m4_campaign.py` (`OVERLAP` table)
- [x] Each is integrated-in-training except the two screening atoms (spectral gate), which are labelled
      post-processing and are barred from advancing
- [ ] ⚠️ Cull-highest-overlap-first was **not** applied as written; utility ranking with an overlap
      penalty was used instead, and the deviation is recorded (see `M3_M4_RESULTS.md` §8.2)

**Gate: met** — 10 specs exist with overlap scores and the bar they must beat (0.0780).

## M5 — Genetic loop, cycle 1 ✅ done (2026-12-19, ten generations)

- [x] The 10 specs implemented and run under one frozen harness and one frozen work budget
- [x] All tested on the paired search seeds against the slate
- [x] 5 survive, 5 archived, exactly 5 documented offspring per generation (merge/crossover/fix/
      mutate/inject), full lineage archived
- [x] **Ten** generations run (owner's instruction; protocol says five) + one refinement pass
- [x] Holdout seeds 900–907 untouched until the final step

**Cycle 2 (2026-12-19, ten more generations):** new *geometric* atoms (eigen-clip, Gram-mean
aggregation, gauge-aligned head averaging, Gram sharpening, row scaling) plus bounded mutation. Only the
**eigen-clip** earned its place. Clean result on the holdout with every guardrail passing: **0.0625 vs
the 0.0702 prior-art bar (−10.9 %) and 0.2424 raw (−74.2 %)**. The stronger 6-head + clip variant reaches
0.0519 (−26.1 %) but spends ~25 % of the low-rank world's effective rank and **misses the rank guardrail
by 1.2 %** — reported, not laundered. Detail: `docs/records/M5_CYCLE2_RESULTS.md`.

**Cycles 3–4 and the paper (2026-12-19):** the search converged on **SPEX — spectrum exchange**: keep the
top-10 directions of the six-head averaged Gram, replace their eigenvalues with the data frame's own
profile, re-embed. Holdout **0.0512 vs the 0.0702 prior-art bar (−27.1 %), 0.2424 raw (−78.9 %)**, every
guardrail passing on **both** seed sets, ρ/J@10/class-NN/fidelity all improved. The method exists because
the variation was *measured* to be 95–100 % subspace rotation rather than spectrum (§3 of the paper).
Full draft: **`docs/paper/PAPER.md`** (+ `docs/paper/figures/`). Robustness: **12 data draws — 11/12 better, mean paired gain 20.2 %** (worst −3.3 % at ds 71, where the
data's own spectrum is flat; identical under r = 9/10/11, so it is the draw not the knob), all budgets 2–12,
all 9 size cells, three output dimensions, four placebo controls and a bootstrap CI [15.1, 24.0] %.
**Final exam (never-seen tests):** the advantage scales with draw noise exactly as the variance-reduction
story predicts (+49 % → −1.6 % as η goes 0.01 → 0.08); a new heavy-tailed world is an outright loss (−8.8 %)
and a new nested world is the largest win (+66.5 %). Both are reported, and §8.5 settles the rank rule. Cycle record: `docs/records/M5_CYCLES_3_4_RESULTS.md`.

**Gate: met for the proxy; the paper is a draft and claims no encoder evidence.** The campaign's own best was 0.0757 vs the prior-art bar
0.0780 (+3 %) and it **stalled for eight generations**. The breakthrough came from the M6 ablation, not
from breeding: exchanging steps for heads at constant compute. Final five on holdout: 0.0603–0.0612 vs
bar 0.0702, raw 0.2424. Diversity collapsed to three genotypes — recorded, not hidden.

## M6 — Ablation and the mechanism's story ✅ done (2026-12-19)

- [x] Leave-one-out on the winner: data-frame init +0.1488, EMA +0.0270, two-view consistency +0.0023,
      frame denoise 0.0000 (inert — dropped from the claim)
- [x] Guardrails under ablation: ρ, class-NN, rank and hubness all stay at or better than raw
- [x] Source attribution: the mechanism attacks the **per-run draw and the initialisation**, i.e. the
      two sources it cannot switch off; it is blind to the batch-order component
- [ ] ⚠️ The PIP-vs-quality figure is not drawn yet (the numbers are in
      `results/csv/m4_mechanism_curve.csv`); it belongs with M7

**Gate: met** — the active ingredient is identified: variance averaging over independent short runs,
not longer training and not iterating averaging alone.

## M7 — Training-integrated implementation (1–2 blocks, CPU) — next (blocked on A1 for real data)

- [ ] Re-implement the winner as a **training-time** term (differentiable toy sphere encoder on CPU)
- [ ] Same two tests, same controls, same seeds — now inside training
- [ ] Post-processing version kept only as an ablation
- [ ] Portability note: what changes when it moves to a real encoder

**Gate:** the integrated version reproduces the gain; if it only worked as post-processing, that is the
finding and M8 changes shape.

## M8 — Real encoder on GPU (opened 2026-12-19, partially met, verdict negative)

- [x] Encoder pinned: `all-MiniLM-L6-v2`, mean pooling, 384-d, unit-norm; **three** corpora (20-Newsgroups,
      AG News, emotion) on disjoint train/anchor/query slices — *not* SciFact/NFCorpus, which remain open
- [x] 15-arm slate including the prior-art combination, the gauges, the degeneracy control and five SPEX
      variants; 6 seeds per dataset, every pair reported (`results/csv/kaggle_encoder_arms.csv`)
- [x] `R = S/W` with a **measured** floor (`W ≈ 1.5e-6`) and both tests on every arm; equal compute budget
- [ ] ⚠️ Comparators B38 (REZE) and B30 still not run — see A-blocker in `AUDIT_AND_TODO.md`
- [x] Environment block printed with every number; no cross-build claim
- [ ] ⚠️ Falsification checklist only partly run (`BENCHMARKS_AND_METRICS.md` §8): the rank allowance and
      the usefulness bound passed, the "gain must be positive" clause **failed** — which is the result
- [x] **The local test is calibrated against the GPU run (2026-12-19):** `code/realtext_lab.py` runs the
      GPU runner's own arms on real corpora and reproduces the verdict — Spearman **+0.969** over 15 arms,
      spex −raw **+1.28**, standardise −0.02, whitening lowest PIP with the worst class-NN. The old proxy's
      advantage is decomposed (74 % init artefact / 16 % EMA / 10 % ensemble+clip) and the 2×2×2 ladder
      shows the reversal is not a data effect. `docs/records/CALIBRATION_RESULTS.md`
- [x] **The genetic search was re-run on the calibrated test (2026-12-19):** population chosen by
      mechanism, equal compute, 5 generations, holdout on an unseen corpus + unseen seeds — winner
      **−88.7 % PIP** with class-NN up. But `rt_drift.py` shows the ranking is drift (ρ = +0.987), the
      unsupervised fine-tune buys no quality, and under a supervised fine-tune only one of ten mechanisms
      is admissible (−7.2 % PIP / −0.4 % nDCG, prior art). `docs/records/RT_CAMPAIGN_RESULTS.md`
- [!] **The method does not transfer:** pooled paired ΔPIP vs raw **+0.96** [0.78, 1.08], worse on all three
      datasets, no usefulness gain. Coordinate standardisation (−0.072) is the only arm that beats the
      encoder on both axes. Mechanism and the two honest routes forward: `KAGGLE_ENCODER_RESULTS.md` §6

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
