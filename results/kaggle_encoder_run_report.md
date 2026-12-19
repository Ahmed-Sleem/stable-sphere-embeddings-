# SPEX on a real encoder — run report

```
{
 "python": "3.13.16",
 "numpy": "2.1.3",
 "torch": "2.11.0+cu130",
 "cuda": "13.0",
 "gpus": [
  "Tesla T4",
  "Tesla T4"
 ],
 "device": "cuda",
 "mode": "quick",
 "preset": {
  "n_train": 3000,
  "n_anchor": 800,
  "n_query": 200,
  "steps": 200,
  "seeds": 6,
  "maxlen": 64,
  "batch": 32
 },
 "model": "sentence-transformers/all-MiniLM-L6-v2"
}
```

Encoder: **sentence-transformers/all-MiniLM-L6-v2** · k = 128 · anchor pool 800 · query set 200 · seeds [11, 12, 13, 14, 15, 16] · regimes ['low']

## A. Main comparison (pooled over datasets and regimes, lower PIP is better)

| arm | S | R | class_nn | gram_std | ndcg10 | recall100 | mrr | fidelity | fidelity_lab | eff_rank | hubness | W |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| whiten | 0.1794 | 7.44e+04 | 0.3880 | 0.0372 | 0.4297 | 0.1542 | 0.7140 | 0.9299 | 0.9983 | 380.5419 | 0.3018 | 2.6e-06 |
| standardise | 0.2766 | 1.84e+05 | 0.6164 | 0.0872 | 0.6343 | 0.2705 | 0.8090 | 0.7022 | 0.9717 | 177.1041 | 0.7722 | 1.6e-06 |
| spectral_r | 0.3560 | 2.14e+05 | 0.6181 | 0.1084 | 0.6373 | 0.2765 | 0.8050 | 0.7347 | 0.9695 | 100.6511 | 0.7699 | 1.9e-06 |
| raw_pca | 0.3560 | 2.14e+05 | 0.6181 | 0.1084 | 0.6373 | 0.2765 | 0.8050 | 0.7347 | 0.9695 | 100.6511 | 0.7699 | 1.9e-06 |
| gauge_perm | 0.3626 | 2.64e+05 | 0.6151 | 0.0878 | 0.6313 | 0.2700 | 0.8089 | 0.4108 | 0.9084 | 174.2803 | 1.1248 | 1.5e-06 |
| raw | 0.3626 | 2.64e+05 | 0.6151 | 0.0878 | 0.6313 | 0.2700 | 0.8089 | 0.4108 | 0.9084 | 174.2803 | 1.1248 | 1.5e-06 |
| gauge_rot | 0.3626 | 2.64e+05 | 0.6151 | 0.0878 | 0.6313 | 0.2700 | 0.8089 | 0.4108 | 0.9084 | 174.2803 | 1.1248 | 1.5e-06 |
| combo_norand | 0.4240 | 2.46e+05 | 0.6154 | 0.1070 | 0.6350 | 0.2732 | 0.8060 | 0.4884 | 0.9207 | 101.0720 | 0.9479 | 1.8e-06 |
| combo | 0.4267 | 2.48e+05 | 0.6154 | 0.1072 | 0.6351 | 0.2732 | 0.8055 | 0.4867 | 0.9199 | 101.0327 | 0.9605 | 1.8e-06 |
| spex_rel | 0.4739 | 2.76e+05 | 0.6162 | 0.1144 | 0.6352 | 0.2752 | 0.8059 | 0.5020 | 0.9127 | 87.1016 | 0.9594 | 1.9e-06 |
| spex_b1 | 1.5164 | 7.31e+05 | 0.6100 | 0.2873 | 0.6091 | 0.3110 | 0.7420 | 2.0335 | 0.9065 | 9.3898 | 0.5751 | 2.5e-06 |
| spex_norand | 1.5164 | 7.31e+05 | 0.6100 | 0.2873 | 0.6091 | 0.3110 | 0.7420 | 2.0334 | 0.9066 | 9.3900 | 0.5759 | 2.5e-06 |
| spex_b2 | 1.5164 | 7.31e+05 | 0.6100 | 0.2873 | 0.6090 | 0.3110 | 0.7421 | 2.0334 | 0.9066 | 9.3899 | 0.5743 | 2.5e-06 |
| spex_h1 | 1.5169 | 7.31e+05 | 0.6101 | 0.2873 | 0.6088 | 0.3110 | 0.7415 | 2.0334 | 0.9066 | 9.3899 | 0.5697 | 2.5e-06 |
| spex_b6 | 1.5172 | 7.3e+05 | 0.6099 | 0.2875 | 0.6089 | 0.3110 | 0.7417 | 2.0328 | 0.9067 | 9.3917 | 0.5715 | 2.5e-06 |

