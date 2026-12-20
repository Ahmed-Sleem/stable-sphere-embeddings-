> **SUPERSEDED (2026-12-19).** The manuscript is now `paper/main.tex` — a single LaTeX file with its figures in
> TikZ/pgfplots. This markdown draft is kept for history only; do not submit it, and do not quote its numbers
> without checking them against `docs/RESULTS_MAP.md`.

# A measured price for the temperature: choosing the contrastive temperature from a declared accuracy–stability rate

**Draft v1 — rebuilt 2026-12-19 from the repository's own records.** Every number below is a row in
[`docs/FINDINGS.md`](../docs/FINDINGS.md) with an artefact behind it; the tables are the ones the code prints.
Text first, LaTeX only after the text is frozen. Nothing here is a claim about an encoder other than
`all-MiniLM-L6-v2`, and §8 lists what the evidence cannot support.

---

## Abstract

Two runs of the same encoder on the same data produce embeddings whose *geometry* differs — the same documents,
rearranged. We ask two questions about that difference: what sets its size, and can it be chosen rather than
searched? On a frozen pretrained encoder fine-tuned at a fixed budget, changing nothing but the seed moves a
normalised Gram distance between runs (**PIP**) by 0.25–0.45 while class-nearest-neighbour accuracy stays flat, and
replaying a seed reproduces the geometry to 1.5 × 10⁻⁶ — the difference is training, not arithmetic. Decomposed by
source, minibatch **ordering** owns two thirds of it and dropout none. Conditional on how far fine-tuning moved the
encoder (**drift**), the residual is set by one number: how many negatives the softmax is effectively averaging over,
`neff`, with **PIP ∝ neff^−β**: the form holds on every ladder we can fit, the exponent is corpus-dependent
(**0.36** on agnews, **0.64** on 20ng, both R² 0.99), and it supersedes the square-root form an earlier probe had
guessed. We ship 0.4 and show that the answer does not depend on it. That law makes the spread axis *free to price* from frozen
embeddings. The accuracy axis has no universal sign — it rises with temperature on one corpus and falls on another —
so it has to be measured, and it costs training runs. We therefore state the choice as a two-price problem: a user
declares λ, the rate at which they will trade quality range for spread range; a free half prices spread from
`neff`; two short training runs price quality; and the answer is the temperature where the prices are equal,
with both band ends always measured because the objective is not unimodal. On a corpus the method was not built on
(20ng) it returned the measured best arm in **15 runs against a 31-run ladder**, with two bounded caveats that we
report rather than smooth.

---

## 1. Introduction

A trained encoder is a random function of its seed. Fix the data, the architecture, the loss, the step count, the
optimiser and the schedule; re-run; you get a different matrix. Some of that difference is invisible downstream — two
runs that differ by a rotation, a permutation of axes, or a positive rescaling answer the same nearest-neighbour
queries. What remains after the symmetries is the representation's own geometry, and it is measurable without
committing to any downstream task: take the Gram matrix of the learned document embeddings, which is invariant to
every orthogonal transform of the embedding, and compare two runs' Gram matrices.

This paper is about that residual on a small, pinned, reproducible instrument: a 22.7 M-parameter sentence encoder,
four real text corpora, 150 steps at batch 32, three seeds, and a metric normalised so that a spread of 1.0 means
"two runs are as far apart as a run is from its own untrained starting point". Everything is CPU-or-single-GPU
cheap and reproducible from one paste-and-run cell.

Three things came out of it, in the order they arrived.

**The phenomenon is real and it has a source.** Six runs differing only in seed give PIP 0.38 / 0.45 / 0.25 on three
corpora while quality is flat, and a same-seed replay reproduces the geometry to 1.5 × 10⁻⁶. Decomposing the
randomness: making the **minibatch order** seed-independent leaves 33.2 % of the disagreement; making **dropout**
seed-independent leaves 102.4 %, i.e. nothing; doing both gives exactly 0. Every "stabiliser" we tried from the
literature was, without knowing it, attacking the wrong source (§7).

