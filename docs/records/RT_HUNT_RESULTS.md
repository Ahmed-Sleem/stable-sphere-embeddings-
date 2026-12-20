# RT HUNT — ten genetic cycles, the winner it produced, and the test that disqualified it

**Date:** 2026-12-19 · **Branch:** `arena/805a2add` · **Instrument:** the calibrated local test
(`probes/realtext_lab.py` features, `probes/rt_engine.py` fine-tune), supervised recipe, **equal compute
6,400 sample-passes** (200 steps × batch 32) for every arm unless stated.

**Verdict in one line: the search found a large raw-PIP winner (temperature annealing, −49.6 % search /
−43.0 % holdout, accuracy *up*) and the confound test then showed its disagreement reduction is exactly what
its own geometry predicts (residual +0.03 to +0.09 dex, not below the surface). So: no method winner under
the bar. What survives is a compute-efficiency claim (≈1.9× fewer sample-passes to the same geometry and
accuracy) and a much better measurement law (two coordinates, R² 0.955 instead of 0.641).**

---

## 1. What the cycles were asked to find

`GAP_AND_NOVELTY.md` §4 and `PROTOCOL.md` §8 set the bar: a candidate must beat the baseline at equal budget
**and** pay no hidden price (accuracy, nDCG, effective rank). This campaign adds the test the previous one
(`RT_CAMPAIGN_RESULTS.md`) showed was needed: a candidate must also beat the *drift law* — reduce PIP by more
than the movement it removes would predict — because the last campaign's winner was a monotone function of
"how little the fine-tune moved".

Two searches were run, twenty cycles in total:

| run | population (10, chosen by mechanism) | cycles | output |
|---|---|---|---|
| **v1** | 3 annealing strengths, prototype loss, Gram distillation, memory queue, hard negatives, big batch, output averaging, anneal+prototype | 10 | `results/raw/rt_hunt_v1.json` |
| **v2** (refinement) | the v1 winner past the bound it hit, its sharp-end neighbours, and the axes the guard and the near-misses pointed at (lr, queue, prototype, batch) | 10 | `results/raw/rt_hunt_v2.json` |

Loop shape as instructed: 10 tested → 5 survivors → 2 crossovers + 2 mutations + 1 explorer → repeat.
Selection on `agnews` + `trec`, seeds 11–13; holdout `reuters`, seeds 15–16, never used for selection.
Prior-art overlap scored 0–3 per candidate and overlap-3 culled first (`rt_hunt.py:OVERLAP`).

Two search mechanics were fixed after v1 exposed them:

- **duplicate genotypes.** Uniform crossover of near-identical parents returns a parent, so v1 spent 6 of its
  10 slots re-measuring genotypes it already had (31 distinct genotypes over 100 slots). v2 requires every
  child to be a new genotype (31 → **44 distinct**, 10/10 distinct per cycle in the middle generations) and
  memoises by genotype, so no compute is paid twice for one config.
- **bound saturation.** v1's winner sat on the top of the `temp` bound (0.30), so v2 searched past it
  (`temp` up to 1.0, `temp_end` down to 0.002).

## 2. What the search produced

Supervised base (the reference for every gain below): **PIP 0.1809 · drift 0.4158 · class-NN 0.714 ·
nDCG@10 0.732 · Recall@100 0.632 · effective rank 139.**

| | mechanism | search PIP | gain | holdout PIP | holdout gain | class-NN (search / holdout) | nDCG (search / holdout) | rank |
|---|---|---|---|---|---|---|---|---|
| **v1 winner** | `temp` .30 → .005, linear, lr 4e-4 | 0.0912 | **−49.6 %** | 0.0730 | **−43.0 %** | .736 / .933 (base .714 / .921) | .752 / .945 (base .732 / .936) | 133 |
| **v2 winner** | `temp` .30 → .002, linear, lr 6e-4 | 0.0651 | **−64.0 %** | 0.0543 | **−57.6 %** | .763 / .944 | .777 / .958 | 119 |
| v1 runner-up | `temp` .20 → .010 | 0.1100 | −39.2 % | 0.0855 | −33.3 % | .732 / .931 | .749 / .943 | 134 |