## B. Per dataset (PIP, mean over runs pairs)

| arm | ('20ng', 'low') | ('agnews', 'low') | ('emotion', 'low') |
|---|---|---|---|
| combo | 0.4741 | 0.5256 | 0.2803 |
| combo_norand | 0.4730 | 0.5217 | 0.2772 |
| gauge_perm | 0.3835 | 0.4518 | 0.2523 |
| gauge_rot | 0.3835 | 0.4518 | 0.2523 |
| raw | 0.3835 | 0.4518 | 0.2523 |
| raw_pca | 0.4017 | 0.4283 | 0.2382 |
| spectral_r | 0.4017 | 0.4283 | 0.2382 |
| spex_b1 | 1.7778 | 1.8596 | 0.9116 |
| spex_b2 | 1.7778 | 1.8597 | 0.9118 |
| spex_b6 | 1.7779 | 1.8604 | 0.9134 |
| spex_h1 | 1.7781 | 1.8605 | 0.9119 |
| spex_norand | 1.7779 | 1.8597 | 0.9117 |
| spex_rel | 0.5209 | 0.5833 | 0.3176 |
| standardise | 0.3046 | 0.3360 | 0.1893 |
| whiten | 0.1977 | 0.2214 | 0.1190 |

## C. Usefulness per dataset (class-NN purity / nDCG@10)

**class-NN purity**

| arm | ('20ng', 'low') | ('agnews', 'low') | ('emotion', 'low') |
|---|---|---|---|
| combo | 0.7292 | 0.6995 | 0.4175 |
| combo_norand | 0.7289 | 0.6996 | 0.4177 |
| gauge_perm | 0.7282 | 0.6982 | 0.4190 |
| gauge_rot | 0.7282 | 0.6982 | 0.4190 |
| raw | 0.7282 | 0.6982 | 0.4190 |
| raw_pca | 0.7322 | 0.7069 | 0.4151 |
| spectral_r | 0.7322 | 0.7069 | 0.4151 |
| spex_b1 | 0.7452 | 0.7125 | 0.3722 |
| spex_b2 | 0.7452 | 0.7126 | 0.3722 |
| spex_b6 | 0.7454 | 0.7123 | 0.3721 |
| spex_h1 | 0.7452 | 0.7125 | 0.3725 |
| spex_norand | 0.7453 | 0.7125 | 0.3723 |
| spex_rel | 0.7300 | 0.7023 | 0.4162 |
| standardise | 0.7303 | 0.7021 | 0.4167 |
| whiten | 0.3889 | 0.4347 | 0.3403 |

**nDCG@10**

| arm | ('20ng', 'low') | ('agnews', 'low') | ('emotion', 'low') |
|---|---|---|---|
| combo | 0.7654 | 0.7432 | 0.3966 |
| combo_norand | 0.7656 | 0.7431 | 0.3964 |
| gauge_perm | 0.7574 | 0.7399 | 0.3967 |
| gauge_rot | 0.7574 | 0.7399 | 0.3967 |
| raw | 0.7574 | 0.7399 | 0.3967 |
| raw_pca | 0.7698 | 0.7483 | 0.3940 |
| spectral_r | 0.7698 | 0.7483 | 0.3940 |
| spex_b1 | 0.7614 | 0.7333 | 0.3325 |
| spex_b2 | 0.7613 | 0.7333 | 0.3324 |
| spex_b6 | 0.7613 | 0.7332 | 0.3321 |
| spex_h1 | 0.7612 | 0.7330 | 0.3321 |
| spex_norand | 0.7613 | 0.7332 | 0.3327 |
| spex_rel | 0.7665 | 0.7451 | 0.3938 |
| standardise | 0.7610 | 0.7457 | 0.3961 |
| whiten | 0.4579 | 0.4888 | 0.3423 |

## D. Replay floor W (measured, per arm, worst dataset)

| arm | 20ng | agnews | emotion |
|---|---|---|---|
| combo | 1.70e-06 | 1.76e-06 | 1.66e-06 |
| combo_norand | 1.70e-06 | 1.76e-06 | 1.68e-06 |
| gauge_perm | 1.51e-06 | 1.53e-06 | 1.04e-06 |
| gauge_rot | 1.51e-06 | 1.53e-06 | 1.04e-06 |
| raw | 1.51e-06 | 1.53e-06 | 1.04e-06 |
| raw_pca | 1.50e-06 | 1.69e-06 | 1.94e-06 |
| spectral_r | 1.50e-06 | 1.69e-06 | 1.94e-06 |
| spex_b1 | 2.51e-06 | 2.10e-06 | 1.52e-06 |
| spex_b2 | 2.51e-06 | 2.10e-06 | 1.52e-06 |
| spex_b6 | 2.51e-06 | 2.11e-06 | 1.53e-06 |
| spex_h1 | 2.51e-06 | 2.10e-06 | 1.52e-06 |
| spex_norand | 2.51e-06 | 2.10e-06 | 1.52e-06 |
| spex_rel | 1.72e-06 | 1.87e-06 | 1.49e-06 |
| standardise | 1.35e-06 | 1.64e-06 | 1.55e-06 |
| whiten | 2.16e-06 | 2.60e-06 | 2.55e-06 |