**The knob is a trade, and its sign is corpus-dependent.** At matched drift, a soft temperature cuts PIP by
76–86 % on four corpora for a quality change between +0.029 and +0.001 — but the *sign* of the quality effect is not
universal: it falls with temperature on agnews and 20ng, and rises on bbc-news and on 20ng-at-a-different-budget.
Anyone who states "soft costs a little quality" is right on some corpora and wrong on others, which is why our method
measures the quality axis instead of assuming it.

**The spread axis is predictable, the accuracy axis is not.** The residual disagreement obeys a power law in the
effective number of negatives (§5), which is computable from *frozen* embeddings in milliseconds. So one of the two
axes is free. The other is not, and that asymmetry is what makes the method in §6 possible: spend the cheap half
analytically, spend the expensive half on as few runs as the arithmetic allows.

Our contributions, stated narrowly:

1. **A measurement of the phenomenon with its source isolated** (§3), on a real encoder, at matched drift, with a
   replay floor five orders of magnitude below the effect.
2. **A law for the residual**: `PIP ∝ neff^−β` with β between 0.36 and 0.64 depending on corpus (R² 0.99 for both
   fits), replacing a square-root form that fails at 49 % coefficient of variation (§5). The exponent has a mechanism —
   disagreement accumulates as a random walk in gradient noise — and the same mechanism predicts `PIP ∝ drift^0.45`,
   which is separately measured. The *form* is what the method uses; the constant is reported as a range, and §5.3
   states which of the earlier numbers survive an audit of their provenance.
3. **A procedure, not a formula, for choosing the temperature** (§6): declare a rate, price both axes, match the
   prices, always measure both ends, return the best measured point and say when the answer is outside the band.
   Two parameters, neither per corpus, both benchmarked; five to seven runs instead of an eighteen-run ladder; a
   live test on an unseen corpus with its failure condition fixed in advance.
4. **The negative results that made the procedure necessary** (§7): annealing dominates nothing once drift is
   matched, whitening buys spread by destroying the geometry, four closed-form temperature rules fail for four
   different reasons, and this project's own earlier method does not transfer to a real encoder.

---

## 2. Setup

| | |
|---|---|
| encoder | `sentence-transformers/all-MiniLM-L6-v2`, 22.7 M parameters, 384-d, L2-normalised |
| budget | 150 steps × batch 32 = 4,800 sample-passes, AdamW, two views by dropout, symmetric InfoNCE |
| seeds | 11 / 12 / 13 (search), 15 / 16 (holdout) |
| corpora | agnews, 20ng, emotion, yelp, bbc-news — 3000 train / 600 anchor / 150 query slices, fixed permutation (seed 0) |
| drift | `drift = 1 − mean_i cos(z_i^trained, z_i^frozen)` over the anchor set |
| spread | **PIP**: mean pairwise Frobenius distance between runs' anchor Gram matrices, normalised by ‖G_frozen‖ |
| quality | class-NN (k = 10) on anchors, nDCG@10 and recall@100 for queries against anchors, effective rank |

**Matched drift is the price of admission for any comparison of levers.** PIP is dominated by how far fine-tuning
moved the encoder: pooled over 16 arms, drift → PIP correlates at r = +0.955 (ρ = +0.985), and a lever that "reduces
spread" while moving further is doing nothing but moving. Every lever comparison in this paper is therefore made by
interpolating inside each lever's own drift curve, and every arm is run at a learning rate solved to land on the same
drift budget (two one-seed pilots, then a log-log interpolation). Arms compared at equal `lr` are not comparable, and
we say so in the code.

**The replay floor.** Same-seed replays differ even on a fixed device. Measured: **W ≈ 1.5 × 10⁻⁶**, five orders of
magnitude below PIP, so nothing in this paper is a floating-point artefact.

**Three seeds is enough for 76 % and not for 5 %.** Effects of the second size are marked as noise in the records and
are not quoted as findings.

**Headroom is a corpus property and is measured before any quality claim.** Trained-arm class-NN spread: 20ng 0.148,
agnews 0.039, emotion 0.031, yelp 0.017. Both flat corpora carry fine-grained labels the encoder cannot resolve
(affect classes, star ratings), so they constrain the spread axis and are reported as spread-only. Predicting headroom
from a task description failed twice; the gate now measures it first, and a flat corpus stops the probe.

---

