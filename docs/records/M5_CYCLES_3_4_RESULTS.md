# Cycles 3 and 4 — spectrum exchange, the guardrail drift, and the method

**2026-12-19.** Detail record for the two genetic cycles that produced the method. The science is in
`docs/paper/PAPER.md`; this file is the campaign bookkeeping.

---

## Cycle 3 — `m6_campaign3.py` (10 generations, 100 evaluations, ~157 s)

**Hypothesis entering the cycle.** Cycle 2 showed that truncating the consensus Gram buys stability and
spends effective rank. If the *spectrum* is the stable part (the decomposition in the paper says 95–100 %
of the variation is rotation), then the spectrum can be handed back to the data without losing the gain.

**New atoms.** `spectrum_mode` (native/frame/blend/tail/flat/raise), `spectrum_param`, `spectrum_avg`,
`spectrum_tail`, `clip_rel`, `eig_soft`, `head_init`.

**Outcome.** The population collapsed onto one genotype: 6 heads, `gram^1.2`, `clip 10`, `blend 0.6` →
**holdout 0.0497** (best of any cycle to date). But its low-rank-world effective rank was **2.01** against
a holdout threshold of **2.024** — it passed the search-seed guardrail (1.996) and failed the holdout one.

**What we learned.** The search was not cheating; the *rule* was unstable. `0.75 × raw rank` is computed
against a random reference, and that reference moves 1.5 % between seed sets. Any candidate sitting on the
boundary inherits the flip.

**Measured dead ends in this cycle:** `spectrum_avg` (averaging the frame spectrum over augmented copies)
flattens it and costs 0.015 (0.067 vs 0.052); `head_disagreement probe` clipping keeps far too few
directions (class-NN 0.90, rank 1.45 at τ = 0.01); `clip_rule="frame"` (r from the data's own rank) is
worse at every data draw tested and spends more rank; `eig_soft` and `spectrum_mode="raise"` are no better
than plain exchange.

## Cycle 4 — `m6_campaign4.py` (10 generations, 100 evaluations, ~152 s)

**The one change.** Selection uses `rank ≥ 0.80 × raw rank` instead of 0.75 — a safety margin that never
looks at the holdout. The frozen 0.75 rule is still reported on both seed sets.

**Result.** Converged on **SPEX**: 6 heads × 1 step, `clip 10`, `spectrum_mode="frame"`, no sharpening
(the search found that sharpening is overwritten by the exchange, so `gram^1.2 … gram^3` all give
arithmetically identical results — 0.051161 to 15 digits).

| | search | holdout |
|---|---|---|
| PIP | 0.0545 | **0.0512** |
| vs prior-art combo | −30.1 % | **−27.1 %** |
| vs raw sphere | −78.4 % | **−78.9 %** |
| rank (min family) | 2.13 (thr 2.00) | 2.14 (thr 2.02) |

Every guardrail passes on **both** seed sets: ρ 0.9974, J@10 0.8357, class-NN 0.9515, fidelity 0.098,
hubness 0.561.

## Reproducibility note

The first version of these campaigns was **not** byte-reproducible: many genomes are arithmetically
identical and therefore tie exactly on PIP, and a ~1e-16 jitter in the BLAS reduction re-ordered the tied
rows, which changed who survived and made the whole genealogy diverge. Fixed by (a) breaking ties in the
sort by genome name and (b) giving nudged offspring a unique name so the per-name result cache cannot
return a stale embedding. After the fix, two consecutive runs of `m6_campaign4.py` produce identical JSON
(verified). Cycle 2's log was already identical before the fix.

## Final five (holdout)

| method | PIP | vs combo | arithmetic |
|---|---|---|---|
| N5_pure10_p12 | 0.0512 | −27.1 % | `gram^1.2, clip 10, frame` |
| S01_c4g1_merge_n1_n2 | 0.0512 | −27.1 % | same arithmetic |
| S01_c4g2_merge_n1…n5 | 0.0512 | −27.1 % | `gram^1.62` — overwritten, same arithmetic |
| S01_c4g10_merge_n1_n2_n3 | 0.0512 | −27.1 % | `gram^1.8` — overwritten, same arithmetic |
| N1_pure10 | 0.0512 | −27.1 % | `clip 10, frame` |

All five are the same method. That is a fact about the search, not a result: with a well-behaved family,
merge and crossover have nothing left to combine.
