# PROTOCOL — single source of truth

**Version:** 2026-12-19 (rewritten for the current direction). **Status:** binding.
**Supersedes** (originals archived, not deleted — see `archive/MANIFEST.md`):
`sphere_geometry_stability_master_protocol.md`, `sphere_stability_master_protocol.md`,
`landmark_genetic_workflow.md`.

Read order before any work block: this file → `docs/research/PROBLEM_FRAMING.md` →
`docs/design/EXECUTION_PLAN.md` → `docs/research/BASELINE_CATALOGUE.md`.
Genetic cycles additionally require §8 and `docs/history/PRIOR_EVIDENCE.md`.

---

## 1. Research question

> **Q.** For a sphere-constrained text encoder trained on fixed data with a fixed configuration, how
> much run-to-run variation in the representation's *own geometry* survives after quotienting every
> known symmetry — and can a training-time mechanism reduce that residual without changing what the
> representation is good for?

Two sub-questions, both measurable before any method is invented:

- **Q1 (geometry).** `R = S / W` — between-seed dispersion over within-seed (replay) dispersion.
  `R ≈ 1` means there is no phenomenon; `R ≫ 1` justifies a method write-up.
- **Q2 (usefulness).** How much does the *quality* metric move across the same runs, and is any
  stability gain paid for by quality loss beyond the 1 % relative non-inferiority margin?

Definitions of the quantities, what they are **not**, and the mandatory glossary:
`docs/research/PROBLEM_FRAMING.md`.