Both winners pass every PROTOCOL §8 gate on the search corpora, with accuracy **higher**, not merely
non-inferior. On the holdout corpus the v1 arm passes every gate (class-NN .933, nDCG .945, rank 91 vs 102);
the v2 arm's accuracy is higher still but its **effective rank falls to 74 vs 102 = 0.73×**, just under the
0.75× floor — see §8, which re-fits the arm inside the guard rather than relaxing it. On the unsupervised recipe the v1 winner also
transfers (PIP 0.2726 → 0.1299, −52.3 %, class-NN flat at 0.637); the v2 winner less so (−30.0 %), because
its learning-rate change is tuned to the supervised signal.

Everything else in the slate was either inert or harmful at equal compute: prototype loss +5.0 % (ineligible
by 0.0 points), Gram distillation −0.3 %, memory queue +0.5 %, hard negatives +0.1 %, output averaging
**−46.1 %**, large batch **−74.6 %** (fewer, bigger steps at the same sample count).

**Two rank-guard near-misses are load-bearing and are kept in the record**
(`results/raw/rt_hunt{_v1,_v2}.json`): annealing with lr 8e-4 reaches PIP 0.0652 with class-NN **0.787** and
nDCG 0.794 — better than the v2 winner on accuracy — but effective rank 102 (0.73 × base), which the protocol
culls; v2's `g9_m1` variant goes further (class-NN 0.808, rank 66). The mechanism trades rank for accuracy at
high step size, and the guard is what stops that from being sold as a win.

## 3. The test that disqualified the winner

`probes/rt_anneal.py` first showed the effect is *dynamic*, not an endpoint artefact:

| arm | PIP | drift | class-NN | nDCG | effective rank |
|---|---|---|---|---|---|
| base (T .05 constant) | 0.1809 | 0.416 | .714 | .732 | 139 |
| sharp only (T .005 constant) | 0.1805 | 0.417 | .714 | .733 | 139 |
| soft only (T .30 constant) | 0.2208 | 0.301 | .728 | .745 | 136 |
| **anneal up** (.005 → .30) | 0.2510 | 0.044 | .671 | .699 | 146 |
| anneal linear (.30 → .005) | 0.0912 | 0.575 | .736 | .752 | 133 |
| anneal cosine (.30 → .005) | **0.0825** | 0.618 | .739 | .754 | 131 |
| anneal, late jump (soft until 75 %) | 0.1416 | 0.481 | .737 | .755 | 133 |
| anneal, sharp by halfway | 0.1121 | 0.554 | .739 | .752 | 132 |
| anneal + batch 64 (equal samples) | 0.2528 | 0.281 | .725 | .741 | 138 |
| anneal + batch 128 (equal samples) | 0.2593 | 0.059 | .702 | .725 | 143 |

Read-outs: the endpoint alone does nothing (sharp ≈ base); reversing the direction fails on both axes
(PIP worse *and* accuracy worse); the ramp must be gradual and must run to the end (a late jump and an early
finish both lose); and the gain dilutes as the batch grows (like-for-like **+49.6 % → +20.0 % → −3.7 %** at
bs 32/64/128), which is what a gradient-noise story predicts.

But `probes/rt_confound.py` then mapped a surface with **no annealing in it at all** — a learning-rate grid, a
step-budget grid and a batch grid, 13 configurations — and fitted

```
log10 PIP = 1.593 + 0.407 · log10 drift + 1.549 · log10 gram_std        R² = 0.955   (no-anneal surface)
log10 PIP = −1.103 − 0.580 · log10 drift                               R² = 0.641   (drift only)
```

The annealing arms sit **above** that surface, not below it:

| arm | PIP | predicted from its own geometry | ratio | residual |
|---|---|---|---|---|
| anneal linear (.30→.005) | 0.0912 | 0.0852 | 1.07× | **+0.029 dex** |
| anneal cosine (.30→.005) | 0.0825 | 0.0678 | 1.22× | **+0.085 dex** |
| anneal + lr 6e-4 (.30→.002) | 0.0651 | 0.0536 | 1.21× | **+0.084 dex** |

Surface residual spread is 0.057 dex, so a real mechanism needed **≤ −0.115 dex**. Every annealing arm is
positive. Their low PIP is what their own movement (drift 0.42 → 0.69) and their own flattened contrast
(gram_std 0.038 → 0.016) already imply. **The winner is a trajectory, not a mechanism.**

`probes/rt_residual.py` then screened the whole engine against the same surface — 22 configurations, every
mechanism in `Cfg`, equal compute. Best residual anywhere: **+0.019 dex** (trust region, wd_pre 0.02), i.e.
nothing reaches the threshold. The worst offenders are informative: rank clipping (+0.247 / +0.279 dex, 4–5 σ)
is *more* seed-dependent than its geometry predicts, as is input noise (+0.158) and output averaging (+0.153)
— the slate's "stabilisers" are unstable once the confound is controlled.

## 4. Why this is a measurement result, not a dead end

1. **PIP is a convergedness measure.** With drift and Gram contrast you predict seed disagreement to 4.5 % of
   its log-range, across arms that share no mechanism. Disagreement is not an independent failure mode
   sitting beside the geometry; it *is* the geometry, and a fine-tune that has landed is one that agrees with
   itself. That reframes the write-up's phenomenon section: report PIP as a cheap convergence diagnostic with a
   calibration curve, not as a "robustness score" to be maximised.
2. **The drift–PIP relation is not a power law, it is a hump.** On the budget curve (base, 1,600 → 19,200
   sample-passes) PIP goes 0.195 → **0.357** (peak at 3,200) → 0.276 → 0.181 → 0.104 → 0.077 → 0.057: seeds
   disagree *most* at intermediate training, where each run has moved enough to differ but not enough to
   agree. The committed campaign fit slope +0.53 on the rising branch; the surface fit gives −0.580 because
   it samples the falling branch. **Both numbers were honest and neither was the law.** The two-coordinate
   fit is the one that holds on both branches, and it is what a measurement write-up should report.
3. **A method claim still exists, on compute.** `probes/rt_isocompute.py` measured budget curves for the plain
   recipe and for annealing. At the campaign budget annealing lands on the geometry the plain recipe needs
   about twice the budget to reach:

   | quantity | annealed at 6,400 passes | plain recipe needs | ratio |
   |---|---|---|---|
   | PIP 0.0825 | 6,400 | 12,159 | **1.90×** |
   | class-NN 0.739 | 6,400 | 11,698 | **1.83×** |
   | nDCG@10 0.755 | 6,400 | 12,221 | **1.91×** |

   Paired bootstrap at 6,400 passes (run pairs for PIP, seed × corpus cells for accuracy):
   anneal ΔPIP **−0.0985** [−0.1382, −0.0599], Δclass-NN **+0.0250** [+0.0188, +0.0281], ΔnDCG
   **+0.0220** [+0.0175, +0.0272]; anneal + lr 6e-4 ΔPIP **−0.1266** [−0.1752, −0.0793], Δclass-NN
   **+0.0474**, ΔnDCG **+0.0452**. All intervals exclude zero. Annealing adds no operations: same steps,
   same batch, same data, one multiplicand per step.
4. **Mechanistic reading, offered as a hypothesis and not as a result.** A sharp temperature early makes each
   step's gradient depend on a few seed-specific nearest neighbours; a soft start averages over many, so
   different seeds solve the same coarse problem and sharpening only refines a shared geometry. The ablations
   are consistent with it (direction, gradualness, batch dilution) but two predictions failed: finishing the
   sharpening early is *worse* than spreading it over the whole run, and the seeds' weight matrices end up
   *further* apart, not closer (map Δ .158 → .210) while their Gram structure agrees more. So the story is
   "shared relational structure, not shared weights", and it stays a hypothesis.