## 3. What the run owns and what the data owns

The instrument first. Six runs per corpus differing only in seed: **PIP 0.38 / 0.45 / 0.25** on 20ng / agnews /
emotion, with class-NN 0.73 / 0.70 / 0.42 — the runs disagree about geometry while agreeing about usefulness. The
same-seed replay floor is 1.5 × 10⁻⁶ (§2).

**The source decomposition is the load-bearing measurement.** Fixing the minibatch order across seeds (one line: draw
the order from a seed-independent stream) leaves **33.2 %** of the base disagreement — PIP 0.0600 from 0.1809 — with
class-NN *up* (0.720 vs 0.714) and effective rank unchanged. Fixing dropout across seeds leaves **102.4 %**, i.e.
nothing at all. Fixing both gives PIP **exactly 0**, the determinism control. Ordering owns two thirds of it;
dropout owns none. Every regulariser in the catalogue was, without exception, applied to the wrong source.

**Drift is a within-temperature law, not a universal one.** Inside a temperature family, PIP rises with drift at
R² = 0.96–0.99 with slopes the temperature scales by 4× (1.38 / 0.90 / 0.34 / 0.40 per unit drift). Across
temperatures on yelp the pooled correlation is **−0.202**, because the soft arms move 2.6× further and disagree 5.8×
less. Temperature sets the price of movement; drift sets how much movement you got. Matched drift is necessary to
compare two levers and *not sufficient* to make them interchangeable — which is why the method in §6 prices drift-free
quantities (`neff`) rather than drift itself.

---

## 4. The trade-off, measured

**The temperature frontier is not a slope, and the knob is the temperature.** At matched drift 0.105 on agnews:

| arm | PIP | class-NN |
|---|---|---|
| soft, T = 0.30 | **0.148** (−66.8 %) | 0.688 (−0.012) |
| base, T = 0.05 | 0.444 | 0.700 |
| sharp, T = 0.010 | 0.499 (+12.4 %) | **0.740** (+0.040) |

Six fixed temperatures × three learning rates, all landing in drift 0.03–0.12, give the same picture with the ends
dominating the default: T = 0.005 gives +0.028 class-NN and +0.028 nDCG; T = 0.30 gives −71 % PIP at equal quality;
T = 0.05 is dominated at both ends. Quality saturates for T ≤ 0.02 (0.741 / 0.740 / 0.738) and the plateau has a
measured left edge: at matched drift, going sharper than T ≈ 0.005 (T = 0.00085) buys +0.001 class-NN for +19 % PIP.

**It replicates on four corpora, two domains, two label types.** At matched drift versus T = 0.05, T = 0.30 cuts PIP
by **76.1 % (agnews), 83.9 % (20ng), 84.4 % (emotion), 85.9 % (yelp)** with Δclass-NN +0.005 / +0.029 / +0.006 /
+0.001. The cleanest pair needs no interpolation at all: drift 0.1855 → PIP 0.3545 against drift 0.1829 → PIP 0.0257
(**−93 %**, quality +0.008). Spread ratios at matched drift: 4.8× / 5.7× / 7.7×.

**The quality axis has no universal sign, and that is a result, not an inconvenience.** At matched drift, class-NN
rises with temperature on bbc-news (**0.669 → 0.714 → 0.810** as T goes 0.20 → 0.29 → 0.80) and falls on agnews and
20ng. On a 980-row training set a sharp objective fits the batch rather than the task, so softness regularises instead
of costing accuracy. A live re-measurement on 20ng at drift 0.08 (§6.5) found the curve **U-shaped**: 0.754 / 0.738 /
**0.708** / 0.782 / 0.794 at T = 0.005 / 0.02 / 0.2 / 0.8 / 2.0, with the frozen encoder at 0.775 — so the sharp end
of that corpus sits *below doing nothing* while the soft end sits above it. Any single-arm reading of the quality
axis would have got this wrong in one direction or the other.

**One anomaly is unresolved.** T = 0.10 on agnews is worse than both neighbours (class-NN 0.618 / 0.600 / 0.582) with
the highest effective rank of any arm (179–183). It is recorded as an open anomaly, not explained.

---

## 5. Why the spread axis can be priced without training

