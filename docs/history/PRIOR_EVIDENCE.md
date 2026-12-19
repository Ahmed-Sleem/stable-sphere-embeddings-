# PRIOR EVIDENCE — what was already tried, and why the families are closed

Condensed record of the earlier programme. **Originals are archived, not deleted** (paths in
`archive/MANIFEST.md`): the 307-line round history, the three study memos, the five addenda and the two
handoff documents. This file exists so that nobody re-runs a closed idea, and so that every number the
project still cites has a home.

Everything here is **CPU synthetic post-processing**, not encoder evidence. It established *what to
stop doing*, not what works.

---

## 1. The programme that ran (rounds 1–20 + genetic search)

**Question it answered:** can a fixed-matrix post-processor (landmark selection, Nyström reconstruction,
spectral power, calibration gates) make synthetic sphere geometry more reproducible?

| Stage | Idea family | Outcome |
|---|---|---|
| Rounds 1–2 | 20 variants of landmark selection (random, central, FPS, pivot, Nyström forms) | random/central are weak; kernel-pivoted selection beats them under small landmark budgets |
| Round 3 | cross-fitted consensus + shrinkage | consensus wins **by construction** (it averages the runs it is compared on) → rejected as a single-run method |
| Adaptive diagnostic | adaptive landmark count | failed by design |
| Rounds 4–6 | direct spherical-kernel tests, spectral power `p` | `p < 1` helps some mixture geometries, harms vMF-like ones; unsafe without a gate |
| Rounds 7–9 | disjoint-document Nyström + guardrails | guardrails become mandatory here; gains shrink when documents are truly disjoint |
| Rounds 10–11 | generalisation checks, vMF counterexamples | vMF-like geometry is the failure mode for landmark methods |
| Rounds 12–13 | merged selector + stopping rules | CV stopping failed on a known-rank sweep; noise-floor stopping underfits noisy data |
| Round 14 | merged selector + conservative gate | best synthetic balance, but gate can erase the gain |
| Rounds 15–20 | matched baselines, simplification, strict safety gates | **strict gates collapse to no-ops**; the population converges on "do nothing" |
| Genetic block G1–G5 | pivot/FPS/hybrid × fixed/CV count × power/gate | converged to strict-gate no-ops; **no candidate beat raw** |

**The holdout table that decided it** (`logs/landmark_genetic_holdout_baselines.log`, fresh seeds,
20 datasets/cell, order `[PIP, ρ, J@10, fidelity, class-NN]`):

```
RAW        .33264 / .88730 / .77039 / .23346 / .57736
Random-32  .33792 / .88469 / .76752 / .23741 / .57730
Central-32 .33846 / .88444 / .76710 / .23800 / .57715
best candidate (pivot + CV-noise-floor + strict) .33292 / .88710 / .77019 / .23367 / .57731
```

Raw wins on every axis. Loose-gate candidates looked ~6.3–6.4 % better on PIP during search but failed
guardrails in 3 of 16 morphology×drift cells and did not survive holdout.

**Why the loop converged to nothing (the lesson, not the excuse):** the fitness made "no guardrail
regression" dominate "make a gain", so safety-first variants scored best, and a safety-first variant is
a no-op. **A search cannot find a mechanism when the target has never been measured** — the proxy had no
measured `W`, so "improvement" had no scale. That is exactly what the new protocol fixes (`R = S/W`).

## 2. The 15-method screen (fixed-matrix transforms)

Fifteen historical ideas were re-run on one fixed 144-point synthetic challenge with 8 mock runs. Toy
metrics for the provisional top five (PIP / ρ / J@10 / ref-error / class-NN):

```
L9 leave-block-out ensemble      .34903 / .95934 / .77093 / .76837 / .34748
L5 perturbation-uncertain        .33759 / .96794 / .77443 / .91806 / .33993
L3 farthest-coverage landmarks   .33747 / .96917 / .78085 / .93339 / .35269
L4 perturbation-stable           .33819 / .96829 / .77986 / .96220 / .34288
L2 seeded-random landmarks       .33820 / .96904 / .78259 / .98063 / .34297
```

These were **provisional shortlist entries, never winners**: the toy reference is planted by
construction (optimistic bias), and the margins are not inferential. Reproducible via
`code/landmark_15_method_screen.py` → `logs/sphere_stability_proxy_audit.log`.

## 3. The second genetic block (corrected sign error)

An interim fitness had a **sign error** on class-NN (improvements subtracted instead of rewarded). That
ranking is discarded; the archived run is the corrected one. Corrected G5 leaders (PIP / ρ / J@10 /
fidelity / class-NN):

