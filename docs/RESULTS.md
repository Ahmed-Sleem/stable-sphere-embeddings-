# Results — the evidence trail

Every probe, what it asked, what it returned, and what it got wrong. Full tables are in
[`results/tables/`](../results/tables/) and the per-arm records in [`results/raw/`](../results/raw/); every number below
is read from one of those files.

All GPU numbers: `all-MiniLM-L6-v2`, 2×T4, 3 seeds (11/12/13), 150 steps × batch 32, split 3000 train / 600
anchor / 150 query, real corpora.

## The probes at a glance

| probe | question | answer |
|---|---|---|
| **A** | is there an optimum temperature, and what does a wrong one cost? | T = 0.05 → 0.713 class-NN; the "adaptive" arm was an anneal in disguise |
| **B** | does the ordering effect grow with budget? | yes, then it humps and decays |
| **C** | step size | confounded with drift; the confound became the finding |
| **D** | variance-reduction levers | EMA/ordering/Polyak inert; replay floor W ≈ 1.5e-6 |
| **E** | which lever is a real stabiliser at matched drift? | sharpening: **+16.3 %** PIP, **+0.019** class-NN |
| **F** | does the quality cliff exist? | no cliff; **annealing is dominated by a constant soft T**; PIP = 1.29·drift^0.45 (R² .994) |
| **G** | the 6-temperature catalogue | quality saturates for **T ≤ 0.02**; **T = 0.10 is a hole**; the headline matched pair |
| **H** | does it replicate on three corpora? | **yes, 3/3** — the claim this repository exists for |
| **I** | does a scale-relative temperature help? | **void** — two calibration errors, see below |
| **L** | does the harmony rule transfer to a corpus it was never fitted on? | **NO** — and it says exactly why: the rule lands on the spread floor (6 % off the ladder minimum) but cannot see the quality axis, which **reverses sign** on a 980-row training set |
| **J** | do the questions survive a corpus picked for headroom? | **flat corpus** (spread 0.017) but the **largest replication yet: −93 %**, and it **broke the drift-is-everything claim** |

Before the GPU work there is a longer CPU-instrument campaign on real text (TF-IDF→SVD, 384-d, 200 steps) whose
artefacts are in `results/tables/rt_*` and `results/raw/rt_*`: the replay audit, the two-coordinate confound, the
120-row baseline catalogue, the ordering-effect decomposition. Those numbers are what the CPU-phase paragraphs below rest on.

## Probe M — the selector, live on a corpus it was not built on

**The live run first, because it is the one that costs something.** `20ng`, a corpus that has never been inside
`select_bench.py` (agnews built β; bbc-news was the check and cannot be the test — its quality axis reverses and its
ladder is three points). 2×T4, 150 steps, batch 32, drift budget 0.08, ~10 min.

| T | lr | drift | PIP | class-NN | nDCG | r@100 | rank |
|---|---|---|---|---|---|---|---|
| 0.005 | 4.85e-5 | 0.0846 | 0.709 | 0.754 | 0.715 | 0.464 | 147 |
| 0.02 | 5.05e-5 | 0.0772 | 0.595 | 0.738 | 0.691 | 0.448 | 153 |
| 0.2 | 8.35e-6 | 0.0785 | **0.078** | **0.708** | 0.689 | 0.411 | 173 |
| 0.8 | 7.95e-6 | 0.0845 | 0.098 | 0.782 | 0.749 | 0.519 | 131 |
| 2.0 | 7.04e-6 | 0.0823 | 0.096 | **0.794** | 0.761 | 0.540 | 124 |

Frozen encoder: class-NN **0.775**. So on this corpus at this budget the **sharp end is below doing nothing** and the
soft end is above it, the quality curve is **U-shaped** with its dip at T ≈ 0.2, and the spread axis spans 9.1× across
the band while quality spans 0.086.

**The selector, on real arms, one seed each:** hinge **0.034** (free, from frozen sims) → arms at 0.017 and 0.069 →
ends 0.005 and 2.0 → **pick T = 2.0, `edge="soft"`, 5 arms + 5 lr solves = 15 runs**, against the ladder's 31. The
pick is the ladder's argmax at λ = 0.2, 0.5, 1.0 and 2.0 — ratio 1.00×, regret 0.000, **PASS** on the criterion fixed
before the run.

Two things this run does **not** establish. (1) The argmax is the band edge at every rate tested, so the live test
exercised the both-ends rule and the method's refusal to override a measured edge; the **interior-argmax regime is
still untested live**. (2) The selector priced the quality axis on its two end arms (range 0.015) while the
interior dip put the true span at 0.117 — an eight-fold understatement, which tier 6 below shows to cost nothing on these arms. Neither changes the
verdict; both are in the record.