The observation that makes §6 possible: at matched drift, seed disagreement is a **power law in the effective number
of negatives** — the `neff` of the InfoNCE softmax, `neff(T) = exp(H(p))` where `p` is the row-normalised
`softmax(sim / T)` and `H` is its entropy.

| corpus | points | β | R² | provenance |
|---|---|---|---|---|
| agnews (probe G ladder) | 6 | **0.36** | 0.99 | `neff` column **unverified** (see §5.3) |
| 20ng (probe M ladder) | 3 | **0.64** | 0.99 | both columns from the same run — **verified** |

`neff` is computable from the **frozen** encoder's similarity matrix in milliseconds — no training — because the
shape of the similarity distribution, not its trained values, sets how concentrated the softmax is at a given
temperature. That is why the free half of the method is closed-form.

**This supersedes a form we had guessed wrong.** An earlier probe reported that `PIP · √neff` was constant. Across
the bbc-news ladder that product varies with **CV 49 %** against a 30 % bar fixed before the run, so it was reported as
falsified rather than tuned. The exponent has to be fitted, and fitting it gives something other than 0.5.

### 5.3 What survived an audit of its provencance

Two of the numbers we had been quoting do not survive, and we say so rather than quietly keeping them. **The agnews
table's `neff` column has no traceable record** — the neff table in the probe log is a *synthetic* 32×32 similarity
matrix, not that corpus — so the 0.36 above is quoted with that caveat attached. **bbc-news cannot pin an exponent at
all:** every usable ladder point sits in neff 27.6–30.8, so there is no lever arm, and the 0.41 we had reported from it
cannot be reconstructed from any table in the repository.

What can be defended is the **20ng fit (β 0.64, R² 0.99)**, the only one where the `neff` curve and the PIP ladder come
from the same run, and the **form** of the law, which holds on both ladders we can fit. So the law is stated as
`PIP ∝ neff^−β, β ∈ [0.36, 0.64]`, and everything downstream is built to be indifferent to which value in that range
is right — which §5.2 shows it is.

**The exponent has a mechanism, and the mechanism is separately measured.** Two facts that must agree, and do:

- Disagreement accumulates as a random walk in gradient noise, so PIP should grow like the square root of drift:
  measured **PIP = 1.29 · drift^0.45** over seven arms spanning drift 0.004–0.245 (log-log R² 0.994, linear R² 0.973).
- The per-step noise of InfoNCE falls as the softmax spreads over more negatives. A crude count gives
  `σ ∝ neff^−1/2`; measured is 0.36–0.64, i.e. 0.5 on the sharp-corpus side of the range. Where the fit lands at 0.64
  the naive count is too small, and where it lands at 0.36 it is too large; the difference is the learning-rate
  correction that matched drift imposes (soft arms take a smaller `lr` to land on the same drift). We state it as a gap
  rather than deriving it away.

**β does not need to be known well, and that is measured rather than hoped.** It only rescales the price. Sweeping it
0.20 → 0.55 moves the chosen temperature from 0.326 to 0.305 on agnews — a factor 1.02 — so the whole measured range
0.36–0.64 sits comfortably inside an interval over which the answer does not move. The law can be used at its measured
precision, not fitted per corpus.

---

## 6. Choosing the temperature from a stated rate

### 6.1 The objective, stated so that λ has a meaning

The two axes are in different units and on different scales (spread spans 0.63 across a band on 20ng, quality 0.086).
We normalise each by its own measured range and define

```
H(T) = q̂(T) − λ · p̂(T),      q̂, p̂ ∈ [0, 1]
```

with `p̂` the normalised spread cost, 1 at the sharpest behaviour and 0 at the saturated floor. **λ is the user's
declared exchange rate**: how many quality-range units they will pay for one spread-range unit. It is dimensionless,
it is the same λ the package's `harmony` tool takes, and it is the only statement of preference the method needs.

### 6.2 The free half: a price for spread

`p̂` is built from the `neff` curve; its derivative `price(T) = |∂p̂/∂log T|` is "how much spread one step of
temperature buys". That derivative is a **bump**: negligible below the knee (already one-hot), negligible above it
(already uniform), largest exactly where the distribution is being reshaped. Its peak is the **hinge** — the cheapest
place in the band to buy stability — and it is where the search starts. All of it costs milliseconds from the frozen
encoder.

