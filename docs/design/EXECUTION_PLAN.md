# EXECUTION PLAN — stages, tasks, gates

The rules live in `docs/protocol/PROTOCOL.md`. This file is the **detailed plan**.
**The walkable version with status boxes is `docs/design/MILESTONES.md` — read that one at the start of
every block.** This page holds the task-level detail behind each stage; the order is the owner's and is
not negotiable.

```
0 repository + framing + literature + baseline menu      ✅ done
        ↓
1 fix the two tests (geometry, usefulness) on CPU         ✅ done — M1
        ↓                                                 gate: reproduces archived numbers, catches the collapse trap
2 run the plain baselines (raw sphere, random/central, replay)   ✅ done — M2
        ↓                                                 gate: table with R and quality deltas
3 owner picks cutting-edge comparators                    ⚠️ local slate done, B38 REZE still open
        ↓                                                 gate: slate written into PROTOCOL §6
4 invent + evolve our own mechanisms (genetic loop, CPU)  ✅ done - 10 gens, 5 finalists
        ↓                                                 gate: a candidate beats the comparators under frozen eligibility
5 real encoder on Kaggle (pinned environment, full protocol)   ← blocked by A1
```

---

## Stage 0 — done

| Task | State |
|---|---|
| Literature, source ledger, venue tiers (39 sources) | ✅ `docs/research/` |
| Corrected problem framing + stability ratio `R` | ✅ `docs/research/PROBLEM_FRAMING.md` |
| Baseline menu (~45 rows, tiered, cost + prior-art risk) | ✅ `docs/research/BASELINE_CATALOGUE.md` |
| Measurement manual (datasets, metrics, statistics, env contract) | ✅ `docs/research/BENCHMARKS_AND_METRICS.md` |
| Genetic loop + eligibility numbers in one place | ✅ `PROTOCOL.md` §8 |
| Repo cleaned, archived, single source of truth | ✅ this pass |

## Stage 1 — fix the two tests (CPU, local, now)

Deliverable: `code/` runs both tests on the fixed proxy challenge and prints one table.

- [ ] **Test 1 (geometry).** Pairwise over all runs: PIP, Gram-ρ, J@10, J@20, J@50, second-order cosine
      (P2), Space-Overlap@10 (P3), plus per-anchor overlap histogram (P1).
- [ ] **Test 2 (usefulness).** Class-NN purity and clean-reference fidelity on the proxy; the paired
      delta vs raw with an interval. Structure the code so the real retrieval endpoints (nDCG@10,
      Recall@100, MRR) drop into the same slot at stage 5.
- [ ] **Standardised variant** (z-scored dimensions) computed alongside raw — mandatory (S32).
- [ ] **`R = S / W`** computed from arms A and B, with a bootstrap interval at the run level.
- [ ] **Controls wired into the same runner:** duplicate, rotation, noise dose σ ∈ {0, .02, .05, .1, .2,
      .4}, collapse, random landmarks, central landmarks.
- [ ] **Freeze the seed lists:** search seeds and holdout seeds disjoint and written into the file header.

**Gate:** re-running the frozen harness reproduces the archived proxy numbers to ≤1e-12, and the
collapse control is flagged as ineligible (it must never be able to win). Until then, no baseline
comparison is meaningful.

## Stage 2 — the plain baselines

Deliverable: one table of `raw sphere (no method)`, random landmarks, central landmarks, and the replay
arm, each with `R`, the geometry metrics, and the quality delta.

- [ ] Raw sphere rows for every run pair; `W` from the replay arm.
- [ ] Noise-dose calibration so that a "5 % improvement" has a meaning (B06).
- [ ] A first honest answer to Q1 on the proxy: is `R` above 1, and by how much?

**Gate:** the table exists, it is reproducible, and the raw sphere is at its measured rank (it is
expected to win — that is a finding, not an embarrassment).

## Stage 3 — the owner's cutting-edge slate

Deliverable: the chosen comparators written into `PROTOCOL.md` §6 and priced.

- [ ] Owner confirms the slate (L / F / custom) and answers the four open questions in
      `BASELINE_CATALOGUE.md`.
- [ ] Separate "runnable on CPU proxy" from "needs the real encoder" — most of the Q1 comparators
      (B30, B38) are training-time and cannot be honestly evaluated on the proxy.
- [ ] Decide the A1 route: supply the encoder, or approve a documented substitute.

**Gate:** every comparator in the slate has a cost estimate and a named implementation path.

## Stage 4 — our own mechanisms (genetic loop, CPU)

Deliverable: a population that has been through five generations without a rules violation.

- [ ] 10 candidates, each with a prior-art overlap score (cull the highest first).
- [ ] Top 5 survive, 5 documented offspring per generation, 5 generations per block.
- [ ] Election only under the frozen eligibility rules; holdout seeds untouched.
- [ ] Every candidate labelled post-processing / integrated.

**Gate:** a candidate beats the §6 comparators with quality non-inferiority, **or** the honest negative
result is written up. No forced winner.

## Stage 5 — the real experiment (Kaggle-class GPU)

Deliverable: the method paper's evidence, or the documented reason there is none.

- [ ] Encoder pinned (checkpoint revision, tokenizer, pooling, dimension); datasets SciFact (5,183 docs
      / 300 queries) and NFCorpus (3,633 / 323).
- [ ] Arms A–E, ≥5 seeds screening then 10 for the final table; every pair reported.
- [ ] Retrieval endpoints inside the same code slot as stage 1's quality test.
- [ ] Environment block printed with every number (`BENCHMARKS_AND_METRICS.md` §7); no cross-build claim.
- [ ] Comparators from stage 3 at equal budget, including the top-tier ones.

**Gate:** the paper's claims pass §2 of `PROTOCOL.md` and the falsification checklist of
`BENCHMARKS_AND_METRICS.md` §8.

---

## What is deliberately *not* in this plan

- No Kaggle code yet: the winning mechanism is not known, and the code would encode guesses. The
  library's experiment-code prompt stays unused until stage 4 produces a finalist.
- No new method families before the baselines are measured: the last search converged to near no-ops
  precisely because the target was never measured first.
- No claim that the proxy transfers. Stage 5 exists because it does not.

## Risk register (short)

| Risk | Where it bites | Mitigation |
|---|---|---|
| `R ≈ 1` on the real encoder | stage 5 | the plan already allows the measurement/negative outcome; do not pre-commit to a method |
| Drift is kernel ordering | stages 2 and 5 | arm C is run first; if it explains the effect, the paper changes shape honestly |
| Proxy gains vanish on the real model | stage 4→5 | only training-integrated candidates advance; post-processing is screened out |
| A comparator turns out to be unimplementable at equal budget | stage 3 | it is excluded with a written reason, not silently dropped |
| Novelty objection at review | stage 4 | prior-art score per candidate; the top-overlap method is culled every generation |
