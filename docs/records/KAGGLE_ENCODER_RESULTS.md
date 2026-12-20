# KAGGLE ENCODER RESULTS — the first real-encoder evidence (2026-12-19, `quick`)

This is the first run of the project on a **real pretrained encoder** instead of the 20-dimensional CPU
proxy. It answers A1/A2 in `AUDIT_AND_TODO.md` — and it does not give the answer the proxy predicted.

| Item | Value |
|---|---|
| Runner | `probes/spex_kaggle.py` · notebook record `kaggle/spex_kaggle_T4x2_quick_2026-12-19.ipynb` (identical code, commit `1097a50`) |
| Machine | Kaggle, Tesla T4 ×2 (one used — see §7), Python 3.13.16, torch 2.11.0+cu130, CUDA 13.0, numpy 2.1.3 |
| Encoder | `sentence-transformers/all-MiniLM-L6-v2`, 22.7 M params, 384-d mean-pooled, unit-norm |
| Run recipe | 200 AdamW steps (lr 3e-5, batch 32, 64 tokens) of unsupervised SimCSE, identical data / checkpoint / budget for every run; **only the seed differs** |
| Runs | 6 per dataset (seeds 11–16) + 1 deterministic-kernel replay per dataset |
| Data | 6 disjoint slices per corpus — train 3,000 · anchor 800 · query 200: 20-Newsgroups (6 cls), AG News (4), emotion (6) |
| Method width | k = 128 |
| Figures | `probes/kaggle_figures.py` → `results/figures/kaggle_*.png` (regenerated from the committed results; no GPU needed) |
| Artefacts | `results/tables/kaggle_encoder_{arms,pooled,ablation,guardrails,paired_delta}.csv`, `results/raw/kaggle_encoder_all.json` (+ 3 ablation files), `results/kaggle_encoder_run_report.md`, `results/figures/kaggle_*.png` |
| Wall clock | stage A 6.1 min · stage B + ablations ≈ 8 min |
| Protocol | `PROTOCOL.md` §4–§6 unchanged: paired arms, same budget, Test 1 (geometry) + Test 2 (usefulness), guardrails, `R = S/W` with a *measured* floor |

---

## 0. Guardrails — all pass

| check | result | detail |
|---|---|---|
| mode is not the smoke preset | PASS | MODE=quick |
| encoder is a real pretrained checkpoint | PASS | all-MiniLM-L6-v2 |
| ≥ 6 encoder runs per dataset | PASS | 6 seeds |
| anchor pool ≥ 500 | PASS | 800 |
| every arm output finite | PASS | — |
| every embedding unit-norm | PASS | max ‖z‖−1 = 1.0e-15 |
| rotation gauge does not move PIP | PASS | max Δ = 5.6e-17 |
| permutation gauge does not move PIP | PASS | max Δ = 1.1e-16 |
| two rank-k truncation paths agree | PASS | max Δ = 5.6e-17 |
| query extension faithful | PASS | worst median row cosine 0.9995 |
| all requested datasets loaded | PASS | 3/3 |

The replay floor is **W ≈ 1.5 × 10⁻⁶** (float32/float64 path and a deterministic-kernel encoder replay
agree to six decimals). The cross-seed signal is 0.25–0.45, i.e. **five orders of magnitude above the
floor**, so anything below is the seed and nothing below is the kernel. `R = S/W` is therefore not a
useful score here — the floor is negligible, which is the good outcome. Report `W`, not `R`.

---

## 1. Test 1 — cross-seed geometry (pooled over the three datasets, lower is better)