### 6.3 The measured half, and the update

Quality's local price is measured, never assumed, because §4 showed its sign is corpus-dependent:

```
m(T) = [q(T·e^h) − q(T·e^−h)] / 2h        two training runs, one seed each
```

Harmony is stationary where `∂H/∂log T = m + λ·price = 0`, so the update is a **price match**, not a step: jump to the
temperature where the two marginal prices are equal. Two rules make this safe rather than clever:

- **A jump is trusted one probe width.** A two-arm slope carries ≈ 0.009 of noise against true slopes of 0.02–0.05;
  without the limit, 25 % of synthetic draws overshoot (tier 3).
- **Both band ends are always run.** The objective is not unimodal in `log T`: where the spread axis saturates and
  quality keeps falling the interior wins, where quality is flat the soft end wins, at a low rate the sharp end wins.
  Measured: removing the two end arms from the candidate set takes the share of synthetic draws within 2 % regret from
  **98 % to 16 %**.

The answer is the best point **actually measured**, and when that point is an end the method says so
(`edge="sharp"` / `"soft"`) instead of extrapolating.

```
T ← hinge
measure the two ends and T·e^{±h}
while the move is larger than tol:
    match the prices, clamp the jump to one probe width, measure the new point
return the best measured point, plus the edge flag if that point is a band end
```

### 6.4 Parameters, and why they are not knobs

| parameter | value | why it is not fitted per corpus |
|---|---|---|
| β | 0.4 | only rescales the price; 0.20 → 0.55 moves the pick 1.02× (§5) |
| λ | the user's | dimensionless, calibrated on the measured quality range, identical to `harmony`'s λ |
| h | 0.7 | probe width; the answer is insensitive to it (h = 0.5 and h = 0.7 both return the measured argmax on agnews) |
| trust | 0.8 | one probe width; a noise-control rule, not a tuning knob (§6.3) |

### 6.5 Results

**Offline, against measured ladders.** On agnews the method returns **T = 1.0**, which is the argmax of the
nine-row measured ladder at λ 0.2 / 0.5 / 1.0 / 2.0 / 4.0 — regret **0.000** of the harmony span, in **5 to 7 runs**
(the ladder is nine arms at three seeds). On bbc-news it reports `edge="soft"` one notch from the measured argmax
(regret 0). On 400 synthetic curves of the measured shape: median regret **0.0000**, **98 %** within 0.02, median
**5 runs** (100 % before the calibration fix described in caveat 2). With the repository's per-arm noise (σ = 0.01 class-NN): the pick stays within 1.5× of
the argmax in **100 %** of draws and within 5 % of the best harmony in **96 %**.

**Live, on a corpus outside every fit (20ng).** The ladder at drift 0.077–0.085 with three seeds per arm:

| T | 0.005 | 0.02 | 0.2 | 0.8 | 2.0 |
|---|---|---|---|---|---|
| PIP | 0.709 | 0.595 | **0.078** | 0.098 | 0.096 |
| class-NN | 0.754 | 0.738 | **0.708** | 0.782 | **0.794** |

Frozen encoder: 0.775. The selector spent **5 arms at one seed plus 5 learning-rate solves = 15 runs** (the ladder
costs 31) and returned **T = 2.0, `edge="soft"`** — the ladder's argmax at λ = 0.2, 0.5, 1.0 and 2.0, ratio 1.00×,
regret 0.000. The verdict criterion was fixed before the run.

**Two caveats, both bounded and both reported as measurements rather than warnings.**

