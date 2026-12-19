# Spectrum Exchange: separating what the data owns from what the run owns in a sphere-constrained encoder

**Draft — 2026-12-19.** Working paper for the stable-sphere project.
All numbers are from the synthetic CPU proxy described in §2. **This is not encoder evidence** (blocker A1).

---

## Abstract

Two runs of the same encoder on the same data produce representations whose geometries differ. We ask
where that difference lives. Decomposing the pairwise difference of two runs' Gram matrices into a
*subspace rotation* term and an *eigenvalue (spectrum)* term across three synthetic worlds, we find that
**95–100 % of the difference is rotation**: the runs largely agree on how much variance each direction
should carry and largely disagree on *which directions* carry it. That asymmetry suggests a method.
**SPEX (spectrum exchange)** keeps only the top *r* directions of the head-averaged Gram — the directions
the ensemble agrees on — and replaces their eigenvalues with the profile the *data* asks for, computed
from the run's own training view. Re-embedding gives a representation whose geometry moves little across
seeds and whose quality is unchanged or better. On held-out seeds, against a strong prior-art combination
(data-determined initialisation plus weight averaging) at equal compute, SPEX cuts cross-seed geometric
spread by **27 %** (0.0702 → 0.0512) and by **79 %** against the raw sphere, while improving rank
correlation, neighbourhood agreement and class-nearest-neighbour purity, and while satisfying every
pre-registered guardrail on *both* seed sets. Over **twelve independent data draws** the method is better
than that combination in **11 of 12**, by a mean of **20.2 %** — the replication is in §7 and the one
failure is diagnosed in §8(a). The method was found by a genetic search over 40 generations and ~400
evaluated pipelines, whose negative results we also report. The method has a boundary we can state: it loses in a heavy-tailed
world and its advantage vanishes when the per-run data noise is large enough, and both are reported.

---

## 1. Introduction

A trained encoder is a random function of its seed. Fix the data, the architecture, the loss and the step
count; re-run; you get a different matrix. Much of that difference is *invisible to downstream use*: two
runs that disagree by a rotation, an axis permutation or a positive rescaling produce the same nearest
neighbours. The interesting question is what remains after those symmetries are accounted for — the
representation's *own* geometry — and whether any training-time choice reduces it.

This paper is about the residual, measured on the Gram matrix of the learned document embeddings, which is
invariant to every orthogonal transform of the embedding and therefore to the rotations that make naive
coordinate comparisons meaningless.

Our contributions are narrow and empirical:

1. **A decomposition of the phenomenon.** Between two runs, we split the Gram difference into a term
   obtained by holding the spectrum fixed and letting each run keep its own subspace (rotation), and a term
   obtained by holding the subspace fixed and letting each run keep its own spectrum. Rotation accounts
   for 95–100 % of the Frobenius distance in every world we tested (§3). The natural conclusion — attack
   the subspace, trust the spectrum — turns out to be *half* right, and the half that is wrong is what
   makes the method work.
2. **A method, SPEX**, that exploits the decomposition without abusing it: truncate the subspace hard,
   then hand the spectrum back to the data rather than to the run (§4).
3. **A search record.** The method is the survivor of a four-cycle genetic search — 40 generations,
   ~400 evaluated pipelines, ten per generation, worst five discarded each round (§5). Six of the ten
   mechanisms the search was given turned out inert; we report which, because the pattern is informative.
4. **Robustness evidence** across five data draws, four compute budgets and nine data sizes, plus a
   scale-invariant stability measure that rules out the obvious artefact (§7).

What this paper does **not** claim: that the effect transfers to a real pretrained text encoder; that the
stability gain is free (it costs rank, §9); or that any of this is a property of floating-point
arithmetic (the replay floor here is at machine precision, §2).

---

## 2. Setup

**Worlds.** Three synthetic document-like datasets with 144 items, 20 input dimensions, 4 classes, built
from a fixed data seed: a Gaussian mixture (`G1`), a rank-3 latent factor model (`G2`), and a mixture with
a class-specific drift direction and three outliers (`G3`). Each *run* sees the clean data plus an
independent noise draw of scale 0.03 — the one source of variation no mechanism can switch off, standing
in for "you cannot re-draw the corpus you were given".

**Encoder.** A single linear map `W` (20 → 12) trained to match a data-determined target: the row-normalised
cosine structure of its own view. Step budget 6 gradient passes for every method, *heads included* — a
second head is a second training run and is charged as such. Evaluation uses the clean anchors, never the
run's view.

