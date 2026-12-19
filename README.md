# Stable Sphere Embeddings

Do independently launched runs of a **sphere-constrained text encoder** (same data, same configuration,
different seed) produce materially different *geometry* — and can a training-time mechanism reduce that
difference without making the representation worse at retrieval?

This repository is the working record for that question: prior art, the frozen protocol, the baseline
menu, the local CPU harness, and the audit trail. **No result here is a paper result yet.**

---

## 1. The question in three lines

1. **Is it real?** Measure `R =` (spread across seeds) `/` (spread across same-seed replays). `R ≈ 1`
   means the seed changes nothing beyond numerical noise — and the premise is dead.
2. **Does it matter?** Measure the quality endpoint on the same runs. Stability that costs retrieval is
   a cost, not a win.
3. **Can we fix it?** Invent a mechanism that reduces `R` at equal budget, and beat the published
   top-tier comparators (REZE, ACL 2026; rank regularisation; relational and variance–covariance
   regularisers) — not merely beat "doing nothing".

Two things are deliberately kept apart, because the literature shows they move independently:
**geometry** (how the points sit relative to each other) and **usefulness** (retrieval/classification).

## 2. What makes this measurement defensible

- **The metric is the quotient, not the coordinates.** Cosine Gram matrices are invariant to rotation,
  reflection and hidden-unit permutation — exactly the freedoms a seed is known to explore. Whatever
  dispersion survives in Gram space is a difference in what the network *computes*, not in how it stores
  it. (`docs/research/INSTABILITY_EVIDENCE.md` §2)
- **The replay floor is measured, not assumed.** Same-seed runs differ on GPUs anyway (floating-point
  addition order), so every cross-seed number is reported against that floor.
- **Collapse cannot win.** A collapsed embedding trivially scores "perfectly stable"; effective rank,
  hubness and retrieval are printed every time.
- **Bitwise claims are banned** outside one pinned environment.

## 3. Layout

```
README.md                     ← you are here
MAP.md                        ← navigation + rules + prompt-library routing + precedence
docs/
  protocol/PROTOCOL.md        ← SINGLE SOURCE OF TRUTH: question, arms, two tests, metrics,
                                baseline policy, stage gates, genetic rules, report format
  design/EXECUTION_PLAN.md    ← stage order, per-stage tasks, gates, risk register
  research/                   ← prior art and the measurement design
    PROBLEM_FRAMING.md          normative framing: what the problem is/is not, R, glossary
    INSTABILITY_EVIDENCE.md     how instability is proven (designs, formulas, omissions)
    LITERATURE_REVIEW.md        themes, what each source does NOT show, claims we may/may not make
    SOURCE_LEDGER.md            39 sources: URL/DOI, maturity tag, venue tier, exact use
    BASELINE_CATALOGUE.md       ~45 baselines/comparators, cost, prior-art risk, slates L and F
    BENCHMARKS_AND_METRICS.md   datasets, metrics, statistics, environment contract, falsification
    GAP_AND_NOVELTY.md          the gap, the Q1 bar, prior-art overlap scoring for offspring
  history/PRIOR_EVIDENCE.md   ← rounds 1–20, both genetic blocks, closed families, lessons
  playbooks/                  ← ITERATIVE_CANDIDATE_SEARCH_PLAYBOOK.md (method-generation engine)
  records/                    ← AUDIT_AND_TODO, REPLAY_AUDIT, IMPLEMENTATION_LOG, CHANGELOG
code/                         ← the CPU harness + the frozen legacy scripts it still cites
logs/  results/               ← stdout and machine-readable records of the runs in code/
prompts/                      ← user-supplied general agent/research library (route, don't bulk-load)
archive/
  MANIFEST.md                 ← everything that left the live tree, and why (tracked)
  legacy/                     ← the superseded programme, tracked (1.2 MB); see the manifest
  dossier/                    ← legacy SPHERECAP dossiers: NOT included in this checkout
```

## 4. Where to start

1. `MAP.md` — reading order and the rules.
1b. `docs/design/MILESTONES.md` — **the walkable plan**: M0–M9, one gate each, current position.
2. `docs/protocol/PROTOCOL.md` — the binding protocol.
3. `docs/research/PROBLEM_FRAMING.md` — the framing every claim is checked against.
4. `docs/design/EXECUTION_PLAN.md` — what happens next and what blocks it.
5. `docs/history/PRIOR_EVIDENCE.md` — what was already tried (most of it failed; that is the point).
6. `docs/research/BASELINE_CATALOGUE.md` — the baseline menu the owner chooses from.

## 5. Where the project actually stands (2026-12-19)

| | |
|---|---|
| **Milestones M0–M9 with gates** (`docs/design/MILESTONES.md`) | **M0–M6 done, M7 next** |
| Literature, framing, baseline menu, measurement design | **done** |
| Repo cleaned; superseded programme archived with a manifest | **done** |
| The two tests frozen in code (geometry + usefulness, with `R`, standardised variant, controls) | **done** — `docs/records/M1_M2_RESULTS.md` |
| Plain baselines measured (raw sphere, random/central landmarks, replay) | **done** — raw wins 2 of 3 families; tables saved |
| Baseline slate (20 rows) + genetic campaign (10 gens) + ablation | **done** — `docs/records/M3_M4_RESULTS.md` |
| Final five mechanisms (holdout: −75 % PIP vs raw, −14 % vs prior-art combo) | **done**, proxy only |
| Owner's cutting-edge comparator slate (B38 REZE etc.) | **not done** — needs the encoder and a full read |

| Real encoder on GPU | **blocked: no sphere encoder in this repo** (gap A1) |

## 6. What is *not* here

- No real encoder, no GPU runs, no paper numbers. The local harness works on synthetic challenges; it
  filters ideas, it cannot validate them.
- No Kaggle experiment code. It would encode guesses about a mechanism that has not been chosen yet;
  the library's experiment-code prompt stays unused until a finalist exists.
- No claim that a deterministic post-processor is a stabilised generator. That family is closed
  (`docs/history/PRIOR_EVIDENCE.md` §6).

## 7. The one-paragraph honest version

Instability across seeds is documented for word, node and knowledge-graph embeddings, but — in the
sources searched — never for sphere-constrained text encoders with a measured replay floor, and never
with the symmetries quotiented out. Every mechanism we could name is already published, so the
contribution must be a genuinely new mechanism plus the measurement that shows it works. The most likely
outcome, given how much of the effect is rank and rogue-dimension movement, is a narrow, well-ablated
result. That is stated up front rather than discovered late.