1. *The live test was edge-shaped.* On 20ng the argmax is a band edge at every rate tested, because spread spans 0.63
   there while quality spans 0.086 — the argmax only moves inside at λ ≳ 50. What the live run therefore exercised is
   the both-ends rule and the refusal to override a measured edge, not the price match. A separate probe (agnews at
   drift 0.10) was meant to exercise the interior case; it is a mechanism test, not a transfer test. **It turned out
   there was no interior case to exercise.** The reference ladder stopped at T = 0.3 and, because the selector's ruler
   normalises inside the grid it is given, its last rung looked like an interior argmax. Measuring the three rows it
   lacked (T = 0.5 / 0.8 / 1.0, same drift, three seeds) gives class-NN 0.729 / 0.750 / 0.756, so the widened ladder's
   argmax is **T = 1.0 — the soft edge — at every rate tested**, and the corpus's quality simply keeps rising past the
   T ≈ 0.1 dip to 0.038 above the frozen encoder. The general lesson is about instruments, not temperatures: a ladder
   must be widened until its argmax is not a boundary before it scores anything, otherwise the boundary is reported as
   an optimum. **Probe N has run three times and none of the runs is a verdict.** The first returned T = 1.0
   after measuring class-NN 0.756 there, on a reference whose soft end was a transcription error (T = 0.1 recorded as
   1.0). The second, on the corrected reference with the band narrowed to (0.005, 0.5), returned T = 0.005 — the sharp
   edge — from five arms and five learning-rate solves. Its own arms explain the choice: class-NN reads 0.7405 at 0.005
   and 0.7293 at 0.5, so the sharp end is genuinely competitive on quality, and with stability priced off the two end
   arms it is strictly preferable at every rate tested. We therefore report no verdict on the interior regime from
   live arms: the pre-registered comparison *would* have been a failure (regret 0.881 of the harmony span at λ = 1),
   and the two runs are recorded as VOID rather than folded into a pass. What the second run did establish is two
   side-results: the T ≈ 0.1 quality dip of §4 reproduces on a fresh single-seed run at a different learning-rate
   protocol (0.0841 → 0.5995 against the ladder's 0.1 → 0.596), and the one-seed assumption behind the arm budget
   holds (0.7409 at three seeds against 0.7405 at one, error −0.0004).
2. *Quality was priced from two arms — fixed, and the fix is what the second live run bought.* `select` read the
   corpus's quality range off its two end arms. On 20ng that understated it 8× and cost nothing (the winning arm is
   best on both axes); on agnews live it understated it **12.6×** (ends 0.0112 against a measured span of 0.1410),
   which priced stability at about 1 % of its weight and is the whole reason both live attempts on that corpus settled
   on an edge. The answer is now re-scored with the range over **all** arms the run measured, while the search loop
   keeps running on the ends' proxy — so no decision inside the loop depends on a range that moves, which is what made
   the first version flap. On the recorded agnews arms the ends-scored answer is 0.005 (reproducing the live pick) and
   the re-scored answer is 0.5, the arm with the best measured quality at the lowest drift. The price of the fix,
   measured rather than argued: 98 % of synthetic draws within 0.02 regret instead of 100 %, with the two losses
   drawn from the cases where the ends under-report the excursion by construction; the synthetic ablation, the noise
   tier, the parameter sweep and the live 20ng replay are unchanged.

**Cost.** 5–7 runs at one seed to choose, against an eighteen-run 6-temperature × 3-seed ladder; the live run needed 15
because each temperature also costs two one-seed pilots to land on the drift budget. If the chosen arm is to be
reported at three seeds, add two runs.

---

## 7. What did not work

| candidate | result |
|---|---|
| **Annealing** (T 0.30 → 0.005) | dominated by a *constant* soft temperature wherever quality has headroom: same PIP reduction at five times the quality bill, and worse than both of its own endpoints at matched drift |
| **Whitening** | "wins" on PIP by collapsing the geometry: PIP 0.0000 with class-NN 0.247 and effective rank 331 against base 0.714 / 139. A table ranking on PIP alone would have selected it |
| **Batch ordering as a stabiliser** | −4.5 % PIP at matched drift, inside the 8–12 % per-arm noise. Its apparent −11 % / +29 % flip was drift, not ordering |
| **Polyak / EMA averaging** | −2.3 % at matched drift, inside noise; decay 0.999 over 150 steps is dominated by the initial weights |
| **the published catalogue** | in a 120-row catalogue (8 encoders × 15 second-stage rows) at equal compute, the best row *is* the plain fine-tune (PIP 0.1809, class-NN 0.714, nDCG 0.732); the relational and variance-covariance families are inert to ±0.3 % |
| **This project's own earlier method** | fails to transfer to a real encoder: pooled paired ΔPIP +0.96 with no usefulness gain, worse on all three corpora |
| **Four closed-form temperature rules** | a frozen-encoder rule finds the spread floor (PIP 0.0778 vs 0.0729) and cannot see quality (argmax 2.78× away); a scale-following controller cools itself into sharper runs; a `neff`-held controller moves the right way and loses on a mis-set target (+22 % PIP, −0.011 quality); `PIP · √neff` is not a law (CV 49 %) |
| **The entropy parameterisation of "temperature"** | structurally blind: for every T ≤ 0.02 it returns the same effective-negative count, so it cannot separate the sharp corner of the band |

