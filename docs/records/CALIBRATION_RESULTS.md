# CALIBRATION — a CPU test that reproduces the GPU verdict, and where the old one went wrong

**Date:** 2026-12-19 · **Branch:** `arena/8005b7f0` · **Status:** the local test is validated; the proxy's
verdict is explained.

The GPU run (`KAGGLE_ENCODER_RESULTS.md`) put the frozen SPEX genome **last of 15 arms** on a real encoder.
The CPU proxy that the method was built on put it **first of 22**. Before improving the method any further
we needed a local test whose answer is *connected* to the GPU answer, and an account of why the old test
said the opposite. This record is both.

---

## 0. The acceptance criterion, fixed before the run

The test is "improved" when, on real corpora, it reproduces the **shape** of the GPU result — not its
numbers:

| # | check | GPU value | required here | met |
|---|---|---|---|---|
| C1 | SPEX is at the bottom of the arm slate | last of 15 | ΔPIP(spex − raw) > 0 | ✅ **+1.280** |
| C2 | coordinate standardisation beats raw | −0.072 [−0.083, −0.056] | Δ < 0 | ✅ **−0.019** |
| C3 | whitening has the lowest PIP **and** the worst usefulness | PIP 0.179 / class-NN 0.388 | lowest PIP, class-NN < raw | ✅ **0.0065 / 0.288 vs 0.717** |
| C4 | the *ordering* correlates | — | Spearman ≥ 0.70 | ✅ **+0.969** (15 arms), **+0.902** (9 non-SPEX arms) |

C4 is the one that matters: it says the local test ranks methods the way the GPU test does, so it can be
used to *screen* ideas without burning GPU hours.

---

## 1. The data layer

`probes/fetch_real_text.py` → `data/real_text/*.jsonl` + `MANIFEST.json` (repository, path, commit, blob SHA,
file SHA-256, per-class counts, slice seed). Everything is pulled through `api.github.com`, because that is
the only dataset host this sandbox can reach.

| corpus | classes | docs kept | source | same as the GPU run? |
|---|---|---|---|---|
| `agnews` | 4 | 2,000 | `mhjabreel/CharCnn_Keras:data/ag_news_csv/test.csv` | **yes** (Zhang et al. 2015 AG News) |
| `reuters` | 5 | 2,050 | `nltk/nltk_data:packages/corpora/reuters.zip` | no — substitute |
| `trec` | 5 | 2,586 | `Sandipan99/POLAR:…/TREC/data/train_5500.label` | no — substitute |

Two documented deviations from the GPU corpora, both forced:

- **20-Newsgroups** is distributed through figshare (blocked) and no clean GitHub mirror exists — the one
  54 MB mirror is a third-party pickle, which this project does not unpickle.
- **`dair-ai/emotion`** lives on HuggingFace (blocked). Its GitHub repo carries a README only.
- Reuters `grain` (51 single-label documents after the multi-label filter) and TREC `ABBR` (86) are
  **dropped**, not under-sampled: `MIN_CLASS_DOCS = 300`. That is why the class counts are 4/5/5.

Slices are disjoint and class-balanced: train 900 · anchor 350 · query 120 per corpus.

## 2. The test

`probes/realtext_lab.py`. **Every stage after the encoder output is the GPU runner's own code**, imported
from `probes/spex_kaggle.py`: `apply_arm`, `arm_slate`, `evaluate_arm`, `pair_metrics_G`, `quality`,
`retrieval_metrics`, `fit_linear_extension`, `pip_matrix`, `arm_pair_stats`, `boot_over_runs`. No arm is
re-implemented here, so an arm cannot behave differently for a coding reason.

Two things differ from the GPU run, and only two:

| | GPU | local |
|---|---|---|
| corpus | 20ng / agnews / emotion | agnews / reuters / trec (§1) |
| encoder | `all-MiniLM-L6-v2`, fine-tuned 200 steps (lr 3e-5, batch 32) | TF-IDF → SVD(384) fitted on train only, then a 384→384 **linear map fine-tuned from the identity for 200 steps** with two-view InfoNCE (temp 0.05, dropout 0.10, Adam) |

The second row is the structural point: **every run starts from the same place**. That is what a
fine-tuned checkpoint does, and it is the thing the old proxy did not do. `lr = 4e-4` was calibrated
(`--sweep`) so that the raw cross-seed PIP lands in the GPU's order of magnitude rather than at ~0 (where
no arm can be ordered) or >>1 (where the representation is destroyed); that is a calibration of the
instrument, and every arm sees the same six runs.

