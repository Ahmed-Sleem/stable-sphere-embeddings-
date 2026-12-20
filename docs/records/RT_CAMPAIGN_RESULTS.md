# RT CAMPAIGN — the genetic search on the calibrated test, and the law it found

**Date:** 2026-12-19 · **Branch:** `arena/a942f4b3` · **Status:** 5 generations run, holdout validated, and the
search's own objective turns out to be one-dimensional. One decision is now with the owner (§7).

Milestone line: **M8 open (real encoder, verdict negative) · local instrument validated (Spearman +0.969)
· RT campaign: 10 → 5 → 5 offspring × 5 generations · holdout passed · no mechanism beats prior art.**

---

## 1. How the population was chosen

By mechanism, not by the old scores — the old scores came from an instrument that is 74 % an initialisation
artefact (`CALIBRATION_RESULTS.md` §4). Each of the ten is one field of `probes/rt_engine.py:Cfg`, i.e. one
intervention *inside* the fine-tune, which is the only place the run-to-run variance exists:

| mechanism | field | prior-art overlap (PROTOCOL §8) |
|---|---|---|
| trust region toward the pretrained identity (3 strengths) | `wd_pre` ∈ {0.01, 0.05, 0.20} | **3** — L2-SP / proximity regularisation (Li et al. 2018) |
| smaller step at equal compute | `lr = 1e-4` (200 steps, as everyone) | 0 — not a mechanism, a step size |
| Polyak / EMA weight averaging | `ema = 0.9` | **3** — SWA (Izmailov et al. 2018) |
| batch decorrelation (2 strengths) | `cov_reg` ∈ {0.1, 1.0} | 2 — VICReg / Barlow Twins |
| a third view, two extra contrastive terms | `views = 3` | 1 — multi-view InfoNCE |
| Gaussian feature noise | `noise = 0.20` | 2 — input augmentation |
| rank-constrained map | `clip_r = 128` | 2 — spectral/rank constraint |

**Equal compute throughout**: every candidate takes the same 200 Adam steps with the same batch and the
same data. Nothing is allowed to win by training less — early stopping is a budget change, not a
mechanism, and is not a candidate.

Baselines are evaluated at their real position: `raw`, `standardise`, `whiten` (degeneracy control),
`abtt1` (all-but-the-top), `clip128`, and **`no fine-tune`** — the pretrained features, which have zero run
variance by construction and price what the fine-tune is for.

## 2. The five generations (search: agnews + trec, seeds 11–14)

All ten initial candidates were eligible (≥ 5 % relative PIP gain, class-NN drop ≤ 0.03, nDCG within 1 %,
rank ≥ 75 % of raw). Survivors by generation:

| gen | survivor (leader) | PIP | gain | class-NN | nDCG@10 | overlap |
|---|---|---|---|---|---|---|
| 1 | `noise_020` | 0.0739 | +71.2 % | 0.647 | 0.678 | 2 |
| 2 | `lr_low` | 0.0512 | +80.0 % | 0.647 | 0.677 | 0 |
| 3 | `lr_low` = `g2_x1` | 0.0512 | +80.0 % | 0.647 | 0.677 | 0 |
| 4 | `g3_x2[lr_low·views + noise_020·views]` | **0.0234** | **+90.9 %** | 0.648 | 0.680 | 2 |
| 5 | same | 0.0234 | +90.9 % | 0.648 | 0.680 | 2 |

Baselines on the same cells: raw 0.2565 / 0.637 / 0.671 · standardise 0.2410 / 0.463 / 0.372 · whiten
0.0000 / 0.253 / 0.258 · abtt1 0.2059 / 0.610 / 0.397 · clip128 0.3061 / 0.636 / 0.505.
Full table: `results/tables/rt_generations.csv`, log `logs/rt_campaign.log`.

**Holdout — corpus `reuters`, seeds 15–16, never used in selection:**

| | holdout PIP | gain | class-NN | nDCG@10 |
|---|---|---|---|---|
| raw | 0.1499 | — | 0.874 | 0.897 |
| `g3_x2` (winner) | **0.0170** | **+88.7 %** | 0.876 | 0.896 |
| `g4_m2[lr_low·steps]` | 0.0300 | +80.0 % | 0.875 | 0.896 |
| `wd_pre_005` | 0.0932 | +37.8 % | 0.875 | 0.896 |
| [baseline] standardise | 0.1608 | — | 0.692 | 0.701 |
| [baseline] abtt1 | 0.1203 | — | 0.875 | 0.885 |

So the campaign did what was asked: **it beats the baseline, by 88.7 % on a corpus and a seed pair it never
saw, with class-NN up and nDCG@10 flat.** Now the part that matters more than the number.

## 3. The law: PIP is a function of drift, and nothing else

`probes/rt_drift.py` measures, for each configuration, how far its runs moved from the pretrained
representation, and compares that with PIP:

    drift(cfg) = mean over runs and anchors of (1 − cos(Z_run, X_pretrained))
    Spearman(PIP, drift) = **+0.987** over 14 configurations; log-log slope **0.53**
    (figure: `results/figures/rt_drift_law.png`, table `results/tables/rt_drift.csv`)

Fourteen mechanisms, four orders of magnitude of PIP, one curve. **The campaign's ranking is not a ranking
of ideas; it is a ranking of how much each idea shrank the movement.** `lr_low`, `noise_020`, `wd_pre` and
the winner are the same intervention written four ways, and the trivial limit of the curve is
`no fine-tune` (drift 0, PIP 0).

## 4. Why that is worse than it looks: the fine-tune was buying nothing

On the unsupervised objective the runs were fine-tuned with, the pretrained features are *already better
than the fine-tuned ones*:

| | PIP | class-NN | nDCG@10 | Recall@100 |
|---|---|---|---|---|
| no fine-tune | 0 (by construction) | **0.648** | **0.681** | 0.428 |
| raw (200 unsup steps) | 0.2565 | 0.637 | 0.671 | 0.459 |

Fine-tuning moved the geometry by 26 % of its own scale and *lost* quality. Stabilising such a run is a
contest to see who can move least, which is why the campaign's winner is essentially "move least with
extra steps". A stability method is only meaningful where the training run **earns** its movement.

## 5. The recipe that earns it — and what stability costs there

Give the same fine-tune a signal (supervised contrastive on the **train** labels; PROTOCOL §3 allows
train/validation reference data, test labels are never touched):

| recipe | PIP | class-NN | nDCG@10 | Recall@100 |
|---|---|---|---|---|
| unsupervised base | 0.2565 | 0.637 | 0.671 | 0.459 |
| **supervised base** | 0.1774 | **0.714** | **0.732** | **0.633** |
| no fine-tune | 0 | 0.648 | 0.681 | 0.428 |

Now the ten mechanisms, at equal compute, against the supervised base (`results/tables/rt_frontier.csv`,
figure `results/figures/rt_frontier.png`):

| mechanism | PIP | gain | class-NN | nDCG@10 | verdict |
|---|---|---|---|---|---|
| **`wd_pre_005`** (trust region 0.05) | **0.1647** | **+7.2 %** | 0.709 (−0.005) | 0.728 (−0.004) | **ELIGIBLE** |
| `wd_pre_020` | 0.1506 | +15.1 % | 0.695 | 0.716 | out — nDCG −2.2 % |
| `lr_low` | 0.1106 | +37.6 % | 0.668 | 0.697 | out — class-NN −0.046, nDCG −4.8 % |
| `wd_pre_001` | 0.1742 | +1.8 % | 0.713 | 0.731 | out — gain < 5 % |
| `ema_090` / `cov_reg_01` / `cov_reg_10` / `three_views` | 0.176–0.179 | −1.0 … +0.9 % | 0.711–0.715 | 0.730–0.732 | out — no effect |
| `noise_020` | 0.3647 | −105.6 % | 0.665 | 0.692 | out — actively harmful |
| `clip_map_128` | 0.2907 | −63.9 % | 0.655 | 0.677 | out — harmful |

One admissible point out of ten, worth **−7.2 % PIP for −0.4 % nDCG**, and it is the classical trust region
(overlap 3, L2-SP). Everything that buys more stability buys it in accuracy, at roughly the exchange rate
the drift law predicts.

## 6. What this means for the method hunt

The search now has a well-posed objective it did not have before:

> **A mechanism is real if it sits *below* the drift curve at the same accuracy** — i.e. if it reduces PIP by
> more than the movement it removes would predict. Define the residual
> `e = log PIP − (a + b·log drift)` with the fitted `b = 0.53`; a candidate earns the name only if `e < 0`
> with a paired interval that excludes 0, and its accuracy is non-inferior.

None of the ten does that. That is the finding, and it is a clean one: **on a fine-tune that earns its keep,
every classical stabiliser (EMA, decorrelation, extra views, noise, rank constraints, step size) moves
along the same frontier, and the only admissible mechanism is prior art.** A method write-up needs a mechanism
that shifts the frontier, not one that walks along it.

Which leaves two honest routes, both of which are the owner's call:

1. **Search for a frontier-shifting mechanism.** The natural place to look is anything that makes the
   *solution* better determined rather than the *path* shorter: sharper or harder contrastive objectives,
   more negatives (a memory queue), self-distillation from the run's own converged solution, or training
   two runs and distilling their agreement into a third. Each is testable in ~15 min on this instrument and
   the acceptance test is now precise (§6, `e < 0`).
2. **Take the measurement write-up.** The two results already in hand are publishable as they stand: (i) a
   fine-tune that moves the geometry by 26 % of its scale while quality is unchanged (the S03/S05 signature,
   measured on a real encoder with a 10⁻⁶ replay floor); (ii) the drift law, which says stability metrics
   are tracking distance travelled, not a property of the representation — and that all ten classical
   stabilisers are one knob.

If route 1 is chosen, the supervised recipe becomes the study's setting, which means **the GPU leg has to
be re-run once with a supervised fine-tune** (one Kaggle hour) so the local and GPU instruments stay
aligned. That is a real cost and it is why the decision is being put rather than taken.

## 7. Limits

- The instrument is the calibrated one (`CALIBRATION_RESULTS.md`): TF-IDF→SVD features, 4/5/5 classes,
  900/350/120 slices, 4 search seeds, 2 holdout seeds, one width. It reproduces the GPU *ordering*
  (Spearman +0.97) and every delta's sign, not absolute PIP.
- The supervised recipe has not been run on the GPU. Everything in §5 is local, and §6 says why that
  matters.
- The drift statistic is measured against the *pretrained features of the same corpus*, i.e. it assumes
  the pretrained representation is a meaningful anchor. That is exactly the assumption a fine-tune is
  supposed to test, and it is stated rather than hidden.
- Five generations × five offspring is a small search; it did not visit objectives, only regularisers and
  augmentations — that is route 1's job.
- Class-NN/recall are label-judged retrieval on a disjoint anchor pool through a fitted linear extension,
  not a downstream benchmark.

## 8. Reproduce

```bash
python3 probes/rt_campaign.py --generations 5   # ~6.5 min: population, 5 generations, holdout
python3 probes/rt_drift.py                      # ~2 min: the drift law over 14 configurations
python3 probes/rt_frontier.py                   # ~5 min: both recipes x 10 mechanisms
python3 probes/rt_figures.py                    # the two figures from the committed CSVs
```