| arm | PIP | class-NN | nDCG@10 | Recall@100 | eff. rank | gram_std | hubness |
|---|---|---|---|---|---|---|---|
| whiten | **0.1794** | 0.3880 | 0.4297 | 0.1542 | 380.5 | 0.0372 | 0.302 |
| standardise | 0.2766 | 0.6164 | 0.6343 | 0.2705 | 177.1 | 0.0872 | 0.772 |
| raw_pca = spectral_r | 0.3560 | 0.6181 | 0.6373 | 0.2765 | 100.7 | 0.1084 | 0.770 |
| **raw** (the encoder as it is) | 0.3626 | 0.6151 | 0.6313 | 0.2700 | 174.3 | 0.0878 | 1.125 |
| combo (prior art) | 0.4267 | 0.6154 | 0.6351 | 0.2732 | 101.0 | 0.1072 | 0.961 |
| combo_norand | 0.4240 | 0.6154 | 0.6350 | 0.2732 | 101.1 | 0.1070 | 0.948 |
| spex_rel (keep 10/12·k) | 0.4739 | 0.6162 | 0.6352 | 0.2752 | 87.1 | 0.1144 | 0.959 |
| **spex (frozen genome)** | 1.5164 | 0.6100 | 0.6091 | 0.3110 | 9.4 | 0.2873 | 0.575 |
| spex_b2 / spex_b6 / spex_h1 / spex_norand | 1.5164 – 1.5172 | 0.6100 | 0.6091 | 0.3110 | 9.4 | 0.2873 | 0.575 |
| gauge_rot / gauge_perm | 0.3626 | 0.6151 | 0.6313 | 0.2700 | 174.3 | 0.0878 | 1.125 |

Per dataset PIP (20ng / agnews / emotion):

| arm | 20ng | agnews | emotion |
|---|---|---|---|
| whiten | 0.1977 | 0.2214 | 0.1190 |
| standardise | 0.3046 | 0.3360 | 0.1893 |
| raw_pca | 0.4017 | 0.4283 | 0.2382 |
| raw | 0.3835 | 0.4518 | 0.2523 |
| combo | 0.4741 | 0.5256 | 0.2803 |
| spex_rel | 0.5209 | 0.5833 | 0.3176 |
| spex (frozen) | 1.7778 | 1.8596 | 0.9116 |

## 2. Paired run-bootstrap — the test that counts

Every arm runs on the *same six runs*, so the arms are not independent. Resampling **runs** once and
scoring both arms on that resample (`probes/kaggle_paired_delta.py`, 5,000 draws, seed 20260101) gives
Δ = PIP(arm) − PIP(raw); negative means more stable than the untransformed encoder.

| arm | pooled Δ | 95 % CI | 20ng | agnews | emotion |
|---|---|---|---|---|---|
| whiten | −0.1524 | [−0.172, −0.127] | −0.155 | −0.192 | −0.111 |
| **standardise** | **−0.0715** | **[−0.083, −0.056]** | −0.066 | −0.096 | −0.052 |
| raw_pca = spectral_r | −0.0054 | [−0.015, +0.003] | +0.015 | −0.020 | −0.012 |
| gauge_rot / gauge_perm | 0.0000 | [0.000, 0.000] | 0.000 | 0.000 | 0.000 |
| combo | +0.0533 | [+0.042, +0.063] | +0.075 | +0.061 | +0.023 |
| combo_norand | +0.0511 | [+0.040, +0.060] | +0.074 | +0.058 | +0.021 |
| spex_rel | +0.0926 | [+0.077, +0.105] | +0.114 | +0.109 | +0.054 |
| **spex (frozen)** | **+0.9599** | **[+0.783, +1.084]** | +1.160 | +1.171 | +0.548 |
| spex_b2 / b6 / h1 / norand | +0.960 – +0.961 | [+0.78, +1.09] | +1.16 | +1.17 | +0.55 |

## 3. Ablations (pooled; the frozen genome is `keep10, heads6, ema0.8, view2.0, init=pca, frame spectrum`)