**The verdict is checkable without a GPU.** `probes/select_bench.py` tier 5 replays the pasted ladder through the
shipped selector and lands on the same pick at all four rates (regret 0.000, 7 arms). Its hinge reads 0.023 where the
live probe's exact frozen-sim curve read 0.034 — the free half is right to about a factor of 1.5 and the answer does
not depend on it, which is the β-insensitivity result arriving from a second direction.

## The selector — offline, three tiers, replayed against the live ladder

Not a probe: `probes/select_bench.py`, 1.4 s, no GPU. Three tiers because each answers a different question.

| tier | question | answer |
|---|---|---|
| model — the two ladders with a measured `neff` | is the free half right? | agnews picks **1.0**, the widened ladder's own argmax against a measured argmax of 0.300 (regret **0.023** of the harmony range, **7 runs**); bbc-news reports **`edge="soft"`** where the measured argmax is the edge (regret 0, 4 runs) |
| algorithm — 400 synthetic curves of the measured shape | does the loop solve the stated objective? | median regret **0.0000**, **98 %** within 0.02 (100 % before the fix), median **5 runs**, 98 % within 1.5× |
| noise — 200 draws at 0.01 class-NN per arm | does a real arm still land? | geomean pick **0.9943**, **99 %** within 0.05 regret, 7 runs |

Two ablations that decided the design: dropping the two end arms from the candidate set takes the second tier from
**98 % to 16 %** within 2 % regret (the optimum is itself an end in 91 % of draws), and `beta` anywhere in 0.3–0.55
moves the agnews pick by 1.02×. A fifth tier over the three corpora without a recorded `neff` was built and
**dropped** — at three temperatures the ladder's own normalisation moves further than the method does.

## Probe H — the replication

36 arms, 1265 s, four objectives × three learning rates on agnews / emotion / 20ng. Reference T = 0.05, each
corpus compared only with itself, at three drift values inside its own common range.

| corpus | median drift | T = 0.005 | **T = 0.30** | anneal |
|---|---|---|---|---|
| agnews | 0.0752 | +13.9 % / +0.034 | **−76.1 % / +0.005** | −71.9 % / −0.034 |
| emotion | 0.1668 | −10.2 % / −0.006 | **−84.4 % / +0.006** | −82.6 % / +0.010 |
| 20ng | 0.0787 | +23.5 % / +0.043 | **−83.9 % / +0.029** | −81.1 % / −0.001 |

*(dPIP / Δclass-NN. Negative Δclass-NN is a quality cost.)*

- **soft temperature is a genuine stabiliser: 3/3.** Spread ratios **4.8× / 5.7× / 7.7×**, no quality cost.
- **sharp temperature is the quality lever: 2/3.** +0.034 and +0.043 where headroom exists.
- **annealing is dominated: 2/3**, losing 0.038 and 0.030 class-NN to a constant T = 0.30 on the two corpora with
 headroom, and tying on the one without.
- **the old default T = 0.05 is dominated at both ends: 3/3.**

The weak cell, stated rather than buried: **emotion's matched-drift window is 0.013 wide** and rests on the top two
arms of each curve, and emotion has **no quality headroom** (all twelve arms in 0.383–0.414). It is a spread-axis
probe only.

## Probe I — void

The question was good: does a temperature expressed as a *multiple of the similarity scale* (α = T / median|sim|)
travel better across corpora than an absolute T? The design was wrong twice.

1. **The scale was assumed, not measured.** The grid used `scale ≈ 0.40`; the probe measured **0.0682**. So
 α {0.0125, 0.05, 0.25} meant T {0.00085, 0.0034, 0.0170} — at or below the quality optimum, never reaching the
 stability end (T = 0.30 ⇔ α = 4.40). Two learning rates per lever also meant every matched-drift number was a
 straight line between two points.
2. **The temperature floor silently replaced the controller.** `scaled` clips T into (0.005, 2.0). Two of the three
 `_on` arms were pinned at 0.005 for the whole run — their reported temperature *is* the constant:

 | lever | T at init | reported | reality |
 |---|---|---|---|
 | `a0.0125_off` | 0.00085 | 0.00085 | truly that sharp |
 | `a0.0125_on` | 0.00085 | **0.005** | pinned at the floor all run |
 | `a0.05_on` | 0.0034 | **0.005** (end 0.00514) | pinned at the floor all run |
 | `a0.25_on` | 0.0170 | 0.019 → 0.031 | the only free arm |