## E. Ablations

| ablation | PIP | rho | jaccard10 | class_nn | ndcg10 | eff_rank |
|---|---|---|---|---|---|---|
| ('head/keep/LOO', 'no_spec') | 0.4386 | 0.8304 | 0.4819 | 0.6155 | 0.6354 | 100.8583 |
| ('head/keep/LOO', 'keep128') | 0.4415 | 0.8289 | 0.4813 | 0.6155 | 0.6354 | 100.8236 |
| ('head/keep/LOO', 'keep106') | 0.4758 | 0.8253 | 0.4731 | 0.6164 | 0.6347 | 86.4200 |
| ('head/keep/LOO', 'keep64') | 0.5961 | 0.8134 | 0.4422 | 0.6177 | 0.6339 | 55.5653 |
| ('head/keep/LOO', 'keep32') | 0.8412 | 0.7924 | 0.3846 | 0.6186 | 0.6306 | 29.1570 |
| ('dim_k=192', 'spex_k192') | 1.4596 | 0.7499 | 0.2404 | 0.6098 | 0.6081 | 9.3204 |
| ('head/keep/LOO', 'no_agg_agree') | 1.5164 | 0.7467 | 0.2412 | 0.6100 | 0.6091 | 9.3898 |
| ('head/keep/LOO', 'heads6') | 1.5164 | 0.7467 | 0.2412 | 0.6100 | 0.6091 | 9.3898 |
| ('head/keep/LOO', 'no_ema') | 1.5164 | 0.7467 | 0.2412 | 0.6100 | 0.6091 | 9.3898 |
| ('head/keep/LOO', 'keep10') | 1.5164 | 0.7467 | 0.2412 | 0.6100 | 0.6091 | 9.3898 |
| ('dim_k=128', 'spex_k128') | 1.5164 | 0.7467 | 0.2412 | 0.6100 | 0.6091 | 9.3898 |
| ('head/keep/LOO', 'heads3') | 1.5164 | 0.7467 | 0.2411 | 0.6100 | 0.6089 | 9.3898 |
| ('head/keep/LOO', 'no_view') | 1.5164 | 0.7467 | 0.2412 | 0.6100 | 0.6091 | 9.3898 |
| ('head/keep/LOO', 'heads2') | 1.5166 | 0.7466 | 0.2411 | 0.6100 | 0.6089 | 9.3899 |
| ('head/keep/LOO', 'heads1') | 1.5169 | 0.7466 | 0.2412 | 0.6101 | 0.6088 | 9.3899 |
| ('dim_k=96', 'spex_k96') | 1.5470 | 0.7448 | 0.2413 | 0.6104 | 0.6097 | 9.4394 |
| ('dim_k=64', 'spex_k64') | 1.5893 | 0.7432 | 0.2441 | 0.6107 | 0.6103 | 9.5128 |
| ('head/keep/LOO', 'no_pca') | 1.8652 | 0.6308 | 0.1443 | 0.4827 | 0.4888 | 9.4749 |

## F. Guardrails (these decide whether A–E may be quoted)

| check | result | detail |
|---|---|---|
| mode is not the smoke preset | PASS | MODE=quick |
| encoder is a real pretrained checkpoint | PASS | sentence-transformers/all-MiniLM-L6-v2 |
| >= 6 encoder runs per dataset | PASS | 6 seeds |
| anchor pool >= 500 | PASS | 800 anchors |
| every arm output finite | PASS |  |
| every embedding is unit-norm | PASS | max |‖z‖-1| = 1.0e-15 |
| rotation gauge does not move PIP | PASS | max |Δ PIP| = 5.6e-17 |
| permutation gauge does not move PIP | PASS | max |Δ PIP| = 1.1e-16 |
| two rank-k truncation paths agree | PASS | max |Δ PIP| = 5.6e-17 |
| query extension is faithful | PASS | worst median row cosine = 0.9995 |
| all requested datasets loaded | PASS |  |

## G. What to paste back

1. this file (`run_report.md`), 2. `arms_summary.csv`, 3. `ablation_summary.csv`, 4. `all_results.json` if it is under a few MB.