## 3. Result — local vs GPU, per arm (pooled PIP, lower is better)

| arm | local | GPU | local − GPU | class-NN local / GPU |
|---|---|---|---|---|
| whiten | **0.0065** | **0.1794** | −0.173 | 0.288 / 0.388 |
| raw_pca | 0.1951 | 0.3560 | −0.161 | 0.716 / 0.618 |
| spectral_r | 0.1951 | 0.3560 | −0.161 | 0.716 / 0.618 |
| standardise | 0.2184 | 0.2766 | −0.058 | 0.539 / 0.616 |
| **raw** | 0.2376 | 0.3626 | −0.125 | **0.717 / 0.615** |
| gauge_rot / gauge_perm | 0.2376 | 0.3626 | −0.125 | 0.717 / 0.615 |
| combo | 0.2672 | 0.4267 | −0.159 | 0.714 / 0.615 |
| combo_norand | 0.2684 | 0.4240 | −0.156 | 0.714 / 0.615 |
| spex_rel | 0.2930 | 0.4739 | −0.181 | 0.713 / 0.616 |
| **spex_b1** | **1.5173** | **1.5164** | +0.001 | 0.714 / 0.610 |
| spex_b2 / h1 / norand / b6 | 1.5178 – 1.5240 | 1.5164 – 1.5172 | +0.001 – +0.007 | 0.713 / 0.610 |

Per corpus (local): raw 0.307 / 0.151 / 0.256 · spex 2.695 / 0.566 / 1.291 (agnews / reuters / trec).
Spearman +0.969 over 15 arms, +0.902 over the 9 non-SPEX arms. Figure:
`results/figures/calib_local_vs_gpu.png`.

An accidental but useful sanity check: the SPEX number is 1.5173 locally and 1.5164 on the GPU. The two
encoders are unrelated, so that agreement is a coincidence of the clip geometry — but it says the
transformation, not the encoder, is setting that value.

## 4. Why the old test said the opposite — the decomposition

The proxy's own ablation table (`results/tables/m6_ablation.csv`, holdout, total reduction
0.2424 → 0.0512 = 0.1912) splits the advantage like this:

| step | PIP | share of the total reduction | guardrails |
|---|---|---|---|
| raw sphere (per-run random init) | 0.2424 | — | pass |
| **+ data-frame init only** | **0.1015** | **73.7 %** | pass |
| + EMA | 0.0702 | 16.4 % | pass |
| + 6 heads × 1 step | 0.0603 | 5.2 % | **fail** |
| + clip 10 only | 0.0496 | 5.6 % | **fail** |
| **SPEX** (clip + exchange) | 0.0512 | 100 % | pass |

Read that first row twice. **Nearly three quarters of SPEX's advantage came from giving the method a
deterministic start at the data's own frame while leaving the `raw` baseline at a random initialisation.**
That is not a mechanism; it is an unfair comparison, and it was invisible because the ablation table
reports the baseline as one number and the atoms as cumulative deltas. The second finding is that the
remaining 26 % is split between EMA (a smoother optimisation path) and the ensemble + clip, and the last
two rows **individually fail the rank guardrail**.

Now the same three components on the real encoder:

| component | what it was worth in the proxy | what it is worth on a fine-tuned encoder | evidence |
|---|---|---|---|
| data-frame / shared init | 74 % | **0** — every run already starts from the identical checkpoint | GPU guardrail: same seed ⇒ W ≈ 1.5e-6 |
| EMA / view consistency | 16 % | **0** — `no_ema` and `no_view` are identical to 4 decimals | `KAGGLE_ENCODER_RESULTS.md` §3 |
| head ensemble | 5 % | **0.03 %** (1 head vs 6) — the heads cannot see run variance | same |
| rank clip | 5 % | **negative and monotone**: keep 10 → 1.516, 64 → 0.596, 128 → 0.442 | same |

### 4.1 The ladder — is it the data?

Second hypothesis to kill: maybe real text geometry is what kills the method. `probes/calib_ladder.py` runs
the **post-hoc** arms in a 2×2×2 grid (data × init × width) with everything else held fixed — same
objective, same seeds, same arms, same metrics:

| cell | data | init | width | PIP(raw) | PIP(spex) | Δ(spex − raw) | verdict |
|---|---|---|---|---|---|---|---|
| D0_I0_W0 | synthetic | per-run | 12 | 0.691 | 0.694 | **+0.003** | spex loses |
| D0_I0_W1 | synthetic | per-run | 128 | 0.196 | 0.368 | +0.172 | spex loses |
| D0_I1_W0 | synthetic | shared | 12 | 0.248 | 0.267 | +0.019 | spex loses |
| D0_I1_W1 | synthetic | shared | 128 | 0.024 | 0.073 | +0.049 | spex loses |
| D1_I0_W0 | real | per-run | 12 | 4.662 | 5.072 | +0.410 | spex loses |
| D1_I0_W1 | real | per-run | 128 | 1.455 | 4.665 | +3.210 | spex loses |
| D1_I1_W0 | real | shared | 12 | 0.797 | 1.154 | +0.357 | spex loses |
| D1_I1_W1 | real | shared | 128 | 0.319 | 2.140 | +1.821 | spex loses |

**The sign never flips.** Not with the proxy's own data, not with its own initialisation policy, not at
its own width: once SPEX is applied *to the output* rather than *inside the loop*, it loses everywhere,
and it loses worst where the encoder is realistic (shared init, wide output). So the old verdict was
**not a data problem** — which is what the owner's first hypothesis asked us to test.

*Caveat, stated plainly:* the ladder's engine is not the old engine. It uses the same objective for the
fine-tune in every cell (two-view InfoNCE, 200 steps) where the proxy used a target-similarity objective
for 6 steps. So the ladder isolates the three flags against a fixed optimiser; the claims about the
*components'* worth come from the proxy's own table above and from the GPU ablations, not from the ladder.

### 4.2 The one-sentence diagnosis

The proxy measured **a training-time intervention on a randomly initialised map**; the GPU run measured
**a post-hoc transformation of a fine-tuned checkpoint's output**. Both of the conditions that made the
intervention work — initialisation noise to remove, and a loop to intervene inside — are absent from the
second setting, so the method had nothing to buy and the clip had something to destroy.

## 5. What this changes

- **the write-up cannot claim the proxy number.** `write-up.md` §6's "rank 1 of 22" is now formally attributed:
  74 % init artefact, 16 % smoother optimisation, 10 % ensemble + clip, and 0 % of it transfers. That is a
  defensible negative result *with a mechanism*, not a failed tuning attempt.
- **The proxy as an instrument is retired for method selection.** No future candidate may be selected on
  `stability_lab` alone. The instrument is `probes/realtext_lab.py`, and its verdict must agree in sign with
  the GPU run on the slate before anything is called a result.
- **The next method has a precondition the old one ignored**: it must either work *inside* the fine-tune
  (where the run-level variance actually is) or be a post-processing step that survives the fairness
  comparison against standardisation and whitening, which are two lines and are already Pareto-dominant.
- **An idea worth one experiment, not a rewrite**: the only variance that exists on a fine-tuned encoder is
  the *run*, so an ensemble over runs (H = 2–4 cheap fine-tunes, average the Grams) is the one mechanism
  whose target is non-empty by construction. That is `KAGGLE_ENCODER_RESULTS.md` §6 route (2), and the
  calibrated local test can now screen it before it costs a GPU hour.

## 6. Limits

- Two of three corpora are substitutes for the GPU corpora (§1); class counts are 4/5/5, not 4/5/6.
- The local encoder is TF-IDF+SVD with a linear fine-tune, not a transformer. It reproduces the *ordering*
  of the arms and the *sign* of every delta, and it does not reproduce the absolute PIP values — it should
  not be used to quote one.
- 900 train / 350 anchor / 120 query per corpus, 6 runs, one lr regime, one width. Smaller than the GPU
  run in every dimension.
- `spex_rel`, `combo` and `raw_pca` are present but the ladder's reduced slate (§4.1) omits them, because
  at width 12 the PCA-to-128 step they contain is undefined.

## 7. Reproduce

```bash
python3 probes/fetch_real_text.py      # ~10 s, needs api.github.com; writes data/real_text + MANIFEST
python3 probes/realtext_lab.py         # ~95 s, 2 vCPU -> results/{json,csv}/realtext_* (Spearman + checks)
python3 probes/calib_ladder.py         # ~46 s -> results/{json,csv}/calib_ladder.*
python3 probes/kaggle_figures.py       # re-draws every figure from the committed results
```