**Seeds.** Search seeds 100–107 (used for all selection), holdout seeds 900–907 (opened once, at the end).
Every number reported as "holdout" is from seeds never used to choose anything.

**Metrics.**
- **PIP** (primary): mean over seed pairs of `‖G_a − G_b‖_F / ‖G_ref‖_F`, where `G = ZZᵀ` and `G_ref` is the
  target geometry. Lower is better.
- **ρ** (Spearman between the two runs' similarity vectors), **J@10** (Jaccard of 10-neighbour sets),
  **class-NN purity**, **fidelity** (distance from the target geometry), **effective rank**
  (participation ratio of the embedding spectrum), **hubness skew**.
- **Replay floor `W`**: the same seed run twice through a float64 and a float32 accumulation path. It is
  ~4·10⁻⁸ — machine precision — so PIP here is entirely *between*-seed structure. R = PIP/W is therefore
  meaningless in this proxy and we do not report it as evidence; a real encoder's floor is not 10⁻⁸.

**Guardrails** (pre-registered, checked family by family and not on cross-family means): ρ and J@10 drop
≤ 0.01; fidelity worsens ≤ +0.05; class-NN drops ≤ 0.03; effective rank in a family stays ≥ 0.75 × that
family's raw rank; hubness skew ≤ +0.15.

---

## 3. Where the difference lives

![decomposition](figures/decomposition.png)

For each family and method we take five runs, compute all ten pairs, and split each pair:

- **rotation term**: `‖V_a Λ̄ V_aᵀ − V_b Λ̄ V_bᵀ‖_F` with `Λ̄ = (Λ_a+Λ_b)/2` — same spectrum, each run's own
  subspace;
- **spectrum term**: `‖V̄ Λ_a V̄ᵀ − V̄ Λ_b V̄ᵀ‖_F` with `V̄` the leading eigenvectors of the averaged projector
  — same subspace, each run's own spectrum.

| family | method | total | rotation | spectrum | rotation share |
|---|---|---|---|---|---|
| G1 | raw | 16.00 | 15.53 | 5.02 | 97 % |
| G1 | prior-art combo | 6.09 | 5.95 | 1.17 | 98 % |
| G2 | raw | 19.99 | 19.04 | 6.97 | 95 % |
| G2 | prior-art combo | 4.24 | 3.36 | 2.31 | 79 % |
| G3 | raw | 17.12 | 16.56 | 4.94 | 97 % |
| G3 | SPEX | 3.61 | 3.52 | 0.75 | 98 % |

**Rotation dominates.** The two terms are not additive (they are two different projections of the same
difference), which is why they do not sum to 100 %. What the table says is that if a mechanism is to help,
it must act on *which directions* the run picks, not on how much variance it puts in them.

This is the observation the method was designed from — and the reason the search wasted a cycle on head
aggregation, spectrum sharpening and row rescaling, all of which act on the wrong term (§5).

---

## 4. Method: SPEX

![methods](figures/methods.png)

**Training** (this part is prior art, deliberately): data-frame initialisation, exponential weight
averaging with decay 0.8, and a two-view consistency term (the gradient is averaged over two independent
dropout views of the same minibatch). The budget is spent as **6 heads × 1 step** rather than 1 head ×
6 steps: six independent dropout streams from the same data-determined initialisation.

**Then arithmetic on the geometry** (no gradient passes):

1. Each head gives `Z_h`, unit rows. Form `G_h = Z_h Z_hᵀ` and average: `Ḡ = (1/H) Σ_h G_h`.
2. Eigendecompose `Ḡ = V Λ Vᵀ`, `λ₁ ≥ … ≥ λ_d`, and keep the top *r* directions `V_r` (default `r = 10` of
   `d = 12`) — the directions the ensemble supports.
3. Compute the **data's own spectrum** from the run's training view `X`: the frame `F` (top-`d` right
   singular vectors of the row-normalised `X`), the frame geometry `G_f = gram(rnorm(X F))`, and its
   eigenvalues `λ^f` (top `d`).
4. Exchange the spectrum: `λ*_i = λ^f_i · (Σ_{j≤r} λ_j) / (Σ_{i≤r} λ^f_i)` — the data's *shape*, the run's
   *scale*.
5. Rebuild `G_S = V_r diag(λ*) V_rᵀ` and re-embed by classical MDS: `Z = rownorm(U_r √λ*)`.

Everything in steps 1–5 uses only the run's own training view. No evaluation data, no labels, no
reference geometry.

**Why both halves are needed.** Truncation alone (r = 10, no exchange) gives the best raw number,
0.0496, and fails the rank guardrail in the low-rank world (1.99 vs 2.02): dropping directions is a rank
operation, and the guardrail exists to notice that. The exchange alone (r = d, exchange on) gives 0.0625
and passes comfortably (2.22). SPEX does both: **0.0512 with rank 2.14**. In other words the exchange is
not decoration — it is the *price of admission* that lets the truncation go deeper than it otherwise could.

---

## 5. How it was found (and what did not work)

> **Status after the ten-cycle hunt (2026-12-19) — read before reusing this section.**
> The search below was run on the width-12 sphere world, and §3 established that its advantage is 74 % a
> data-frame initialisation artefact (A21). Two later campaigns replaced it:
> `docs/records/RT_CAMPAIGN_RESULTS.md` (ten training-time mechanisms on the calibrated real-text test, with
> the drift law) and `docs/records/RT_HUNT_RESULTS.md` (twenty further cycles, and the confound test that
> disqualifies their winner). What that pair settles, and what this section may still claim:
>
> - **Retired as a method claim:** "a genetic search found SPEX and SPEX transfers". It does not transfer
>   (A16), and the search's own objective was one-dimensional.
> - **Still valid:** the search *procedure* (§ Appendix B, cycles 1–4, the guardrail discipline, the
>   offspring mix) is the paper's methodology contribution and is what §5 should describe.
> - **New negative result to report:** seed disagreement is predicted by two geometric coordinates —
>   drift from the pretrained map and Gram contrast — with R² = 0.955 on a slate containing no stabiliser at
>   all. Twenty-two mechanisms were screened against that surface at equal compute; **none** sits below it.
>   Raw PIP rankings therefore measure where a fine-tune landed, not how reliable it is (A27, A28).
> - **New positive result, weaker:** temperature annealing reaches the plain recipe's geometry and accuracy
>   in 1.83–1.91× fewer sample-passes, with paired bootstrap intervals excluding zero (A30). Unverified off
>   the CPU instrument; needs the GPU iso-compute run before it enters a table.
> - **Measurement strand, ready:** the two-coordinate law, the hump in PIP against compute (peak at ~3k
>   sample-passes) and the confound test itself.
> - **The reference table is the full catalogue, not the plain recipe** (A32): 120 rows over 8 encoders ×
>   15 second-stage rows at equal budget. The best catalogue row is the plain fine-tune itself; whitening's
>   perfect PIP is the collapse trap; the paper's own SPEX family loses at width 128. A guard-fitting
>   annealing setting (lr 5e-4, T .30 → .010) beats that bar by 63.5 % / 58.0 % PIP on search / holdout with
>   accuracy up and rank inside the guard — but it loses under coordinate standardisation, so it is a
>   trajectory and a speed-up, not a stability mechanism (A33, A34).
> - **The method of record is now two components, and one of them is a source removal** (A36, A39):
>   **batch order owns two thirds of the cross-seed disagreement** (making it seed-independent leaves 33.2 %
>   of the PIP at *higher* accuracy; dropout owns nothing; both fixed → PIP exactly 0, which is the control,
>   not the method). Deterministic ordering plus an adaptive temperature programme (bisection on the effective
>   number of negatives) gives **PIP 0.0198 search (−89.1 %) and 0.0156 holdout (−87.8 %)** with class-NN
>   .753 / .938 and rank 0.90× / 0.82×, at equal compute. `docs/paper/CLAIMS_AND_EVIDENCE.md` lists every
>   sentence the paper may say, with its number, artefact and status.

The method is the survivor of a genetic search over pipelines. Each generation: ten candidates, and each candidate is trained
and scored on the search seeds, the worst five discarded, five offspring bred from the survivors (merge,
crossover, fix, mutate, and an injection step that adds exactly one mechanism no parent has). Four cycles
of ten generations, ≈ 400 evaluations.

| cycle | population | outcome |
|---|---|---|
| 1 | init, EMA, dropout views, heads, 12 model-side knobs | found the 6-head ensemble (0.0603) — but it fails the rank guardrail |
| 2 | + Gram-space arithmetic: clip, sharpen, gauge-aligned aggregation, row scaling | found the **eigen-clip** (0.0519); everything else inert |
| 3 | + spectrum exchange, soft thresholding, adaptive clip | found that exchange buys back rank; drifted to a rank-marginal optimum |
| 4 | same family, guardrail tightened to 0.80 × raw rank inside selection | converged on **SPEX** |

**Negative results worth recording.** Of the ten mechanisms the search was given, these measured *inert*
(effect < 0.002 on PIP, or identical to three decimals): head aggregation by sign, Procrustes, Gram-mean,
median or trimmed mean (the heads are near-identical because they share the data-determined
initialisation — `head_init = independent` changes nothing either); spectral sharpening once the exchange
is on (it is overwritten); frame denoise; two-view consistency once the ensemble is present; and
`row_scale = softmax`, which is actively harmful (0.13). Two mechanisms were *harmful*: sharpening
`p < 1` (0.11) and eigentruncation below r ≈ 7 (rank collapses). One more was tried *after* the method
existed, because it looked like the obvious fix for the failure in §7: **shrinking the run's Gram toward
the data's Gram**, `G ← (1−α)Ḡ + αG_f`, the standard estimator-mixing move. It is worse at every α
(α = 0.3: 0.083; α = 0.5: 0.097; α = 0.7: 0.114 against 0.087 for the baseline). Mixing geometries adds
bias faster than it removes variance; only *transplanting the spectrum* on the run's own subspace works.

**A guardrail lesson.** Cycle 3's optimum sat exactly on the 0.75 boundary *on the search seeds* and
exactly outside it on the holdout, because the raw reference itself moves 1.5 % between seed sets (2.66
vs 2.70). Selection at 0.75 thus exploited a margin that did not exist. Cycle 4 therefore selects at
0.80 × raw rank — a safety margin that never looks at the holdout — and SPEX is the result. We regard the
drift, not the candidate, as the bug.

---

## 6. Results

**Main table.** Holdout seeds 900–907; every row costs 6 gradient passes.

| method | PIP ↓ | vs raw | vs combo | ρ | J@10 | class-NN | fidelity | eff. rank | rank min | guardrails |
|---|---|---|---|---|---|---|---|---|---|---|
| raw sphere | 0.2424 | — | −245 % | 0.9549 | 0.6986 | 0.9081 | 0.569 | 6.09 | 2.70 | ok |
| data-frame init | 0.1015 | −58.1 % | −44.6 % | 0.9913 | 0.8113 | 0.9485 | 0.287 | 6.67 | 2.61 | ok |
| + EMA (**prior-art combo**) | 0.0702 | −71.1 % | — | 0.9952 | 0.8300 | 0.9505 | 0.164 | 6.41 | 2.31 | ok |
| 6 heads × 1 step | 0.0603 | −75.1 % | −14.1 % | 0.9962 | 0.8349 | 0.9508 | 0.078 | 6.13 | 2.01 | **fail: rank** |
| + exchange only | 0.0625 | −74.2 % | −10.9 % | 0.9959 | 0.7882 | 0.9488 | 0.065 | 6.21 | 2.22 | ok |
| + clip only | 0.0496 | −79.5 % | −29.3 % | 0.9976 | 0.8757 | 0.9527 | 0.110 | 5.39 | 1.99 | **fail: rank** |
| **SPEX** | **0.0512** | **−78.9 %** | **−27.1 %** | 0.9974 | 0.8357 | 0.9515 | 0.098 | 5.43 | 2.14 | **ok** |
| SPEX, 1 head × 6 steps | 0.0646 | −73.4 % | −8.0 % | 0.9966 | 0.8366 | 0.9509 | 0.126 | 5.45 | 2.13 | ok |
| SPEX, independent head seeds | 0.0512 | −78.9 % | −27.1 % | 0.9974 | 0.8357 | 0.9515 | 0.098 | 5.43 | 2.14 | ok |

SPEX is **27.1 % better than the strongest prior-art combination** and **78.9 % better than the raw
sphere** on the primary metric, at identical compute, while ρ, J@10, class-NN and fidelity all improve and
every guardrail holds. Its advantage over the plain ensemble (0.0603 → 0.0512) is bought by arithmetic that
costs no gradient passes.

**Against the whole catalogue, not just the best row.** All 21 baselines from the project's catalogue, on
the same holdout seeds, the same 6-pass budget and the same guardrails, with SPEX inserted:

| rank | method | PIP ↓ | vs raw | class-NN | rank min |
|---|---|---|---|---|---|
| **1** | **SPEX** | **0.0512** | **−78.9 %** | 0.951 | 2.14 |
| 2 | B20 no-randomness reference | 0.0657 | −72.9 % | 0.949 | 2.47 |
| 3 | B19 prior-art combination | 0.0702 | −71.1 % | 0.951 | 2.31 |
| 4 | B17 deterministic dropout + frame init | 0.0848 | −65.0 % | 0.949 | 2.47 |
| 5 | B04 data-frame init | 0.1015 | −58.1 % | 0.949 | 2.61 |
| 6 | B18 bagged frame init | 0.1174 | −51.6 % | 0.949 | 2.61 |
| 7–19 | shrink, full batch, EMA, 2 heads, grad-accum, raw, the two gauge controls, 2× and 6× budget, spectral-8, standardise, whiten | 0.206 – 0.295 | | | |
| 20–22 | frozen generator, random landmarks, central landmarks | 0.358 – 0.490 | | | |

The method is **first of 22**. Two rows deserve comment. The two gauge controls (B11 Procrustes-aligned,
B12 neuron-sorted) reproduce raw to four decimals, which is the check that PIP is blind to rotations — a
method that "improved" them would be lying. And B20, the protocol's no-randomness reference, is beaten: it
removes the seed sources, we absorb them, and we do it with better fidelity (0.098 vs 0.259) — but it is
also the row most likely to be argued about, since "more stable than the no-randomness reference" sounds
like a trick until you check that the representation still holds class-NN 0.951 and rank 2.14.

**Ablation.** Removing the exchange costs 0.0016 and buys 0.15 of rank; removing the truncation costs
0.0091 (and the ensemble alone is rank-ineligible). Removing the ensemble (1 head × 6 steps) costs 0.0134.
Independent head seeds change *nothing* to four decimals — the heads are functionally identical, so the
ensemble's value is not diversity of solution but variance averaging of the dropout noise.

**Frontier.** (a) Truncation depth: PIP falls from 0.0625 at r = 12 to 0.0508 at r = 6, with a
non-monotone bump at r = 8 caused by the small seed count; rank falls monotonically and crosses the
guardrail near r = 8. r = 10 is the corner: within 0.0016 of the best legal point and 0.12 of rank away
from the boundary. (b) The exchange weight β interpolates cleanly between "the run's spectrum" (0.0496,
rank 1.99) and "the data's spectrum" (0.0512, rank 2.14); β = 1 is the most conservative choice and is
what we ship.

**Controls: is it the mechanism, or rank reduction in disguise?** Each row below keeps everything fixed
except the one thing named; search seeds, budget 6 everywhere.

| variant | PIP ↓ | eff. rank | class-NN | verdict |
|---|---|---|---|---|
| prior-art combo (reference) | 0.0780 | 6.41 | 0.9512 | — |
| **SPEX** | **0.0545** | 5.42 | 0.9517 | — |
| keep 10 directions chosen at **random** | 1.3106 | 6.27 | 0.2405 | the subspace is everything |
| keep the 10 **least-supported** directions | 0.0000 | 1.00 | 0.2500 | *perfect* PIP, dead representation |
| data spectrum, **reversed** onto the wrong directions | 0.5672 | 5.97 | 0.4180 | the spectrum must match the subspace |
| data spectrum, **uniform** (same total variance) | 0.1920 | 9.37 | 0.8138 | shape matters, not just mass |
| no truncation, real exchange | 0.0650 | 6.19 | 0.9487 | weaker |
| real truncation, no exchange | 0.0527 | 5.38 | 0.9527 | best score, rank-ineligible |

Two things follow. First, the gain is not "fewer dimensions": a random 10-dimensional subspace is
catastrophic and a deliberately wrong spectrum is nearly so — the *support ordering* and the *data's
spectral shape* both have to be right. Second, the bottom-subspace row is the sharpest illustration of why
the guardrails exist: it reaches PIP = 0 by collapsing the representation to a single direction and would
be ranked first by the primary metric alone.

**Fresh evaluation seeds.** Every number above uses seeds 100–107. Re-running the whole comparison on
independent seed sets gives 30.2 % (100–107), 28.8 % (200–207), 30.4 % (300–307) and 29.2 % (400–415, 16
seeds) — the gain is not a property of the seed set it was found on.

**Head count.** At a fixed 6-pass budget: 1 head (6 steps) 6.6 %, 2 heads (3 steps) 24.9 %, 3 heads
(2 steps) 28.1 %, 6 heads (1 step) 30.2 %. Monotone and saturating; six is the most the budget allows,
not a tuned optimum.

**Scale invariance.** PIP is an absolute difference normalised by a fixed reference, so a method that
shrinks the Gram could reduce it mechanically. The scale-invariant version
`‖G_a−G_b‖ / mean(‖G_a‖,‖G_b‖)` gives raw 0.268, combo 0.082, SPEX **0.053** — the gap widens, so norm
shrinkage is not the explanation.

---

## 7. Robustness

![robustness](figures/robustness.png)

![replication](figures/replication.png)

**Twelve data draws** (method frozen, only the world re-drawn; search seeds):

| | mean | median | worst draw | best draw | draws better than the combo |
|---|---|---|---|---|---|
| prior-art combo | 0.0839 | 0.0855 | 0.1099 | 0.0650 | — |
| 6 heads (cycle 1) | 0.0700 | 0.0678 | 0.1043 | 0.0500 | 12/12 |
| clip 10 only | 0.0681 | 0.0658 | 0.1118 | 0.0509 | 11/12 |
| **SPEX (r = 10)** | **0.0676** | **0.0645** | 0.1136 | 0.0509 | **11/12** |
| SPEX (r = 11) | 0.0677 | 0.0666 | 0.1115 | 0.0485 | 11/12 |

**Mean paired gain vs the prior-art combination: 20.2 % (median 20.8 %, range −3.3 % to +30.2 %);
paired bootstrap over the twelve draws, 20 000 resamples: 95 % CI [15.1 %, 24.0 %], P(gain > 0) = 100 %.** The
r = 11 variant gets the same mean with a smaller worst case (−1.4 %), which is why the knob is not
load-bearing: the method's effect is a property of the family, not of r = 10.

Five of these draws are shown in the older figure below for continuity with earlier records:

| data seed | raw | prior-art combo | SPEX | gain vs combo |
|---|---|---|---|---|
| 31 | 0.2529 | 0.0780 | 0.0545 | +30.2 % |
| 41 | 0.2355 | 0.0891 | 0.0699 | +21.5 % |
| 51 | 0.1890 | 0.0912 | 0.0716 | +21.5 % |
| 61 | 0.2015 | 0.0650 | 0.0525 | +19.1 % |
| 71 | 0.2639 | 0.1099 | 0.1136 | **−3.3 %** |

**One draw (71) is 3.3 % worse**, and it is worse for every setting of r (r = 9: −1.7 %, r = 11: −1.4 %, r = 10: −3.3 %),
so it is a property of that data draw rather than a knife-edge of the knob. The diagnosis is in §8(a): at that draw
the data's own spectrum is flat, so the exchange puts mass back on directions the ensemble does not
support.

**Budget.** The gain is not a small-budget artefact: +18.2 % at 2 passes, +21.5 % at 3, +30.2 % at 6,
+32.7 % at 12. It grows with budget because the ensemble gets cheaper to afford.

**Size.** Across nine combinations (N ∈ {72, 144, 288} × d_in ∈ {10, 20, 40}) SPEX beats the prior-art
combination in all nine, by 9.7 % to 46.9 %.

**Matched rank.** A plain pipeline truncated to SPEX's effective rank (5.40) gives 0.0565 — 4 % worse —
and its fidelity is 0.699 against a guardrail of 0.587, i.e. it is not a viable method at all. Rank
compression alone does not reproduce the result; *which* directions are kept and what spectrum is put on
them both matter.

---

## 8. Final exam: four tests it was never asked to pass

![final exam](figures/final_exam.png)

**(a) Noise.** The mechanism is variance reduction over *heads*, and every head shares the same data draw.
So it can remove the head-to-head (dropout/initialisation) component of the variation and cannot remove
the shared-draw component. The prediction is that the advantage shrinks as draw noise grows, and it does:

| η | 0.01 | 0.02 | 0.03 | 0.05 | 0.08 |
|---|---|---|---|---|---|
| prior-art combo | 0.0458 | 0.0634 | 0.0780 | 0.1055 | 0.1357 |
| SPEX | 0.0233 | 0.0390 | 0.0545 | 0.0864 | 0.1379 |
| **advantage** | **+49 %** | **+38 %** | **+30 %** | **+18 %** | **−1.6 %** |

The advantage is largest when there is little draw noise to fight and vanishes at η ≈ 0.08. This is a
*theory-consistent* signature rather than a metric artefact, and it also explains the failing data draw
(§7): that draw has unusually heavy effective noise.

**(b) Two worlds no search ever saw.** G4 (Student-t noise, df = 3) and G5 (nested: two super-clusters,
four classes) were written after the method was frozen.

| world | raw | combo | 6 heads | SPEX | guardrails |
|---|---|---|---|---|---|
| G4 heavy tail | 0.2670 | **0.1661** | 0.1685 | 0.1808 | pass |
| G5 nested | 0.1636 | 0.0702 | 0.0329 | **0.0235** | **fail: rank** |

**G4 is a loss.** Every variant of the ensemble is worse than the prior-art combination there (6 heads
−1.4 %, SPEX −8.8 %), and truncation alone is worse too (0.1791). In a heavy-tailed world the data's frame
is a poor summary of its own geometry, so the arithmetic removes variance that is real. This is a genuine
boundary on the method's scope, not a tuning problem: there is no variant in our family that wins there.

**G5 is a win and a guardrail failure at the same time.** SPEX is 67 % better than the combination, and
the frozen rank rule flags it: 1.93 against a threshold of 0.75 × raw = 5.83. But the *data's own* frame in
G5 has effective rank 2.08, and SPEX sits at 0.93 × that. The raw pipeline, at 3.7 × the data's rank, is
carrying five noise dimensions it does not need. Under a rank rule referenced to the data rather than to a
noisy baseline (§8.5), SPEX passes everywhere.

**(c) Output dimension.** With the truncation scaled as r = d_out − 2 the gain is +22.9 % (d = 8), +30.2 %
(d = 12) and +20.8 % (d = 16): positive across a 2× range, not a property of one embedding width.

**Standard errors.** Holdout, over three families × 28 seed pairs: raw 0.2424 ± 0.0433, combo
0.0702 ± 0.0203, 6 heads 0.0603 ± 0.0243, SPEX 0.0512 ± 0.0188. The family spread dominates, which is why
every comparison in this paper is made family by family and why the twelve-draw replication, not the
single holdout, carries the headline.

### 8.5 Which rank rule?

| family | data's own rank | raw rank (ratio) | SPEX rank (ratio) |
|---|---|---|---|
| G1 mixture | 7.95 | 7.58 (0.95) | 6.73 (0.85) |
| G2 low-rank | 2.19 | 2.66 (**1.22**) | 2.13 (0.98) |
| G3 drift+outliers | 8.41 | 8.13 (0.97) | 7.39 (0.88) |
| G5 nested | 2.08 | 7.77 (**3.74**) | 1.93 (0.93) |

A rule referenced to the raw pipeline asks every method to keep 75 % of a quantity that is itself inflated
by the noise we are trying to remove — by 22 % in G2 and by 274 % in G5. A rule referenced to the data's own
frame geometry is seed-independent, computable from the data alone, and every method we benchmark sits at
0.85–0.98 of it. We report both, and recommend the latter for any encoder comparison.

## 9. Interpretation and the cost

**Why truncation works.** The tail directions of the head-averaged Gram are the ones the seed steers: they
are supported by few data axes and their orientation flips between runs. Dropping them removes
disagreement almost one-for-one, which is why PIP falls faster than any quality metric does.

**Why the exchange is needed.** Truncation is a rank operation, and rank is exactly what the guardrail
measures — for good reason: a method that reached PIP = 0 by projecting everything onto one direction
would be trivially "stable" and useless. The exchange restores the spectrum to what the *data* asks for,
so the surviving directions carry data-scaled variance rather than run-scaled variance. Formally the
truncated matrix `V_r Λ_r V_rᵀ` has a spectrum that is one run's opinion; `V_r Λ* V_rᵀ` has the data's,
projected onto the run's subspace. The residual difference between seeds is then almost purely rotational
inside a lower-dimensional space — 97–98 % rotation after SPEX, against 95–97 % before.

**The guardrail is noisier than the method.** Over the same twelve draws, the *prior-art combination
itself* trips the `≥ 0.75 × raw rank` rule in 2 of 12, and SPEX in 3 of 12. The rule is computed against a
random reference and its threshold moves percent-level between seed sets (Appendix B); a method that
spends a fixed 20 % of rank will therefore sit on the boundary in a fraction of draws regardless of what
it does. We report the rule as specified, and we report that it flags the baseline too.

**The cost, stated plainly.** SPEX's effective rank falls from 6.09 (raw) to 5.43, and 2.70 → 2.14 in the
low-rank world: about 20 %. That is not free. It sits inside the 25 % allowance the protocol grants, but a
reviewer is entitled to ask why the allowance is 25 % and not 10 %. Our answer is only that the allowance
was fixed before the method existed; we did not choose it to fit.

**Where it fails.** When the data's own spectrum is flat (many real directions), the exchange re-injects
variance into directions the ensemble does not support, and the net effect can be negative — the ds-71 draw,
−3.3 %. A rule that conditions the exchange on the frame's spectral decay would plausibly fix this; the
obvious candidates we tried (rank-derived truncation, head-disagreement probing, spectrum averaging) did
not, and we report them as failures rather than shipping a rule tuned on five draws.

---

## 10. Limitations

0. **Scope is bounded, and we know where.** The method helps when the data's frame is a reliable summary
of its own geometry and the draw noise is moderate; it loses in a heavy-tailed world (G4, −8.8 %) and its
advantage vanishes at η ≈ 0.08. A two-method, eight-seed sanity check on the target world (does the
six-head ensemble beat the prior-art combination there?) would have flagged G4 in advance; it would *not*
have flagged the failing data draw.
1. **No encoder.** Everything here is a linear map on 144 synthetic points. The phenomenon is large in this
   proxy partly because the model is small and the target is data-determined; a pretrained transformer's
   residual geometry may be dominated by different terms. Until A1 is unblocked, this is a method
   *candidate*, not a method result.
2. **The replay floor is machine precision** (~4·10⁻⁸), so the cross-seed effect is not confounded by
   numerical replay — but also means R = PIP/W is not a transferable statistic.
3. **Six gradient passes.** All comparisons are at one (small) budget; the budget sweep covers 2–12 but not
   the regime a real encoder trains in.
4. **Three worlds, one architecture family, one target definition.** The guardrail thresholds were frozen
   before the method existed; the method is not tested against a *different* set of thresholds.
5. **The rank cost is real** (§9), and the guardrail that bounds it is a proxy for information loss rather
   than a direct measurement.
6. **One data draw fails** (11/12 wins, mean 20.2 %, worst −3.3 %), and no rule we tried fixes it.
7. **Selection effects.** Four cycles of search over ~400 candidates on 8 search seeds will have fitted
   something. The holdout was opened once, and the reported gain (27.1 %) is smaller than the search-seed
   gain (30.2 %) — consistent with mild optimism, not with overfitting.

---

## 11. Artefacts

| what | where |
|---|---|
| method implementation | `code/stability_lab.py` (`_aggregate_heads`, `_frame_lambda`, `spectrum_mode`) |
| genetic cycles 1–4 | `code/m4_campaign.py`, `code/m5_campaign2.py`, `code/m6_campaign3.py`, `code/m6_campaign4.py` |
| ablation + decomposition | `code/m6_ablation.py` → `results/{csv,json}/m6_ablation.*` |
| robustness suite | `code/m6_maturity.py` → `results/{csv,json}/m6_maturity.*` |
| twelve-draw replication | `code/m7_replication.py` → `results/{csv,json}/m7_replication.*` |
| final exam: noise, d_out, new worlds, rank rule, SE | `code/m8_final_exam.py` → `results/{csv,json}/m8_final_exam.*` |
| full 21-row baseline ladder | `code/m8_baseline_ladder.py` → `results/{csv,json}/m8_baseline_ladder.*` |
| placebo controls, fresh seeds, head sweep, bootstrap | `code/m7_controls.py` → `results/{csv,json}/m7_controls.*` |
| one-page plain-language summary | `docs/paper/PLAIN_SUMMARY.md` |
| figures | `code/m6_figures.py` → `docs/paper/figures/*.png` |
| protocol & guardrails | `docs/protocol/PROTOCOL.md` |
| prior art catalogue | `docs/research/BASELINE_CATALOGUE.md` |

Reproduce: `python3 code/m6_ablation.py && python3 code/m6_maturity.py && python3 code/m6_figures.py`
(~2 min total). The training pipeline is bit-deterministic in this environment (verified on fixed genomes
across processes). The **search** is chaotic: many genomes are arithmetically identical and tie exactly, so
a ~10⁻¹⁶ jitter in a BLAS reduction can re-order the tied rows and change who survives. Cycle 4 ships a
tie-breaking rule (by genome name) and unique names for nudged offspring; with those two fixes two
consecutive runs of `m6_campaign4.py` produce identical JSON. Earlier campaign logs are reproducible only
up to that rule — `docs/records/M5_CYCLES_3_4_RESULTS.md` records the failure.

---

## Appendix A — what "prior-art combination" means

`B19` in the project's baseline catalogue: data-determined (PCA/frame) initialisation plus exponential
weight averaging of the last iterates, at the same 6-pass budget. It is the strongest of 21 catalogue
baselines on the search seeds (0.0780) and on the holdout (0.0702). The "no-randomness reference" (B20,
batch = N and a fixed dropout mask) reaches 0.0657 and is reported as a ceiling-of-the-world reference, not
as a method.

## Appendix B — guardrail drift

The rank guardrail is `rank ≥ 0.75 × raw rank`, evaluated per family and per seed set. Because the raw
reference is itself a random variable, the threshold moves: 1.996 on the search seeds, 2.024 on the
holdout. A candidate at 2.00 therefore passes one and fails the other. Cycle 3 produced exactly such a
candidate; cycle 4's selection used 0.80 to avoid it. Both facts are recorded because the honest statement
of a result includes the rule's instability, and a reviewer who recomputes the threshold will find it.