## 5. Where this leaves the write-up's two strands

**Method strand.** No winner. The honest statement is: *on this instrument, seed disagreement cannot be
reduced at fixed geometry by any of the 22 mechanisms tested, and the one large raw win is a compute effect.*
A method write-up can still be built on the compute claim (§4.3) at the price of a weaker headline, and it needs
three things before submission: (a) the GPU/real-encoder re-run of the iso-compute curve (the whole study is
numpy-emulated 384-d TF-IDF/SVD features, and A22 already warns the absolute numbers do not transfer), (b) a
comparator row against a top-tier method (B38 REZE / B30) at equal budget, which `GAP_AND_NOVELTY.md` §4
requires and this block did not do, and (c) a decision on whether "1.9× fewer passes to the same geometry" is
a contribution the venue will accept without a stability story attached.

**Measurement strand.** Strong and ready. It has: the instrument (calibration Spearman +0.969), the phenomenon
(six seeds, three corpora, PIP 0.25–0.45), the two-coordinate law (R² 0.955), the hump that explains why
earlier single-slope fits disagreed, the confound test itself as a method for the field (any stability claim
should be checked against a geometry surface), and a negative result with an exact threshold.

## 6. Threats to validity

- **One instrument, six units.** 3 search seeds × 2 corpora, plus 2 holdout seeds × 1 corpus. Bootstrap
  intervals are reported, but they resample few units; treat 0.02-level PIP differences as noise (A22).
- **No mechanism is a resolution-limited claim.** Surface residual sd is 0.057 dex ≈ ±6 % in PIP. A mechanism
  smaller than that would not have been detected; the screen is a null result at a stated resolution, not a
  proof of impossibility.
- **The surface is empirical, not derived.** `drift` and `gram_std` are both outputs of the same run, so the
  fit is descriptive. It is a confound control, not a theory of PIP.
- **Annealing interacts with the other knobs.** The v2 winner changed lr as well as the schedule; the
  separation is reported (`lr 6e-4 alone 0.1175 · annealing alone 0.0912 · both 0.0651`, base 0.1809) and no
  claim is made that annealing alone would reach the v2 number.
- **Rank guard sensitivity.** Two better-accuracy variants were culled on effective rank. If the owner wants
  them in the write-up, the guard has to be re-argued, not quietly relaxed.

## 7. Artefacts

| what | where |
|---|---|
| hunt v1 / v2 (JSON + generations CSV) | `results/raw/rt_hunt_v1.json`, `rt_hunt_v2.json`; `results/tables/rt_hunt_generations_v{1,2}.csv` |
| hunt logs (every cycle line) | `logs/rt_hunt_v1.log`, `logs/rt_hunt_v2.log`, `logs/rt_hunt_run{,_v2}.log` |
| mechanism ablations | `results/raw/rt_anneal.json`, `results/tables/rt_anneal.csv`, `logs/rt_anneal.log` |
| confound test + surface fit | `results/raw/rt_confound.json`, `results/tables/rt_confound.csv`, `logs/rt_confound.log` |
| residual screen (22 configs) | `results/raw/rt_residual.json`, `results/tables/rt_residual.csv`, `logs/rt_residual.log` |
| iso-compute curves + bootstrap | `results/raw/rt_isocompute.json`, `results/tables/rt_isocompute.csv`, `logs/rt_isocompute.log` |
| figures | `results/figures/rt_anneal_confound.png`, `rt_isocompute.png` |
| code | `probes/rt_hunt.py`, `probes/rt_anneal.py`, `probes/rt_confound.py`, `probes/rt_residual.py`, `probes/rt_isocompute.py` |