**Target argument shape: method write-up** (owner's decision). A mechanism must beat the top-tier
comparators of §6 at equal budget — beating raw alone is not a result.

## 2. Claims

Allowed and forbidden claim language is tabulated in `docs/research/LITERATURE_REVIEW.md` §7.
Non-negotiable:

- No bitwise cross-seed or cross-machine claim (floating-point non-associativity; PyTorch's own
  contract). Bitwise equality is only claimed inside one pinned environment, with the config block of
  `docs/research/BENCHMARKS_AND_METRICS.md` §7 printed next to it.
- No "stability" claim without the measured replay floor `W`.
- No accuracy-as-evidence-of-stability claim (accuracy is stable while geometry moves — documented).
- No claim that deterministic post-processing of frozen vectors is a stabilised generator.

## 3. The challenge and the arms

**Freeze before comparing anything** (unchanged from the previous protocol, still valid):
one immutable challenge manifest — one dataset version with ordered IDs and checksums; one encoder
checkpoint/revision with tokenizer, preprocessing, truncation, pooling, normalisation, dimension; all
training settings (loss, batching, optimiser, steps, dropout, precision, init policy); code commit,
dependency versions, hardware, deterministic-kernel flags; saved matrices, IDs, hashes, seeds, logs,
output SHA-256. **No resampling between methods.** Candidate reference/anchor data is train- or
validation-only; test labels are never used for tuning.

**Arms — never pooled:**

| Arm | Seeds | Processes | Question answered |
|---|---|---|---|
| **A** | different | fresh | the phenomenon: ordinary run-to-run geometry variation |
| **B** | same | fresh | replay: does a seed pin the sphere? (gives `W`) |
| **C** | same | fresh, nondeterministic kernels left on | how much drift is kernel ordering |
| **D** | same list as A | fresh | candidate, paired by seed |
| **E** | same as B | fresh | candidate replay |

Reading rule: `B ≈ A` → no phenomenon. `C ≈ A` → drift is backend ordering, i.e. an engineering result,
not a method result. D is comparable only to A; E only to B.

## 4. The two tests (the user's decision, 2026-12-19)

### 4.1 Test 1 — geometry (the primary test)

**Design.** Fix data + configuration + budget. Run **N times, varying only the seed**. Compare **every
pair of runs** (not consecutive pairs) on the same ordered anchor set, with the metrics of §5.

**Output per metric.** Distribution over run pairs: mean, median, SD, min, max, bootstrap interval
(bootstrap at the **run** level, not the document level), plus the ratio `R = S / W`.

**Pass/fail.** Test 1 does not "pass"; it reports `R` and its interval. `R` with a CI excluding 1 is
the precondition for stages 4–5.

### 4.2 Test 2 — usefulness (the accuracy test)

**Design.** On the same runs, measure the quality endpoint(s) that the representation is supposed to
serve:

| Level | Endpoint | Where it applies |
|---|---|---|
| Local proxy (CPU, now) | class-neighbour purity on synthetic labels; clean-reference fidelity | proxy only, never a final result |
| Real (after A1) | held-out retrieval on **SciFact** and **NFCorpus**: nDCG@10, Recall@100, plus MRR | the write-up endpoint |
| Real, secondary | alignment/uniformity (S14) and hubness skew (S20) as described in §5 | guardrail context |

**Reported quantity.** For each arm: mean quality, spread over runs (`SD`), and the **paired change vs
the raw baseline** with an interval. A candidate is eligible only if the paired change is within
**1 % relative non-inferiority** on every endpoint. A stability gain that costs more than 1 % relative
quality is a loss, and is reported as a cost curve, not as a win.

**Why a separate test is mandatory.** The literature's signature result is that aggregate quality can
stay flat while individual predictions and geometry move (S03, S05). A single "stability" number would
hide both halves of that sentence; the two tests keep them separate and make the trade visible.

## 5. Metric suite

### 5.1 Primary (decisive)

| Symbol | Definition | Better |
|---|---|---|
| **PIP** | `mean_{i<j} ‖G_i − G_j‖_F / ‖G_ref‖_F`, `G = X Xᵀ` on the anchors | lower |
| **ρ** | Spearman rank correlation of the upper triangles of `G_i`, `G_j` | higher |
| **J@10, J@50** | mean k-NN Jaccard over anchors, k = 10 and 50 | higher |

`G` = cosine/unit-norm Gram on the fixed anchor set. Rationale (§2 of
`docs/research/INSTABILITY_EVIDENCE.md`): `G` is a complete invariant of the configuration modulo
orthogonal transformation, so these metrics are automatically blind to rotation, reflection and
hidden-unit permutation — i.e. they measure only the part no allowed symmetry can absorb.

### 5.2 Guardrails (mandatory, printed every time)

Effective rank / spectrum (collapse, S33) · hubness skew `S_Nk` (S20) · class-NN purity where labels are
meaningful · clean-reference fidelity · runtime and memory · finite/unit-norm checks.

**Standardised variant is mandatory** (S32): recompute PIP/ρ/J on z-scored dimensions as well as raw.
If the raw and standardised conclusions differ, the raw number was a rogue-dimension artefact and the
standardised one is reported as primary with a note.

### 5.3 Replay diagnostics (never a stability claim)

Output SHA-256, max absolute vector difference, row order, finite/unit-norm assertions, and the
Procrustes-aligned coordinate error. Procrustes removes exactly the freedom we allow; it is a
diagnostic, never a headline.

### 5.4 Adopted measurement protocols (owner's decision, 2026-12-19)

The three studies the owner selected are adopted as **instrument donors**. Their designs are merged into
our tests; they are not re-run as separate papers.

| ID | Adopted from | What we take | Where it lands |
|---|---|---|---|
| **P1** | Word embeddings, NAACL 2018 (S02) | nearest-neighbour **overlap** as the stability statistic, with **k swept** rather than fixed; per-item stability viewed as a distribution, not one number | J@k at k = 5/10/20/50, plus a per-anchor stability histogram |
| **P2** | Node embeddings, 2021 (S03) | the full instrument set: **aligned cosine** (diagnostic), **k-NN Jaccard at k = 20**, **second-order cosine**, and the **stable core** idea for the quality side | §5.3 diagnostic, J@20 in the primary table, second-order cosine as a secondary metric, stable-core analogue = *fraction of anchors with identical top-k neighbourhoods across runs* |
| **P3** | KG embeddings, 2026 (S05) | **source isolation**: vary one stochastic source at a time; **Space-Overlap@K** as the overlap statistic | arms A/C plus a per-source breakdown (init, order, negatives, dropout, kernel) and Space-Overlap@10 |
| **P4** | our addition | PIP + Gram-ρ + the **standardised variant** + `R = S/W` | the headline numbers |

Rule: a metric may be added, none may be dropped silently. If a metric is dropped for a run, the report
says which and why.

## 6. Baseline slate

**The raw sphere is a method baseline, not a control only** (owner's decision, 2026-12-19): *ordinary
sphere embeddings with no edit and no method* sits in the method table at its measured rank and is the
reference for every delta. It appears in every generation and every report.

Mandatory controls: raw sphere (B00) · same-seed replay (B01) · collapsed embedding (B02) · global
rotation (B03) · random landmarks (B04) · central landmarks (B05) · noise-dose calibration (B06).

Owner-chosen comparators, when the stage allows: **B38 REZE (ACL 2026)** = the newest top-tier method ·
**B30 rank regularisation** · B31–B33 relational/variance-covariance family · B39 standardisation ·
B11/B17 whitening family · B46 permutation-alignment sanity check.

Full menu with cost, prior-art risk and CPU-now vs needs-encoder:
`docs/research/BASELINE_CATALOGUE.md`. Slates **L** (lean, CPU-now) and **F** (full, after A1) are
defined there.

## 7. Stage order and gates

Fixed by the owner. A stage does not start until the previous gate is met; details and checklists:
`docs/design/EXECUTION_PLAN.md`.

| Stage | Work | Gate to leave the stage |
|---|---|---|
| **0** | repository, framing, literature, baseline menu | ✅ done (this file) |
| **1** | fix the two tests in code (geometry + usefulness), add the standardised variant, `R`, and the controls | tests reproduce the archived proxy numbers within 1e-12 and the collapse trap is caught |
| **2** | run the plain baselines: raw sphere, random/central landmarks, replay | a filled table with `R` and quality deltas, on the CPU proxy |
| **3** | owner picks cutting-edge comparators from the catalogue | the chosen slate is written into §6 |
| **4** | invent and evolve our own mechanisms: genetic loop §8, on CPU | best candidate beats the §6 comparators under the §8 eligibility rules |
| **5** | real-encoder experiment (Kaggle-class), full protocol in a pinned environment | a defensible method write-up, or a documented negative result |

**A1 blocker (unchanged):** the repo has no real sphere encoder. Stages 1–4 run on the CPU proxy; stage
5 needs the owner to supply the encoder or approve a substitute. A proxy result is never presented as
encoder evidence.

## 8. Genetic loop (frozen numbers)

Population **10** → survivors **5** → exactly **5 documented offspring** per generation → **5
generations per block**. Every generation: 10 configurations tested on the same paired seed set against
the fixed baselines; the other 5 leave the active pool (archived, never deleted).

**Eligibility (frozen):** ≥ **5 % relative PIP gain**, ρ and Jaccard drop ≤ **.01**, fidelity worsening
≤ **.05** absolute, class-NN drop ≤ **.03**; quality non-inferiority per §4.2. Thresholds are
toy-calibrated for the proxy and must be re-derived before any stage-5 claim.

**Rules that stay:**

- Baselines are always evaluated and ranked at their real position — including above candidates.
- Raw/no-op never gains rank from "safety coverage": it is marked *no change*.
- Search seeds and holdout seeds are disjoint; the holdout is never used for selection.
- Every candidate carries a **prior-art overlap score** (`docs/research/GAP_AND_NOVELTY.md` §3); the
  highest-overlap method is culled first **even if it wins**.
- Every candidate is labelled **post-processing-only** or **integrated into training**. Only integrated
  methods can advance to stage 5; post-processing screens ideas but is not a candidate.
- Never force a winner. If nothing beats the baselines with quality preserved, that is the result.

## 9. Report format (every progress response)

**Line 1 is always the milestone status** — see `docs/design/MILESTONES.md` (read at the start of the
block, updated at the end of it). Then the table, ranked on measured evidence:

| Rank | Method (baseline/candidate) | Simple procedure | Test 1: cross-seed geometry (`R`, PIP, ρ, J@10) | Replay (arm B) | Test 2: quality delta | Guardrails (rank, hubness, cost) | Evidence scope |
|---|---|---|---|---|---|---|---|

Plus a **receipt**: scope, files opened/skipped, commands, checks run, diff scope, assumptions, gaps.
`not measured` is used instead of inventing a value.

## 10. Status and known data (carry forward, do not pool)

- **A1:** no real encoder in the repo. Everything below is CPU proxy or one historical datum.
- **Historical same-seed replay datum (not proof):** SciFact, seed 13, 512 anchors — Gram ρ
  `0.9999993396923914`, max abs Gram difference `2.4455785751342773e-4`. One pair, one configuration.
- **Proxy baseline (144 points, 8 mock runs):** PIP `1.6215926835684429`, ρ `0.2894328536836247`,
  J@10 `0.1709821428571429`. Same seed reproduced exactly (max abs diff 0, SHA-256 recorded).
- **Holdout baseline table** (`logs/landmark_genetic_holdout_baselines.log`), order
  `[pip, ρ, J@10, fidelity, class-NN]`: RAW `[0.33264, 0.88730, 0.77039, 0.23346, 0.57736]`,
  RANDOM32 `[0.33792, …]`, CENTRAL32 `[0.33846, …]` — raw wins on every axis.
- **Metric-logic controls (kept, they are the test suite's own unit tests):** duplicate → PIP 0, ρ 1,
  J 1; orthogonal rotation → max Gram error `7.8e-16`, PIP `5.0e-16`; noise dose σ = 0/.02/.05/.1/.2/.4 →
  PIP 0/.151/.374/.713/1.204/1.578, ρ 1/.994/.966/.870/.582/.168, J@10 1/.898/.764/.556/.273/.110;
  collapse → PIP 0, ρ 1, J 1 but effective rank ≈1.0.
- **Reproducibility caveat:** metrics reproduce to ≤1e-15 across NumPy builds; 6 of 10 `output_sha256`
  values did not. Bitwise claims require a pinned interpreter/LAPACK.
- **Correction on record:** an interim GA utility had a sign error on class-NN; the ranking built on it
  is discarded and all archived GA numbers are from the corrected run.
- Prior rounds, the 15-method screen and every closed family: `docs/history/PRIOR_EVIDENCE.md`.

## 11. Do-not list

- Do not reinterpret the aim as clustering, as post-processing of frozen vectors, or as the *legacy*
  meaning of "cross-seed robustness" (robustness of clustering quality across seeds).
- Do not revive the closed families (weighted FPS×pivot hybrid, FPS-only, LBO, multi-scale averaging,
  unguarded spectral power, consensus shrinkage, L10, L8, Procrustes-as-method) without new evidence.
- Do not equate a new name, a new acronym or a GA-found coefficient with novelty.
- Do not run genetic cycles, Kaggle jobs or new experiments unless asked.
- Do not edit archived logs, results, the manuscript, or an old claim to tidy a story.
- Do not claim Kaggle portability for a post-processing proxy, and do not treat the toy reference
  geometry as a real teacher.