| row | PIP | Gram-ρ | J@10 | class-NN | nDCG@10 | eff. rank |
|---|---|---|---|---|---|---|
| no_spec (no clip, native spectrum) | 0.4386 | 0.8304 | 0.4819 | 0.6155 | 0.6354 | 100.9 |
| keep128 | 0.4415 | 0.8289 | 0.4813 | 0.6155 | 0.6354 | 100.8 |
| keep106 | 0.4758 | 0.8253 | 0.4731 | 0.6164 | 0.6347 | 86.4 |
| keep64 | 0.5961 | 0.8134 | 0.4422 | 0.6177 | 0.6339 | 55.6 |
| keep32 | 0.8412 | 0.7924 | 0.3846 | 0.6186 | 0.6306 | 29.2 |
| **keep10 (frozen)** | **1.5164** | 0.7467 | 0.2412 | 0.6100 | 0.6091 | 9.4 |
| heads1 / heads2 / heads3 / heads6 | 1.5169 / 1.5166 / 1.5164 / 1.5164 | 0.7466 | 0.2412 | 0.610 | 0.609 | 9.4 |
| no_ema | 1.5164 | 0.7467 | 0.2412 | 0.6100 | 0.6091 | 9.4 |
| no_view | 1.5164 | 0.7467 | 0.2412 | 0.6100 | 0.6091 | 9.4 |
| no_agg_agree | 1.5164 | 0.7467 | 0.2412 | 0.6100 | 0.6091 | 9.4 |
| no_pca (random init) | 1.8652 | 0.6308 | 0.1443 | 0.4828 | 0.4888 | 9.5 |
| k = 64 / 96 / 128 / 192 | 1.5893 / 1.5470 / 1.5164 / 1.4596 | 0.744 | 0.241 | 0.610 | 0.610 | 9.4 |

Keep sweep per dataset — monotone everywhere, no interior optimum:

| keep | 20ng | agnews | emotion |
|---|---|---|---|
| 10 | 1.7778 | 1.8596 | 0.9116 |
| 32 | 0.9564 | 1.0426 | 0.5247 |
| 64 | 0.6673 | 0.7335 | 0.3876 |
| 106 | 0.5230 | 0.5856 | 0.3187 |
| 128 | 0.4814 | 0.5438 | 0.2993 |

---

## 4. What the run establishes

1. **The phenomenon is real on a real encoder (closes A2).** Six runs of the same checkpoint, data and
   budget, differing only in seed, give conspicuously different geometries: PIP 0.38 / 0.45 / 0.25 while
   keeping class-NN 0.73 / 0.70 / 0.42 and nDCG@10 0.76 / 0.74 / 0.40. This is a usable representation
   that nevertheless moves materially from run to run, and the replay floor is 10⁻⁶ — it is the seed, not
   the kernels.
2. **The CPU-phase method does not transfer.** The frozen genome is *significantly worse than doing
   nothing* on all three datasets — pooled paired Δ = **+0.960** [0.783, 1.084], i.e. 4.2× the raw
   distance — with **no** compensating usefulness gain (class-NN 0.610 vs 0.615, nDCG 0.609 vs 0.631).
3. **The rank clip is the dominant atom, and at this width it points the wrong way.** Monotone in keep,
   on all three datasets, with no interior optimum. `r = 10` was calibrated where the space was 12 wide
   (83 %); at width 128 it is 8 %, and the removed directions are exactly the ones the encoder is stable
   in.
4. **The ensemble is inert.** Six heads and one head differ by 0.03 % while the seed moves the answer by
   100 %. Same for EMA, for view consistency and for the aggregation rule; only the PCA init does work
   (removing it: +0.35 PIP and class-NN 0.615 → 0.483). Mechanism: all six heads are trained on the
   **same run's** frozen 384-d embedding for **one step**, so they cannot see the only variance that
   exists — the run itself. The atoms were aimed at init randomness, and here there is none: every run
   starts from the identical checkpoint.
5. **A short trained stage on frozen features adds variance rather than removing it.** Even at full rank
   the head pipeline (`combo`) is significantly worse than raw (+0.053 [0.042, 0.063]); SPEX at full rank
   is the same pipeline. Truncation alone (`raw_pca`) is a wash (−0.005 [−0.015, +0.003]).