```
L3+L5 α=.99  .378 / .956 / .747 / .813 / .355
L9+L3 α=.97  .389 / .954 / .744 / .828 / .356
L9+L3 α=.95  .417 / .946 / .727 / .825 / .355
L3+L5 α=.95  .437 / .941 / .708 / .808 / .356
L9+L3 α=.93  .446 / .938 / .711 / .823 / .353
```

Interpretation: stronger tether (higher α) reduces toy run variability, which may simply reflect the
**planted common reference**. Not a real-model result; not a method claim.

## 4. Metric-logic validation (the part worth keeping)

The proxy's own unit tests, now folded into the protocol (§10) and required in every future run:
duplicate → PIP 0, ρ 1, J 1; orthogonal rotation → max Gram error `7.8e-16`; noise dose σ =
0/.02/.05/.1/.2/.4 → PIP 0/.151/.374/.713/1.204/1.578, ρ 1/.994/.966/.870/.582/.168, J@10
1/.898/.764/.556/.273/.110; collapse → PIP 0, ρ 1, J 1 but effective rank ≈ 1.0.

**The collapse control is the single most valuable artifact of the whole prior programme**: it proves a
stability-only score is gameable, and it is why rank/hubness/retrieval guardrails are non-negotiable.

## 5. The one real-encoder datum that exists

SciFact, seed 13, 512 anchors, proposed-method arm: Gram ρ `0.9999993396923914`, max abs Gram
difference `2.4455785751342773e-4`. **One pair, one configuration, no matching raw arm.** It suggests
near-replay for that arm and proves nothing about cross-seed dispersion. The referenced Kaggle encoder
code was never present in this workspace (gap A1).

## 6. Families that are closed (do not revive without new evidence)

| Closed | Why |
|---|---|
| weighted FPS×pivot hybrid | never beat pure pivoting; the score was an arbitrary knob |
| FPS-only | less reliable than kernel-pivoted selection |
| LBO (leave-block-out ensemble) | ensemble-of-runs: the same construction-as-advantage problem as consensus |
| multi-scale averaging | smoother but worse neighbourhoods |
| unguarded spectral power `p < 1` | helps some geometries, destroys others |
| consensus / shrinkage | wins by construction; not a single-run method |
| L10, L8 | below baseline in the unified screen |
| Procrustes as a method | removes the freedom we allow; diagnostic only |
| any "method" that is a fixed-matrix post-processor | not the generator; cannot be a stage-5 candidate |

## 7. What the prior programme got right (carried forward)

1. **Raw is a real baseline and it wins.** Put it at rank 1 when it wins.
2. **Guardrails before gains.** A stability number without rank/hubness/quality is meaningless.
3. **Matched challenges only.** Every method on the same points, runs, metrics and reference.
4. **Replay ≠ stability.** Same-seed replay and cross-seed dispersion are separate columns, forever.
5. **Holdout seeds untouched** during search.
6. **Novelty is a selection axis**, not a write-up claim.
7. **The proxy is a filter, not evidence.** It screens; it never validates.

## 8. Where the old material now lives

Column 1 is the **former** path (nothing there any more); column 2 is where it actually is.

| Former path | Now at |
|---|---|
| `docs/history/landmark_algorithm_history.md` (307 L, rounds 1–20, rolling top-5) | `archive/legacy/docs/history/landmark_algorithm_history.md` |
| `docs/studies/` — 3 memos (seeded-generator screen, 5-method bake-off, 15-method results) | `archive/legacy/docs/studies/` |
| `docs/protocol/` — 3 superseded protocol/master files | `archive/legacy/docs/protocol/` |
| `docs/handoff/` — previous agent handoff + older bundle README | `archive/legacy/docs/handoff/` |
| `docs/addenda/` — 5 addenda | `archive/legacy/docs/addenda/` |
| reorg + replay audit note | summarized in `docs/records/REPLAY_AUDIT.md`, original in `archive/legacy/docs/audits/` |
| 18 round/consensus/GA scripts, 28 logs, 3 result files | `archive/legacy/code/`, `archive/legacy/logs/`, `archive/legacy/results/` |

Frozen harness kept in `code/` for reproducibility only: `landmark_genetic_search.py`,
`landmark_genetic_holdout_baselines.py`, `spherical_landmark_round10.py`, `spherical_landmark_round14.py`
(the last two are imports of the first). They reproduce the table in §1 and are **not** to be extended.