The pre-registered criterion therefore **passed numerically** (−13.9 %, −15.4 %, −12.0 % spread at Δq ≈ −0.002)
**and the pass is void**: two of three "adaptive" arms were a constant T = 0.005, which probe G already showed
beats anything sharper. The apparent win is the quality optimum beating a control set 6× too sharp. The one free
arm's −12 % is confounded with its own +82 % temperature drift.

**What survives** is worth having: probe G could not see below T = 0.005 and the frontier does not extend there.
At matched drift 0.0341 the sharpest arm costs **+19 % spread for +0.001 quality** versus T = 0.005, and its `_on`
twin lands *exactly* on the T = 0.005 line — for the floor reason above. So **T ≈ 0.005 is the left edge of the
plateau**, not a point on a slope.

**What changed:** the harness now counts `clip_frac` (the share of steps an adaptive temperature spent pinned at a
bound) and prints it in every table, and an adaptive arm is only credited with a win when it also spends <25 % of
its run pinned and keeps its own temperature within 50 %. The lesson is recorded in the audit: *never calibrate a
grid on a remembered number.*

## Probe L — bbc-news: the rule finds the floor and stops there

`SetFit/bbc-news`, 5 categories, 23 arms, 561 s. Only 1225 rows exist, so the split is 980/196/49 — the weakest
corpus in the study, and labelled that way. Frozen class-NN 0.758, trained span 0.048.

| T | drift | PIP | class-NN |
|---|---|---|---|
| 0.200 | 0.0770 | 0.0729 | 0.6694 |
| **0.288** (the rule) | 0.0770 | **0.0778** | 0.7136 |
| 0.800 | 0.0804 | 0.0753 | **0.8104** |

Three conclusions, all negative for the method and positive for the case that it does not work:

1. **The quality axis reverses.** At matched drift, softer is better on *both* axes here (0.669 → 0.810 as T rises),
 the opposite of agnews and 20ng. A 980-row training set is the likely cause: a sharp objective fits the batch.
2. **The rule found the spread floor and nothing else.** PIP 0.0778 vs a ladder minimum 0.0729 — 6 %, inside seed
 noise — computed from the frozen encoder before training. But the harmony argmax sits at T = 0.800, 2.78× away,
 because it is set by quality, which the rule cannot see.
3. **The neff controller moves the right way and is mis-targeted.** T climbed 0.05 → 0.677 (the opposite of alpha's
 collapse) and still lost to fixed T = 0.8: +22 % PIP, −0.011 quality. Mechanism fixed, calibration not.

`PIP·sqrt(neff)` varies with CV **49 %** across the ladder: the scale-free law is dead.

## Probe J — yelp: a flat corpus that replicated hardest, and a claim it killed

`yelp_review_full`, 5-way stars. Run twice: 24 arms in 860 s on the pre-fix commit, then **21 arms in 328 s**
(the authoritative run, exact twins included — the record.5 of `docs/RESULTS.md`). The headroom gate fired immediately (trained class-NN spread
**0.017**, frozen baseline 0.261 against chance 0.20) — the second corpus I chose for quality headroom that had
none. **Headroom cannot be predicted from a task description; it has to be measured first**, which is now what the
harness does.

The spread result, pairwise because yelp's drift per learning rate is ~4× agnews's and no four-way window exists:

| pair | window | dPIP | Δclass-NN |
|---|---|---|---|
| t300 vs t050 | 0.183–0.226 | **−85.9 %** | +0.001 |
| anneal vs t050 | 0.204–0.258 | −84.1 % | +0.003 |
| t005 vs t050 | 0.051–0.186 | +48.5 % | −0.008 |

Cleanest pair in the study, both arms measured with no interpolation: drift **0.1855** → t005 PIP **0.3545**;
drift **0.1829** → t300 PIP **0.0257**, quality +0.008. **−93 %.**

**The exact twins (PART 2), which is the design that was pre-registered and never run until now:**

| twin | off T̄ | on T̄ | floored | dPIP | Δclass-NN | |
|---|---|---|---|---|---|---|
| t005 | 0.0050 | 0.0058 | 20 % | **−1.4 %** | +0.000 | holds its temperature → adds nothing |
| t050 | 0.0500 | 0.0337 | 0 % | +23.7 % | −0.004 | walks down 33 % → confound |
| t300 | 0.3000 | 0.0782 | 0 % | +133.9 % | +0.001 | walks down 74 % → confound |

No twin passes the three pre-registered conditions. The controller holds → nothing; it moves → it moves *sharper*,
because the similarity scale it re-reads every step shrinks ~4× during a soft run, and sharper is more spread.
**It is a temperature selector, not a stabiliser.**