6. **What survives is not SPEX.** Coordinate standardisation — two lines, no fitting — is
   −0.0715 [−0.083, −0.056] pooled (≈ −20 %), with class-NN +0.001 and nDCG@10 +0.003: it dominates the
   baseline in the Pareto sense on all three datasets. It is the only arm that is both more stable and no
   less useful.
7. **Whitening is the trap the guardrail exists for.** Best PIP of all (−0.152) while class-NN falls
   0.615 → 0.388 and `gram_std` 0.088 → 0.037: it "stabilises" by making every pair nearly equidistant.
   Without the usefulness columns beside PIP this would have been reported as the winner.
8. **The measurement itself is sound.** Rotation and permutation gauges move PIP by 10⁻¹⁷/10⁻¹⁶, and two
   independent implementations of rank-k truncation agree to 10⁻¹⁷. Whatever else is wrong, the metric
   is not.

## 5. What this does **not** establish

- One preset (200 steps, lr 3e-5, one regime), one width (k = 128), one encoder (MiniLM-L6), 6 seeds,
  800 anchors, three English classification corpora. `full` (8 runs, both regimes, 96 tokens) was not run.
- The heads × clip interaction was **not** tested: the head sweep ran at the frozen clip, the keep sweep
  at six heads. "The ensemble is inert" is therefore *conditional on a rank-10 output*.
- Retrieval is judged by labels against a disjoint anchor pool through a fitted linear extension
  (fidelity 0.9995); it is not a downstream benchmark.
- No claim about literature comparability: these corpora and this budget are ours, not a published
  leaderboard.

## 6. What it means for the write-up

The draft's §6 currently reports SPEX as rank 1 of 22 on the CPU proxy. On the first real-encoder test,
the same frozen genome loses to the untransformed encoder by +0.96 PIP and beats nothing. **The transfer
claim cannot be made on this evidence**, and no further CPU tuning can rescue it — the failure is
structural, not a hyper-parameter: the proxy's dominant variance source (a randomly initialised trained
map) does not exist in a fine-tuned encoder that starts from one shared checkpoint.

Two honest routes, in the order I would take them:

1. **Reposition on the phenomenon.** the write-up's contribution becomes: a guarded, paired measurement of
   cross-seed geometry instability in a real encoder (which the literature does not have for this
   setting), the demonstration that a widely used low-dimensional proxy *overstates* transferability of
   stability interventions, the mechanism (variance decomposition: run ≫ head), and the portable
   findings (standardisation; whitening's degeneracy; the gauge floor). Items 1, 2, 4, 6, 7, 8 above are
   all publishable as they stand.
2. **Repair the method, then test it once.** The natural repair is to make the ensemble span the runs
   themselves — average the *run* Grams at H = 2–4 cheap runs, which a practitioner can actually pay for
   (k× training cost, no extra data). That is one extra arm in the existing notebook and it directly
   tests item 4. If it wins at H = 3, the method has a real story; if it does not, route 1 is the write-up.

Either way the numbers above are the evidence, and they are recorded, not argued.

## 7. Run notes (things that went wrong, and what they cost)

- The two-GPU stage failed on the first dataset: `Expected all tensors to be on the same device … index is
  on cuda:0, different from other tensors on cuda:1`. Cause: `embed_texts` moved tokenised inputs to the
  *global* `DEVICE` while the model sat on `cuda:1`; the first cross-device embedding pass therefore
  raised. The scheduler caught it and finished on GPU 0 (the fallback worked as designed). **Fixed**: the
  helper now uses the model's own device. Stage A cost 6.1 min on one GPU instead of ≈3.5 on two.
- `ag_news` and `emotion` were fetched from namespaced mirrors (`fancyzhx/ag_news`, `dair-ai/emotion`)
  after the bare-repo-id failure of the previous attempt; 20-Newsgroups came from the sklearn mirror.
- Everything else — checkpointing, guardrails, the report, the figures — ran clean on the first attempt.