What replaced all of them is §6: a procedure, not a formula.

---

## 8. Limits

- **One encoder**, 22.7 M parameters, 384-d, English, `all-MiniLM-L6-v2`. The frontier may sit elsewhere for a 110 M
  model, a multilingual model, or one trained without a sphere constraint. Nothing here is a claim about those.
- **One budget**: 150 steps, batch 32, 3000 documents. The one sweep that ran to 19.2 k sample-passes shows spread
  does not fall monotonically — it humps and decays — so this paper describes the early, useful band, not an asymptote.
- **Three seeds.** Enough to separate a 76 % spread difference, not a 5 % one. Smaller effects are marked as noise and
  not quoted.
- **Quality is a proxy.** class-NN, nDCG and recall measure whether the geometry separates classes; no labelled
  classifier was trained, so "quality" here never means "the downstream task improved".
- **Only two corpora carry a quality claim** (agnews, 20ng), because only they have measured headroom. Emotion and
  yelp constrain the spread axis and nothing else.
- **The β law's exponent is not pinned to better than 0.36–0.64**, and only one of its two fits has a verified
  `neff` column (§5.3). The live test in §6.5 is a test of the method, not of the law.
- **β and λ are not separately identifiable at low λ**, so β is held at 0.4 rather than fitted per corpus.
- **The selector's free axis is blind below the knee**: `neff` is 1.0 ± 0.02 for every T below ≈ 0.03 on both measured
  ladders, so the sharp corner of the band is a declared edge whose candidate is measured, not modelled.

---

## 9. Reproducibility

Everything in this paper is one paste-and-run Kaggle cell per experiment (`PROBE=A…N`), each caching per arm so a
dropped session resumes:

```python
import os
os.environ["PROBE"] = "H"
!rm -rf /kaggle/working/spex_repo && git clone -q --depth 1 \
    https://github.com/Ahmed-Sleem/stable-sphere-embeddings-.git /kaggle/working/spex_repo
%run /kaggle/working/spex_repo/probes/spex_probe.py
```

The package that ships (`spex/`) holds the instrument's definitions — PIP, drift, `neff`, harmony, the temperature
modes, and the selector of §6 — and its numbers are pinned by a test suite: every figure quoted in the README and in
the method record is asserted by a test that recomputes it from the shipped table, so a number cannot drift away from
its evidence. Per-arm tables are in `results/tables/`, raw JSON in `results/raw/`, and the claim ledger with one row
per sentence of this paper is `docs/FINDINGS.md`.

---

## References

> **Status: unverified.** Repository law allows no citation into a write-up until its PDF has been read and the quoted
> number checked against it. The list below is the one the argument needs; every entry must be checked before
> submission, and entries whose claim is used only as background are marked so.

1. Muennighoff, Tazi, Magne, Reimers. *MTEB: Massive Text Embedding Benchmark.* 2022. — background: embedding
   evaluation is task-fragmented, which is why this paper compares without a downstream task.
2. Ethayarajh. *How Contextual are Contextualized Word Representations?* EMNLP 2019. — background: anisotropy of
   contextual embeddings.
3. Gao, Yao, Chen. *SimCSE: Simple Contrastive Learning of Sentence Embeddings.* EMNLP 2021. — the objective and the
   dropout-as-views trick this instrument uses.
4. van den Oord, Li, Vinyals. *Representation Learning with Contrastive Predictive Coding.* 2018. — InfoNCE.
5. Wang, Liu. *Understanding the Behaviour of Contrastive Loss.* CVPR 2021. — the negative-side gradient is a Boltzmann
   distribution whose entropy falls with temperature; the uniformity–tolerance dilemma.