Reproduce, in order (~13 min on CPU): `python3 probes/rt_hunt.py --generations 10` →
`python3 probes/rt_hunt.py --generations 10 --pop refine --tag v2` → `python3 probes/rt_anneal.py` →
`python3 probes/rt_confound.py` → `python3 probes/rt_residual.py` → `python3 probes/rt_isocompute.py`.
`rt_confound.py` must run before `rt_residual.py`: the screen reads its fitted coefficients.

---

## 8. The full-baseline leaderboard (the bar the catalogue actually sets)

The comparison above used the plain same-recipe fine-tune as the reference. `BASELINE_CATALOGUE.md` says that
is not the bar, so `probes/rt_leaderboard.py` puts every catalogue row **and the write-up's own methods** on the
same instrument, with one metric path and one budget:

- **8 encoders**, each at 6,400 sample-passes: `B00_pretrained` (zero passes, limit row), `B00_sup_plain`,
  our two annealing arms, `B30_rank_reg` (training-time rank reduction, Jung et al.), `B31_relational`
  (RKD-style distillation to the frozen Gram), `B32_vicreg` (covariance regularisation), `B34_ema`;
- **15 second-stage rows**: `raw`, `B10_centering`, `B11_whiten`, `B12_abtt4`, `B12_abtt8`,
  `B39_standardise`, `B11b_clip128`, and the write-up's own `combo`, `spex_b1`, `spex_rel`, `spex_h1`,
  `raw_pca`, `spectral_r`, plus the two gauge controls — the head-training arms are `arm_slate()` /
  `apply_arm()` from `probes/spex_kaggle.py`, reused unchanged at width 128.

**120 rows. Best catalogue row: the plain fine-tune with no second stage at all** (PIP 0.1809, class-NN .714,
nDCG .732, rank 139). Nothing in the catalogue beats it *soundly*:

| catalogue row (on the plain encoder) | PIP | verdict |
|---|---|---|
| `B11_whiten` | **0.0000** | **collapse trap** — every run whitens toward the identity Gram; class-NN falls to .247, rank 331. Flagged, never ranked |
| `B10_centering` | 0.1545 | unsound: nDCG .548 → .715 territory, i.e. it buys PIP with retrieval |
| `B12_abtt4` / `abtt8` | 0.2515 | worse than doing nothing, nDCG drops |
| `B39_standardise` | 0.1813 | equal to raw on PIP, worse on nDCG |
| `B30_rank_reg` (train-time) | 0.2944 | worse than base: rank clipping *increases* seed disagreement here (4.3 σ above the geometry surface) |
| `B31_relational` | 0.1814 | inert (+0.3 %) |
| `B32_vicreg` | 0.1819 | inert |
| `B34_ema` | 0.1845 | inert, class-NN −.025 |
| `combo` (write-up) | 0.4158 | loses on PIP and nDCG |
| `spex_b1` / `spex_rel` / `spex_h1` (write-up) | 1.4479 / 0.5372 / 1.4743 | the frozen genome destroys the geometry at width 128 — the A16 finding, reproduced on this slate |

**Our arms against that bar (search corpora):** `ours_anneal_lr6` 0.0543 (**70 % lower** than the best
catalogue row) with class-NN +.047 and nDCG +.045, rank 116 — passes every search gate. Two controls confirm
the metric: `gauge_rot` / `gauge_perm` reproduce `raw` exactly (0.0543 / 0.0825), so the instrument ignores
movement it is supposed to allow.

**But the holdout demotes it:** on `reuters` with seeds 15–16, `ours_anneal_lr6` reaches PIP 0.0446 (−65 %)
with class-NN .945 and nDCG .957, and effective rank **74 vs the base's 102 = 0.73×** — under the 0.75×
floor. The simpler `ours_anneal` (lr 4e-4, T .30 → .005) is sound there (rank 91 = 0.89×, PIP 0.0689, −46 %).