**And the claim it broke.** Pooled across temperatures, drift → PIP on this corpus is **−0.202**: the soft arms
move 2.6× further and disagree 5.8× less. Within a family the law is exact (R² 0.96–0.99, slopes 1.38 / 0.90 /
0.34 / 0.40), so the corrected statement is narrower and better: *drift is a within-temperature law; temperature
sets the price of movement.* Matching on drift is necessary to compare levers and still not sufficient to make
them interchangeable — after matching, temperature separates spread by 76–93 %.

## Probe G — why the frontier is not a slope

The 6-temperature catalogue on agnews (18 arms, 630 s). Best arm per temperature:

| T | PIP | class-NN | nDCG@10 | r@100 | drift |
|---|---|---|---|---|---|
| 0.005 | .4429 | **.7413** | **.7896** | **.3974** | .0636 |
| 0.010 | .4466 | .7401 | .7856 | .3931 | .0713 |
| 0.020 | .3901 | .7355 | .7836 | .3887 | .0493 |
| 0.050 | .2761 | .7133 | .7611 | .3617 | .0324 |
| 0.100 | .0997 | .6177 | .6776 | .2831 | .0758 |
| 0.300 | .0795 | .7139 | .7565 | .3526 | .0696 |

- **quality saturates for T ≤ 0.02** and falls away after it;
- **T = 0.10 is a hole**: near-lowest spread *and* near-worst quality, 179th of 183 arms. Never interpolate;
- the headline matched pair: `T=0.005` (drift .0636) vs `T=0.30` (drift .0696) — same movement, **−82 % PIP for
 −0.027 class-NN**. That single pair is the whole trade-off in one line.

## Probe F — the law

PIP against drift across four families: **PIP = 1.29 · drift^0.45**, log-log R² = 0.994. Family slopes per 0.01
drift: sharp −0.0006, base −0.0020, soft −0.0049, anneal −0.0139. No cliff at any drift — the "cliff at 0.09" in
the early records was an artefact of few points, corrected in `docs/RESULTS.md` §4.

## Probe E — the one lever that helped

Pooled drift → PIP r = +0.955. At matched drift [.0116, .0417]: ordering −4.5 %, EMA −2.3 % (both noise),
**sharpening +16.3 % PIP and +0.019 class-NN**. That is the measurement that pointed at temperature, and probe G
is what followed it.

## Caveats

- **Two of the four corpora cannot speak to accuracy.** `emotion` has a frozen class-NN of about 0.39 and `bbc-news`
  0.53 (fine-tuned 0.669 / 0.714 / 0.810), so a quality claim off them is noise; only `agnews` and `20ng` carry one.
- **One live outside-sample test.** The selector was replayed live on `20ng` only. `agnews` is where it was fitted.
- **`bbc-news` is evidence, not a recipe.** It was measured with one seed per arm (a 980-row training set), so each arm
  is a single point: no window to interpolate inside, and `spex.recommend` refuses it by name rather than guessing.
- **The exponent is a range, not a constant.** PIP ≈ c·neff^-β with β ∈ [0.36, 0.64] depending on corpus and provenance
  of the fit; the agnews neff column is interpolated, not measured.
- **Regret reads 0.000** whenever the selector returns the ladder's own argmax arm, because the regret is then the
  distance from a point to itself. It is reported rather than hidden.
- **No cost-matched learnable-temperature arm was run**, and no significance test is quoted on the temperature arms:
  effect sizes are compared against the replay floor and the per-arm seed spread.
- **Probe I is void.** Its scale-relative grid was miscalibrated twice (6× the measured scale; then the wrong arrow), so
  nothing from it is scored as a pass or a fail. The interior regime has three runs, all void/invalid.

## Where every number lives

| claim | file |
|---|---|
| soft vs sharp at matched drift, three corpora | `results/tables/headline_replication.csv` |
| the six-temperature frontier (probe G) | `results/tables/probe_G2_agnews.csv` |
| the bbc-news sign flip (probe L) | `results/tables/probe_L_bbc.csv`, `results/raw/probe_L_bbc.json` |
| the selector, live (probe M) | `results/tables/probe_M_20ng.csv` |
| the interior regime (probe N, void) | `results/raw/probe_N_agnews.json` |
| every lever at matched drift (probe E) | `results/tables/temperature_arms.csv` |
| CPU-instrument campaign | `results/tables/rt_*.csv`, `results/raw/rt_*.json` |
| encoder A/B on the same corpus | `results/tables/kaggle_encoder_*.csv` |
| figures | `results/figures/` |