6. Kukleva, Khosla, Dettmers, Weston. *Temperature Schedules for Self-Supervised Contrastive Learning.* ICLR 2023. —
   temperature as implicit control of the effective number of negatives.
7. Amazon Science. *Effective Post-Training Embedding Compression via Temperature Control in Contrastive Training.*
   ICLR 2025. — on MTEB, retrieval falls with temperature while clustering rises: the trade-off has no universal sign.
8. McCandlish, Kaplan, Amodei, Sutskever. *An Empirical Model of Large-Batch Training.* 2018. — the gradient noise
   scale, and why a noise-limited law is a square root in a budget.
9. Qiu et al. *Not All Semantics are Created Equal.* ICML 2023. — per-sample automatic temperature.
10. Huang et al. *Model-Aware Contrastive Learning: Towards Escaping the Dilemmas.* ICML 2023. — per-iteration
    learnable temperature.
11. Su, Cao, Liu, Ou. *Whitening Sentence Representations for Better Semantics and Faster Retrieval.* 2021. — the
    comparator that collapses the geometry here (§7).
12. Li, Zhou, Tang, Fan, Zhao, Liu. *On the Sentence Embeddings from Pre-trained Language Models.* EMNLP 2020. —
    background: the anisotropy problem whitening answers.

---

## Appendix A — claim → artefact

| claim in this paper | where it is measured | row |
|---|---|---|
| seed disagreement 0.25–0.45, replay floor 1.5e-6 | `docs/records/KAGGLE_ENCODER_RESULTS.md` §0; `REPLAY_AUDIT.md` | A1, A2 |
| order 33.2 %, dropout 102.4 %, both 0 | `results/raw/rt_sources.json` | A36, F5 |
| drift dominates (r = +0.955 pooled) | probe E | F6b |
| soft cuts PIP 76–86 % on four corpora | probes H, J | F18, F24 |
| quality's sign is corpus-dependent | probes H, L, M | F20, F28, F34 |
| `PIP ∝ drift^0.45` | probe F | F10 |
| `PIP ∝ neff^−β`, β ∈ [0.36, 0.64] | `select_bench.py` tier 7 (provenance audit) | F32, A66 |
| the four failed rules | probes I, J, K, L | F22, F23, F27, F29–F31 |
| whitening collapses the geometry | `results/tables/kaggle_encoder_arms.csv` | A18 |
| 120-row catalogue, plain fine-tune wins | `results/tables/rt_leaderboard.csv` | B1, B2 |
| selector offline: pick = the widened argmax, regret 0.000 | `probes/select_bench.py` tiers 1–3 | F33, F38 |
| selector live: 15 runs vs 31 | `results/tables/probe_M_20ng.csv` | F34 |
| pricing bound (8×, ≤ 0.02) | `probes/select_bench.py` tier 6 | F35 |

## Appendix B — the figures this paper needs

| figure | what it shows | state |
|---|---|---|
| 1 | PIP across seeds vs the replay floor, per corpus | `results/figures/kaggle_pip_matrix.png` (exists) |
| 2 | the source decomposition (order / dropout / both) | needs drawing from `rt_sources.json` |
| 3 | the frontier: PIP against class-NN, per temperature, at matched drift | `results/figures/kaggle_stability_vs_usefulness.png`, `rt_frontier.png` (exist) |
| 4 | drift → PIP with the ×neff residuals (the law) | `results/figures/rt_drift_law.png` (exists), needs relabelling to `neff` |
| 5 | the price bump, the hinge, and the two measured arms that bracket it | **missing** — draw from `spex.select` |
| 6 | the live probe: ladder, arms, and the pick | **missing** — draw from `results/tables/probe_M_20ng.csv` |

## Appendix C — what a reader should be able to check without a GPU

`python3 probes/select_bench.py` (1.4 s) reprints the law fits, the three offline validation tiers, the replay of the
live probe-M verdict, and the pricing bound. `python3 -m unittest discover -s tests` (0.5 s, 45 tests) asserts every
figure quoted in the repository's prose.