**Where the annealing advantage does not hold** (like-for-like, ours vs base under the *same* second stage):
ours wins in 7/15 rows on the v1 arm and 8/15 on the refined one — but loses under `B10_centering`,
`B12_abtt8`, `B39_standardise`, `raw_pca`/`spectral_r`, `spex_rel` and `spex_h1`; pooled ΔPIP over rows
**+0.047 [−0.011, +0.114]**, i.e. no universal advantage. The sharpest fact in the table: **coordinate
standardisation wipes the annealing gain out** (`B39_standardise`: ours 0.3025 vs base 0.1813). If the gain
lived in the *directions* the runs settle on, a per-coordinate z-score would leave it intact; it does not.
That is independent, second evidence — alongside the geometry surface of §3 — that this arm moves scale and
shape, not the relational structure.

## 9. The guard-fitting refinement (no new mechanisms, budget unchanged)

`probes/rt_refine.py` sweeps only the two knobs that pushed the rank down — `lr` ∈ {4e-4, 5e-4, 6e-4} ×
`temp_end` ∈ {.005, .010, .020, .040} — with the budget, corpora, seeds, metric path and thresholds
unchanged, under a rule declared before the run: sound on search (class-NN ≤ .03 drop, nDCG within 1 %,
**rank ≥ 0.90×** — tighter than the protocol's 0.75 because the point is to survive a second corpus), then
lowest PIP; the top three go to the holdout.

| setting | search PIP | gain | rank× | holdout PIP | holdout gain | holdout rank× |
|---|---|---|---|---|---|---|
| lr 4e-4, .30→.005 | 0.0825 | −54.4 % | 0.94 | 0.0689 | −46.2 % | 0.89 |
| **lr 5e-4, .30→.010** | **0.0660** | **−63.5 %** | **0.90** | **0.0538** | **−58.0 %** | **0.82** |
| lr 6e-4, .30→.002 (v2 winner) | 0.0543 | −70.0 % | 0.84 | 0.0446 | −65.2 % | 0.73 ✗ |

**New candidate: `lr = 5e-4`, `T` .30 → .010, cosine.** It beats the best catalogue row by 63.5 % on the
search corpora and 58.0 % on the holdout, with class-NN .751 → .941 and nDCG .766 → .954, and it passes the
rank guard on both. It still wins only where the second stage is `raw` or `clip` (§8), and it is still a
geometry/compute effect rather than a stability mechanism (§3).

## 10. Verdict of this block

- **The bar is now the full catalogue, not the plain recipe**, and nothing in the catalogue is a sound
  competitor on this instrument: the best catalogue row *is* the plain fine-tune, the write-up's own SPEX family
  loses badly at width 128, and whitening's perfect PIP is the collapse trap.
- **A guard-fitting candidate exists**: lr 5e-4, T .30 → .010, cosine — 63.5 %/58.0 % lower PIP than the best
  catalogue row on search/holdout, accuracy up, rank inside the guard on both. This supersedes the v2 winner,
  which fails the holdout rank guard.
- **It is still not a stability mechanism**: the geometry surface (§3), the standardisation wipe-out (§8) and
  the rank/accuracy trade (§9) all say the same thing — the arm changes where the fine-tune lands and how
  fast, not how reproducible the landing is.
- **Fair-budget accounting**: every encoder row pays 6,400 sample-passes; the write-up's head arms are charged
  separately and identically on every encoder, so no row wins by spending more.

Artefacts: `probes/rt_leaderboard.py` → `results/raw/rt_leaderboard.json`, `results/tables/rt_leaderboard.csv`,
cached search stage `results/cache/rt_leaderboard_search.json`; `probes/rt_refine.py` →
`results/raw/rt_refine.json`, `results/tables/rt_refine.csv`; logs `logs/rt_leaderboard.log`,
`logs/rt_refine.log`. Reproduce: `python3 probes/rt_leaderboard.py --stage both` (≈5 min) then
`python3 probes/rt_refine.py` (≈2 min).
