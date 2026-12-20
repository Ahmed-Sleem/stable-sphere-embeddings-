# FINDINGS — every claim this repository supports, with its number and its artefact

**Purpose.** One row per claim, with the exact number, the artefact that produced it, and its status. If a
claim is not in this file, the data here does not support it. Numbers are from the CPU instrument
(`probes/realtext_lab.py` features + `probes/rt_engine.py` fine-tune: agnews/reuters/trec, TF-IDF→SVD(384),
200 steps × batch 32 = **6,400 sample-passes**, seeds 11–13 search / 15–16 holdout) unless the row says
otherwise. Status legend: **[M]** measured and ready · **[G]** needs the real encoder before submission ·
**[N]** negative result, report as such.

---

## A. The phenomenon (measurement strand)

| # | Claim | Number | Artefact | Status |
|---|---|---|---|---|
| A1 | Six seeds at an identical budget produce materially different similarity geometries on a frozen, real-text corpus | PIP 0.25–0.45 across corpora (GPU encoder: 0.38 / 0.45 / 0.25) | `docs/records/KAGGLE_ENCODER_RESULTS.md` §0; `results/raw/rt_hunt_v1.json` | [M] |
| A2 | This is **not** numerical noise: replaying the same seed reproduces the geometry | replay floor **W ≈ 1.5 × 10⁻⁶**; PIP is 10⁵× larger | `docs/records/REPLAY_AUDIT.md`; §7 below | [M] |
| A3 | Seed disagreement is almost fully predicted by **two geometric coordinates** — distance moved from the pretrained map, and the contrast of the Gram matrix | **log₁₀PIP = 1.593 + 0.407·log₁₀ drift + 1.549·log₁₀ gram_std**, **R² = 0.955** over 13 no-anneal configurations | `results/raw/rt_confound.json`; `RT_HUNT_RESULTS.md` §3 | [M] |
| A4 | A drift-only law (the earlier campaign's claim, slope +0.53) fits the **rising** branch only; the true relation is a **hump** — disagreement peaks mid-training and falls again | base PIP by budget: .195 (1.6k) → **.357 (3.2k)** → .276 → .181 → .104 → .077 → .057 (19.2k) | `results/tables/rt_isocompute.csv`; `RT_HUNT_RESULTS.md` §4.2 | [M] |
| A5 | **Batch ordering is the dominant randomness source**; dropout contributes essentially nothing | making the order seed-independent leaves **33.2 %** of the base disagreement (PIP .0600 vs .1809, class-NN .720 vs .714, rank unchanged); making dropout seed-independent leaves **102.4 %** (no effect); both → PIP **exactly 0** | `results/raw/rt_sources.json`; `RT_SOURCES_RESULTS.md` §4 | [M] |
| A6 | Whitening "wins" on PIP by destroying the geometry — the collapse trap | PIP **0.0000** with class-NN .247 and effective rank 331 (base .714 / 139) | `results/tables/rt_leaderboard.csv`; `RT_HUNT_RESULTS.md` §8 | [M] |

## B. The baselines (what we must beat, measured, not cited)

| # | Claim | Number | Artefact | Status |
|---|---|---|---|---|
| B1 | At equal compute, **no catalogue baseline beats the plain fine-tune soundly** | best catalogue row = plain fine-tune, PIP 0.1809, class-NN .714, nDCG .732, rank 139 | `results/tables/rt_leaderboard.csv` (120 rows) | [M] |
| B2 | The published training-time comparators are inert or harmful here | B30 rank clip **0.2944** (worse); B31 relational .1814; B32 VICReg .1819; B34 EMA .1845 (all ±0.3 %, class-NN flat or down) | idem | [M] |
| B3 | The cheap post-hoc comparators buy PIP with retrieval, not for free | centring .1545 (nDCG down), abtt4 .2515, abtt8 .3257, standardise .1813 (nDCG down) | idem | [M] |
| B4 | This project's **own previously published methods lose** at this width — the old genome does not transfer | `combo` .4158 · `spex_b1` 1.4479 · `spex_rel` .5372 · `spex_h1` 1.4743 (vs .1809) | idem; consistent with A16 in `AUDIT_AND_TODO.md` | [N] |
| B5 | B38 REZE has **not** been implemented; B30 is only approximated as a training-time rank clip | — | `AUDIT_AND_TODO.md` A35 | [G] |

## C. The proposed method (method strand)

**Two components, both inside training, no extra operations:**

1. **Temperature programme** — start soft, end sharp. Either a fixed cosine ramp (T 0.30 → 0.010) or, better,
   an **adaptive controller**: every step, bisect the temperature until the effective number of negatives
   (exp of the negative-distribution entropy) matches a soft→sharp schedule. The controller removes the ramp
   shape from the hyperparameter list.
2. **Deterministic data ordering** — draw the minibatch order from a seed-independent stream, so seeds vary
   only in dropout. A one-line change in any training script; no accuracy cost.

| # | Claim | Number | Artefact | Status |
|---|---|---|---|---|
| C1 | The two-component recipe reduces seed disagreement dramatically at equal budget, on held-out data | **search PIP 0.0198 (−89.1 %)**, class-NN .753 (base .714), nDCG .755, rank 125 (0.90×) · **holdout PIP 0.0156 (−87.8 %)**, class-NN .938 (base .921), nDCG .945, rank 84 (0.82×) | `RT_SOURCES_RESULTS.md` §5; `results/raw/rt_sources.json` | [M] |
| C2 | The adaptive-temperature variant is within noise of the tuned schedule **and has one fewer hyperparameter** | `neff` + order + lr 5e-4: search .0221 (−87.8 %), holdout .0166 (−87.0 %), rank 0.90× / 0.82× | idem | [M] |
| C3 | Both components pay for themselves separately | order alone −66.8 % (.0600); annealing alone at the same lr −63.5 % (.0660); together −89.1 % (.0198) | `results/raw/rt_sources.json`, `rt_refine.json` | [M] |
| C4 | There is an **interior optimum** in the temperature programme; "more" is not better | start ∈ {.05, .30, 1.0, 2.0} → PIP {.1273, .0848, .0909, .1476}; end ∈ {.002, .010, .050} → {.0806, .0848, .0943} | `results/raw/rt_sources.json` | [M] |
| C5 | Pinning the Gram contrast back to the pretrained level **costs** stability — the low PIP is *bought* by flattening the geometry | contrast pin alone −3.6 % (.1875); on top of annealing +48.7 % (.0928) vs annealing alone +53.2 % (.0848) | idem | [N] |
| C6 | It is **not** a stability mechanism: it is a trajectory + source-removal effect | annealing alone reaches the plain recipe's geometry in **1.83–1.91×** fewer sample-passes (paired bootstrap intervals exclude 0); the gain **disappears under coordinate standardisation** (ours .3025 vs base .1813) | `rt_isocompute.json`; `RT_HUNT_RESULTS.md` §4.3, §8 | [M] |
| C7 | No mechanism in a 22-configuration screen beats the geometry surface — i.e. nothing makes two runs agree *beyond* where they landed | best residual +0.019 dex against a −0.115 dex threshold | `results/tables/rt_residual.csv` | [N] |
| C8 | The recipe has not been run on a real encoder | — | — | [G] |

## C-bis. The adaptive temperature, studied (what "near-optimal" actually depends on)

| # | Claim | Number | Artefact | Status |
|---|---|---|---|---|
| C9 | The adaptive controller (bisect the temperature each step so the effective number of negatives follows a soft→sharp schedule) matches the best hand-tuned ramp, and makes the starting temperature irrelevant | +52.0 % vs +53.2 %; runs with `temp` 0.05 and 0.30 are bit-identical under the controller | `results/raw/rt_sources.json` §2 | [M] |
| C10 | "More adaptive" is not needed: the near-optimal temperature is set by **how many negatives you want to average over at this point in training**, not by the batch's similarity scale. Measured: log temp\* vs log(batch similarity spread) has slope 1.86, R² 0.87, but the ratio temp\*/spread drifts systematically from 9.7 to 2.3 over training | traced over 200 steps | `probes/rt_engine.py` `trace=1`, `TRACE` | [M] |
| C11 | The cheap closed-form rule "temperature ∝ batch similarity spread" **fails**, which is why the controller is the right form | κ = 2.5 → +3.2 %; κ = 4 → −15.7 %; κ = 8 → −35.0 % (base 0.1809) | probe, 3 seeds × 2 corpora | [N] |
| C12 | The temperature optimum is interior: both a very soft start and too sharp a start lose the gain | start ∈ {.05, .30, 1.0, 2.0} → +{29.6, 53.2, 49.8, 18.4} %; end ∈ {.002, .010, .050} → +{55.5, 53.2, 47.9} % | `results/tables/rt_sources.csv` | [M] |

## C-ter. Deterministic data ordering — the algorithm, stated plainly

The method's first component is one line. In NumPy:

```python
order_rng = np.random.default_rng(1234)          # SAME constant for every run
idx = order_rng.integers(0, n_train, size=batch)  # every run sees the identical batch sequence
```

In PyTorch:

```python
g = torch.Generator().manual_seed(1234)                  # SAME constant for every run
loader = DataLoader(ds, batch_size=32, shuffle=True, generator=g)
```

The seed still controls everything else — weight init, dropout masks, the device RNG. So the runs remain
different runs; they simply no longer differ in *which documents arrive in which order*. That is the whole
mechanism, and it is why the write-up must describe it as **removing a source**, not as making the pipeline
reproducible: with dropout still active the runs do differ (PIP 0.0600, not 0), and only when dropout is also
fixed does PIP reach exactly 0.

## F. Real-encoder findings (GPU, agnews, 3 seeds) — these override the CPU instrument

Measured with `probes/spex_probe.py`, recorded in `docs/records/GPU_PROBES.md`. Status codes as below.

| # | Claim | Number | Status |
|---|---|---|---|
| F1 | The measurement is reproducible across sessions: the same config in two separate Kaggle runs gave identical PIP | 0.27607 → 0.27607 | [G] |
| F2 | **PIP is dominated by drift** — how far fine-tuning moved the encoder. Below the cliff, drift→PIP correlates at +0.92 while drift→quality is flat | r = +0.917 (9 arms), class-NN r = +0.05 | [G] |
| F3 | **There is a quality cliff at drift ≈ 0.09**: below it class-NN stays 0.72; above it, 0.648 and nDCG 0.697 | bins [0.05,0.09) vs [0.09,0.13) | [G] |
| F4 | The temperature schedule's "stability" is the collapsed regime, not stability: anneal/adapt reduce PIP 48 % by pushing drift to 0.10–0.12 | −48 %, class-NN −0.071, nDCG −0.067 | [G] |
| F5 | **Ordering is dead as a stability claim.** At matched drift it is −4.5 % PIP, inside the 8–12 % per-arm noise; the earlier sign flip (−11 % at 200 steps, +29 % at 150) was drift, not ordering | probe E, 16 arms | [G] |
| F6 | **Polyak averaging is dead as a stability claim.** At matched drift −2.3 % PIP, inside noise; the "−89 %" arms were drift 0.0003 | probe E, 16 arms | [G] |
| F6b | **No lever beats drift**: pooled over 16 arms drift→PIP r = +0.955, ρ = +0.985; per-lever slope 3.59–5.53 (base 4.51, order 1.17×, ema99 0.80×, sharp 1.23×) | probe E | [G] |
| F7 | Sharp temperature (0.010) is a **quality** lever: +0.019 class-NN at matched drift, and it is the only lever whose quality *rises* with drift | slope +0.231 vs −0.098 (base); at drift 0.056 it reaches class-NN 0.738 / nDCG 0.786 / r@100 0.392 | [G] |
| F7b | **There is no quality cliff.** Quality falls smoothly with drift at a family-specific rate: sharp −0.0006, base −0.0020, soft −0.0049, anneal −0.0139 per 0.01 drift. Base at drift 0.096 measures 0.702 against 0.707 predicted | probe F, 13 arms | [G] |
| F8 | **At matched drift the temperature is the trade-off knob.** At drift 0.105: soft (T .30) PIP **0.148 / class-NN 0.688** (−66.8 % PIP, −0.012 quality vs base); sharp (T .01) PIP 0.499 / class-NN **0.740** (+12.4 % PIP, +0.040 quality); base 0.444 / 0.700 | probe F | [G] |
| F9 | **Annealing is dominated by a constant soft temperature**: same PIP reduction (0.156 vs 0.148) at five times the quality bill (−0.067 vs −0.012), and worse than *both* of its own endpoints at matched drift | probe F | [G] |
| F10 | **PIP is sublinear in drift**: PIP = 1.29·drift^0.45 (log-log R² 0.994; linear R² 0.973) over seven base arms spanning drift 0.004–0.245 | probe F | [G] |
| F11 | **Drift is not a sufficient statistic**: at drift ≈ 0.15, reaching it by 700 steps at lr 3e-5 gives +12 % PIP and −0.022 class-NN versus 150 steps at lr 8e-5 | probe F `base_dur` | [G] |
| F13 | **The temperature frontier is measured**, T = 0.005 → 0.30: quality 0.741 → 0.618 → 0.714, PIP 0.443 → 0.100 → 0.080 | probe G, 18 arms | [G] |
| F14 | **The matched pair**: T=0.005/lr3.5e-5 (drift .0636) vs T=0.30/lr8e-6 (drift .0696) — same movement, **PIP 0.443 vs 0.080 (5.6× less) for −0.027 class-NN, −0.033 nDCG, −0.045 r@100** | probe G | [G] |
| F15 | **Both ends dominate the default**: T=0.005 gives +0.028 class-NN / +0.028 nDCG / +0.036 r@100; T=0.30 gives −71 % PIP at equal quality. T=0.05 is dominated at both ends | probe G vs base | [G] |
| F16 | **Quality saturates for T ≤ 0.02** (0.741 / 0.740 / 0.738), and is flat-to-rising in drift there (+0.0004…+0.0007 per 0.01) | probe G | [G] |
| F17 | **T = 0.10 is an unexplained anomaly**: class-NN 0.618/0.600/0.582, worse than both neighbours, with the highest effective rank of any arm (179–183) | probe G | [G] — open anomaly, A50 |
| F18 | **The stabiliser claim replicates on three corpora.** At matched drift, T=0.30 cuts PIP by **76.1 % (agnews), 84.4 % (emotion), 83.9 % (20ng)** with Δclass-NN **+0.005 / +0.006 / +0.029** — no quality cost anywhere | probe H, 36 arms, 3 seeds | [G] |
| F19 | Spread ratios at matched drift: **4.8× / 5.7× / 7.7×** less disagreement for the soft temperature | probe H | [G] |
| F20 | **Sharp temperature is the quality lever on 2/3 corpora** (+0.034 agnews, +0.043 20ng); emotion has **no quality headroom** (all 12 arms within 0.383–0.414) so the axis cannot be tested there | probe H | [G] |
| F21 | **Annealing is dominated on 2/3** (agnews −0.034 vs +0.005; 20ng −0.001 vs +0.029) and ties on emotion (−0.004) — the corpus with no headroom | probe H | [G] |
| F28 | **Temperature's effect on quality has no universal sign.** At matched drift, class-NN rises with T on bbc-news (**0.669 → 0.714 → 0.810** as T goes 0.20 → 0.29 → 0.80) and falls with T on agnews and 20ng. The difference is plausibly the training set (980 rows): a sharp objective fits the batch rather than the task, so softness regularises instead of costing accuracy. Any recipe asserting "soft costs a little quality" is wrong on small data | probe L §18.2 | [G] |
| F29 | **A frozen-encoder rule can locate the spread floor, and cannot choose a temperature.** The rule's T* = 0.288 (from `rho·T_unif`, computed before any training) gives PIP **0.0778** against the ladder minimum **0.0729** — a 6 % miss, inside seed noise. But the harmony argmax is **0.800**, 2.78× away, because the optimum is set by the quality axis, which the rule does not model. Report it as a spread-floor estimator, never as a temperature selector | probe L §18.3 | [G] |
| F30 | **`PIP·sqrt(neff)` is not a law.** Across the bbc ladder the product varies with CV **49 %**, against the 30 % bar set before the run. The scale-free hope was falsified on the first corpus that could test it | probe L §18.3 | [G] |
| F31 | **A neff-targeted controller is mechanically correct and mis-calibrated.** Held at the rule's `k`, it walked T from 0.05 up to a mean 0.677 — the opposite of the `alpha` controller's collapse, so the *direction* defect of probe J is fixed. It still lost to a fixed T = 0.8 (**+22 % PIP, −0.011 quality**) because its target was the rule's neff rather than the ladder's. Three controller designs measured: two failed in mechanism, this one only in calibration | probe L §18.3 | [G] |
| F32 | **The exponent of the power law is corpus-dependent, and the law is quoted as a range.** `PIP ∝ neff^−β` holds in *form* on the agnews ladder (**β 0.36, R² 0.99, 6 points**) and gives **0.64 (R² 0.99, 3 points)** on the 20ng ladder measured by probe M — the only fit where both columns come from the same run. **The two earlier numbers do not survive an audit of their provenance (A66):** the agnews table's `neff` column has no traceable record (the neff table in `GPU_PROBES` §13.1 is a *synthetic* 32×32 matrix), and bbc-news's usable points all sit in neff 27.6–30.8, i.e. no lever arm, so a 0.41 fitted there cannot be reconstructed. Form survives (spread falls steeply as the softmax spreads, then saturates at the ceiling); the constant does not. The selector is insensitive to it — 0.20 → 0.55 moves the agnews pick 1.02× — which is why 0.4 is still the shipped default while the law is stated as 0.36–0.64 | `probes/select_bench.py` tier 7 (`law_fits`), tier 4 (insensitivity); `results/tables/probe_M_20ng.csv` | [M] for the form and the 20ng exponent; [N] for β = 0.41 on bbc-news (not reconstructable) |
| F33 | (superseded in scope by F34: the offline claim now has a live run) **The temperature can be chosen by alternating a free model with measured arms, and the result is near-optimal on both measured ladders.** `spex/select.py`: `p_hat` from `neff` gives the *price* of spread (a bump, peak at the hinge); two arms give the local price of quality; the loop jumps to the price match, always measuring both band ends because the objective is not unimodal in log T. Offline, three tiers: (i) on the two real ladders, agnews pick **0.288** vs measured argmax **0.300** (regret **2.3 %** of the harmony range, **7 arms**), bbc-news reports **`edge="soft"`** where the measured argmax is the edge (regret 0); (ii) 400 synthetic curves of the measured shape, **98 %** within 0.02 regret (100 % before the A65 fix, F37), median **5 arms**, **100 %** within 1.5× of the true argmax; (iii) with per-arm class-NN noise 0.01, geomean pick **0.3019**, **100 %** within 1.5×, **96 %** within 0.05 regret. Two parameters, neither per corpus: β (insensitive: 0.3 → 0.55 moves the pick 1.02×) and λ, the stated exchange rate, which is the same λ as `spex.harmony` because it is calibrated on the quality range the two end arms measure | `probes/select_bench.py`; `docs/records/METHOD_V4_SELECTOR.md`; pinned by `tests/test_spex.py::TestSelector` | [G] — offline only; probe M (A62) is the live test |
| F34 | **The selector passes its live test — on a corpus it was not built on, in 5 arms.** Probe M, `20ng` (6 classes, frozen class-NN **0.775**), drift **0.077–0.085** (0/5 arms unmatched), 150 steps, ladder 3 seeds. The ladder at matched drift: class-NN **0.754 / 0.738 / 0.708 / 0.782 / 0.794** and PIP **0.709 / 0.595 / 0.078 / 0.098 / 0.096** at T = 0.005 / 0.02 / 0.2 / 0.8 / 2.0 — a **U-shaped quality curve** with its dip at T ≈ 0.2, so *both* ends beat the middle, which is why probe H saw sharp (+0.043) and soft (+0.029) both win on this corpus. The selector spent **5 arms at one seed plus 5 lr solves (10 pilot runs) = 15 runs** and picked **T = 2.0, edge = "soft"**, which is the ladder's harmony argmax at **all four rates tested** (λ 0.2/0.5/1.0/2.0: ratio **1.00×**, regret **0.000**). The ladder it replaces cost **31 runs** (15 arms + 16 pilots). Two limits travel with this row: the argmax is the band edge at every rate tested, so the live test exercised the both-ends rule and the refusal to override a measured edge — **the interior-argmax regime is still untested live** (A64); and the selector's own `q_range` came from the two ends (0.015) while the interior dip put the true span at 0.117, an eight-fold understatement of the quality axis — measured in F35 to cost nothing on these arms (A65). | `results/tables/probe_M_20ng.csv`, `results/raw/probe_M_20ng.json`; `probes/spex_probe.py` `PROBE="M"`. **Replayable offline**: `probes/select_bench.py` tier 5 re-derives the same pick from the pasted ladder at all four rates (regret 0.000, 7 arms), and its free half puts the hinge at **0.023** against the live probe's **0.034** — a 1.5× shift in the hinge that does not move the answer | [M] |
| F35 | (superseded by F37: on a corpus whose quality dips in the middle the same defect is not small — 12.6× on agnews) **Pricing quality from the two end arms is a real defect with a small, measured price.** `select` reads the quality range off its two end arms. On the real probe-M arms that range is **0.015** where the span over all five arms is **0.117** — an **8×** understatement of the quality axis, so `lam` was effectively divided by eight. Tier 6 asks what it costs. (a) **On those real arms: nothing.** At λ = 0.5/1/2/4 the pick is identical under both calibrations (T = 2.0), because the arm that wins is best on both axes and the rate has nothing to trade. (b) **On a constructed worst case** (ends tied 0.756/0.752, middle dipped to 0.699, axes in conflict, **13.7×** understatement) the pick does move, and the harmony given up stays **≤ 0.02** of the ladder's span — always in one direction, stability under-served. So the failure mode is bounded and directional rather than a lurking catastrophe, which is the opposite of what A65 said before it was measured. | `probes/select_bench.py` tier 6; pinned by `tests/test_spex.py::TestBench::test_the_ends_calibration_is_inert_on_the_real_arms` | [M] |
| F36 | **Probe N has run twice and both runs end at a band edge, so the interior regime is still untested — and the second run found the defect that keeps putting the pick there.** Run 1 (reference row corrupted, A67): pick **T = 1.0**, `edge="soft"`, class-NN **0.7563**. Run 2 (corrected reference, band 0.005–0.5, 5 arms + 5 lr solves, 250 s, one seed): pick **T = 0.005**, `edge="sharp"`, class-NN **0.7405**, with `q(0.5) = 0.7293` — so the run's own arms already say the sharp end is not where the quality is. What keeps choosing it is the price: `lam_eff` is read off the two end arms, **0.0112** against a measured span of **0.1410** (**12.6×** too cheap, A65 live), so stability costs ~1 % of its true weight and every rate in the pre-registered table prefers an end. The pre-registered comparison would have been **FAIL** (regret **+0.881** at λ 1); both runs are reported **VOID**, and run 2's "outside the reference ladder" flag was itself a float artefact (the pick returned 0.0049999999977 for the rung 0.005) now fixed with 1e-6 of slack. Two results are clean: the interior dip replicates on a fresh single-seed run at a different lr protocol (**0.0841 → 0.5995** vs the ladder's **0.1 → 0.596**), and the one-seed cost assumption holds — the pick's arm at three seeds reads **0.7409** against **0.7405** one seed, error **−0.0004** (bench tolerance 0.01) | `probes/spex_probe.py` `probe_n`; `results/raw/probe_N_agnews.json`; A64, A65, A68 | [N] — two void runs, reported as void |
| F37 | **Scoring the answer with the range the run actually measured removes the edge trap — shown on probe N's own arms.** `spex.select` now re-scores its final answer with the quality range over **all** arms it measured; the search loop itself still runs on the two ends' proxy, so nothing it decided can depend on a range that moves (the v1 flap does not return). On probe N run 2's five recorded arms: ends-scored → **0.005** (which is what the live run picked, so the replay is faithful), all-arm scored → **0.5**, the arm with the best measured class-NN at the lowest drift. Offline cost, measured: tier 2's 400 synthetic draws go **100 % → 98 %** within 0.02 regret (the two losses are draws whose excursion range the ends under-report by construction); tiers 1, 3, 4 and 5 are unchanged, including probe M's live replay. This is a fix, not a pass: the reference ladder still cannot adjudicate the corpus (its grid stops at 0.3, reading 0.692, against 0.729 measured at 0.5), so A64 stays open | `spex/select.py`; `select_bench.py` tier 8; pinned by `test_replay_of_the_live_probe_n_run_agrees_and_the_fix_moves_the_pick` | [G+N] — the arms are live, the re-scoring is offline |
| F38 | **Probe G's ladder was truncated, and its "interior argmax at T = 0.3" was the boundary of that truncation.** The six rows stop at 0.3 and `ladder_harmony` normalises inside the grid it is given, so the last rung looks like an argmax whenever the curve is still rising. Probe G2 measured the missing rows at the same drift (0.1007; measured 0.1018 / 0.1027 / 0.1025), 3 seeds: **T = 0.5 → 0.729, 0.8 → 0.750, 1.0 → 0.756** class-NN, PIP 0.140 / 0.132 / 0.131. The widened ladder's harmony argmax is **T = 1.0, the soft EDGE, at λ 0.2 / 0.5 / 1.0 / 2.0** — agnews has **no interior optimum at all**; quality keeps rising past the T ≈ 0.1 dip to **0.038 above the frozen encoder**. Consequences: probe N's verdict was scored against a grid that stops where its answer starts, so its "FAIL, regret +0.881" is void rather than failed; the interior mechanism test has **no object on either live corpus** (20ng: soft edge; agnews: soft edge once the grid is honest); and the general rule is that a ladder must be widened until its argmax is not at a boundary before it scores anything | `results/raw/probe_G2_agnews.json`; `select_bench.py` tier 8; A64 | [G] — one corpus, 3 seeds, matched drift |
| F24 | **The stabiliser claim replicates on FOUR corpora, two domains, two label types.** At matched drift vs T=0.05: **−76.1 % (agnews), −83.9 % (20ng), −84.4 % (emotion), −85.9 % (yelp)** with Δclass-NN **+0.005 / +0.029 / +0.006 / +0.001**. Cleanest pair, no interpolation: drift 0.1855 → PIP .3545, drift 0.1829 → PIP .0257 (**−93 %**, quality +0.008) | probe H + probe J | [G] |
| F24a | **Scope:** only **agnews and 20ng** carry a *quality* claim, because only they have measured headroom. Emotion and yelp carry **the spread half only** — their Δclass-NN is reported so the row is complete, but no quality statement may be read off them in either direction | F26 | [G] |
| F25 | **Drift is a within-temperature law, not a universal one.** Within a family PIP rises with drift in all four families (R² 0.96–0.99) with slopes the temperature scales 4× (1.38 / 0.90 / 0.34 / 0.40 per unit); across temperatures on yelp the pooled correlation is **−0.202**, because the soft arms move **2.6× further and disagree 5.8× less**. Temperature sets the price of movement, drift sets how much movement you got. Matched drift is necessary to compare levers and **not sufficient** to make them interchangeable | probe J §17.3 | [G] |
| F26 | **Quality headroom is a corpus property, and only 2 of 4 corpora have it.** Measured as trained-arm class-NN spread: 20ng **0.148**, agnews **0.039**, emotion 0.031, yelp **0.017**. Both flat corpora have fine-grained labels the encoder cannot resolve (affect, stars); both corpora with headroom have topic labels. Predicting headroom from a task description failed twice — it must be measured | probes H, J | [G] |
| F27 | **The adaptive temperature is a temperature selector, not a stabiliser — settled by the exact-twin design.** Twins sharing T_init, lr, data and seeds: t005 holds its temperature (0.0050→0.0058) and changes spread by **−1.4 %**; t050 and t300 walk *down* (0.050→0.034, 0.300→0.078) and change it **+23.7 % / +133.9 %**, which is what the temperature they moved to predicts. The mechanism: `T = alpha·median|sim|` re-read every step tracks a similarity scale that **shrinks ~4× during a soft run**, so the controller cools itself into sharper runs and pays in spread. No twin passes the three pre-registered conditions | probe J §17.5 | [G] |
| F22 | **The quality plateau is bounded on both ends: T ≈ 0.005 is its left edge.** At matched drift 0.0341 the sharpest arm tested (T=0.00085) has PIP **0.360** against **0.303** on the t005 line — **+19 % spread for +0.001 class-NN**. Going sharper than ≈0.005 buys nothing and costs spread monotonically | probe I, agnews | [G] |
| F23 | **The adaptive temperature is NOT shown to help.** Probe I's pre-registered pass (−13.9/−15.4/−12.0 % PIP at Δq ≈ −0.002) is **void**: two of three `_on` arms were pinned at the TBAND floor (T≡0.005) for the whole run, i.e. they were the known-optimal constant beating an arm set 6× too sharp; the one free arm is confounded with a +82 % temperature drift. Reported as a failed design, not a result | probe I + §16 | [G] |
| F12 | Soft's low PIP is **not dimensional collapse**: soft keeps effective rank 152–158 while sharp concentrates it to 112; sharp is the one that loses rank, and it gains quality | probe F | [G] |
| F8b | `ema999` is not a method: decay 0.999 over 150 steps is dominated by the initial weights | drift 0.0003 | [G] |

Status codes: **[G]** measured on the real encoder at the stated budget · one corpus (agnews), three seeds, so
directional rather than final. Anything marked [M] elsewhere and contradicted here is superseded.

## E. Code and artefact availability (required section of the write-up)

the write-up must cite the repository, not just describe it:

> **Code and artefacts.** All experiments in this write-up are reproducible from
> `https://github.com/Ahmed-Sleem/stable-sphere-embeddings-`. Probe harness: `probes/spex_probe.py` (probes A–F,
> one self-contained GPU cell each). Full runner: `probes/spex_v2_kaggle.py`. Recorded results and the reasoning
> behind every claim: `docs/records/GPU_PROBES.md`. Claim-by-claim evidence with status codes:
> `docs/FINDINGS.md`.

Rules for that section: never claim a number the repo cannot regenerate; name the file that produces each table;
and cite the exact commit or release the numbers came from (see `CITATION.cff`). A usable, installable
implementation of the final recipe must ship in the same repository before submission — tracked as A46.

## D. How the write-up must phrase the result

**Allowed:** "at equal compute, deterministic ordering plus a soft-to-sharp temperature programme reduces
cross-seed geometric disagreement by ~88 % on held-out data while accuracy rises slightly; the dominant
randomness source is minibatch order, not dropout; a plain recipe needs ~1.9× more compute to reach the same
geometry."

**Not allowed:** "we make the model stable", "we reduce instability beyond what the geometry implies",
"state-of-the-art", "beats REZE", "reproducible" (we report a measured replay floor, not bit-reproducibility),
or any number that is not in this file.

## D-bis. My opinion, as the agent who ran it (recorded for the owner, not for the write-up)

1. **The measurement is the stronger half and should lead.** "Where the disagreement comes from" — order owns
   two thirds, dropout none, and every published stabiliser attacked the wrong source — is a result no one in
   the sources we read has published for text encoders. It does not depend on our method winning.
2. **The method is honest but modest in kind**: it is source elimination plus trajectory shaping, not a new
   regulariser. Sell it as *a recipe that removes the dominant source and lands the remaining trajectory in the
   same place*, with the two-component ablation table (order −66.8 %, temperature −63.5 %, together −89.1 %).
3. **The story is now replicated (2026-12-19, probes A–H).** Do not write "60 % less disagreement with
   accuracy going up": on MiniLM the temperature schedule reaches its PIP reduction only by entering a collapsed
   regime where class-NN falls 0.72 → 0.65. PIP is also confounded with drift (r = +0.92), so every claim must be
   drift-matched, and that protocol *is* the contribution. What survives as a method claim: Polyak averaging at
   matched drift, `ema999`/`order` are gone too (probe E: −2.3 %/−4.5 %, both inside noise). What survives is a
   **trade-off surface measured at matched drift** (probe F): a constant soft temperature buys −67 % spread for
   −0.012 quality; a sharp temperature buys +0.040 quality for +12 % spread; and the annealing schedule in the
   repository's name is **dominated by the constant soft temperature** and must not be recommended. Also: there
   is no quality cliff, PIP ∝ drift^0.45, and drift is not a sufficient statistic (same drift by duration costs
   +12 % PIP and −0.022 quality). Probe G then measured the frontier continuously: at matched drift,
   T=0.005/lr3.5e-5 gives class-NN .741 at PIP .443 while T=0.30/lr8e-6 gives .714 at PIP .080 — **5.6× less
   seed disagreement for 0.027 class-NN** — and T=0.05 is dominated at both ends. Quality saturates for T ≤ 0.02.
   Recommended recipes: T=0.005 for accuracy, T=0.30 for reproducibility. **Probe H replicated the headline on
   three corpora: T=0.30 cuts PIP 76/84/84 % at matched drift with Δclass-NN +0.005/+0.006/+0.029, i.e. no quality
   cost, while annealing loses 0.034 and 0.001 against it on the two corpora where quality has headroom.**
   Caveats the write-up must carry: 3 seeds; emotion's matched-drift window is 0.013 wide and rests on the top two
   arms of each curve; emotion has no quality headroom so it tests the spread axis only.
3b. **Biggest reviewer risk (updated after F):** we now claim a trade-off surface from 3 seeds on one corpus. The
  refutation of our own annealing method is the strongest card we hold, because it is a negative result about
  *ourselves*, measured with the protocol we criticise everyone else for not using. Lead with that.

**Biggest reviewer risk before:** "you removed the randomness, of course the disagreement fell". Answer it *before*
   they ask: (a) the decomposition shows dropout contributes nothing, so this is not "turn off randomness
   everywhere"; (b) with order fixed the runs still differ (PIP 0.0600) and accuracy *rises*; (c) report the
   base number beside the recipe number in every table; (d) `fixed_both = 0` is labelled a control.
4. **Second risk:** the effect is measured on a CPU emulation. Nothing goes in the write-up before the GPU run in
   `probes/spex_v2_kaggle.py` reproduces the direction, and REZE/B30 at published settings are still rows we
   do not have.
5. **What I would drop:** the drift-only power law (superseded by the two-coordinate surface), and any wording
   about "stability" as a property of the model. What I would keep: the hump, the surface, the source
   decomposition, the collapse trap, and the two-component recipe.

## E. The statistics that must accompany every table

- **PIP** = mean over run pairs of ‖G_i − G_j‖ / ‖G_ref‖, where G = ZZᵀ of unit-row embeddings and G_ref is the
  pretrained geometry. 0 = identical geometry.
- **R = S / W** — S = spread across seeds (what everyone reports), **W = spread between replays of the same
  seed** (the machine's own floor, measured **1.5 × 10⁻⁶** here). R answers "is this real seed dependence or
  numerical noise?"; R ≫ 1 means real. Every metric gets S, W and R with a bootstrap interval.
- Accuracy side always reported with it: class-NN purity, nDCG@10, Recall@100, effective rank, hubness.
- Paired bootstrap over (seed, corpus) cells for accuracy, over run pairs for PIP.
