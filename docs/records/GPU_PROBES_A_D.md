# GPU probes A–D — what the real encoder actually does

Everything here is measured on `sentence-transformers/all-MiniLM-L6-v2` (22.7M params), agnews, 3 seeds
(11/12/13), 150 or 200 steps × batch 32, lr 3e-5, 2×T4. Split: train 3000 · anchor 600 · query 150.

**This document supersedes the CPU-instrument claims wherever they disagree.** The CPU engine was a TF-IDF→SVD
emulation with a linear map; the real encoder behaves differently, and the difference is the finding.

---

## 1. The measurement instrument is reproducible across sessions

`A_base_t05` (probe A) and `D_base` (probe D) are the same configuration run in two different Kaggle sessions:
PIP **0.27607** both times, class-NN 0.7133 both times. The pipeline is stable enough to compare arms across runs.

## 2. Probe D — variance-reduction levers (150 steps)

| arm | lever | PIP | class-NN | nDCG@10 | r@100 | rank | drift |
|---|---|---|---|---|---|---|---|
| `D_base` | reference | 0.2761 | 0.713 | 0.761 | 0.362 | 159 | 0.032 |
| `D_order` | seed-independent batch order | 0.3572 | 0.701 | 0.751 | 0.353 | 158 | 0.061 |
| `D_ema99` | Polyak 0.99 | 0.1739 | 0.719 | 0.771 | 0.369 | 156 | 0.012 |
| `D_ema999` | Polyak 0.999 | 0.0289 | 0.717 | 0.777 | 0.372 | 155 | 0.0003 |
| `D_anchor10` | Gram anchor w=0.10 | 0.2165 | 0.717 | 0.765 | 0.365 | 158 | 0.023 |
| `D_sharp_ema` | T=0.010 + Polyak 0.99 | 0.2341 | **0.733** | **0.787** | **0.388** | 148 | 0.015 |
| `D_order_ema` | order + Polyak 0.99 | 0.2114 | 0.709 | 0.760 | 0.361 | 157 | 0.019 |
| `D_sharp_order` | T=0.010 + order | 0.3873 | **0.738** | 0.784 | 0.392 | 138 | 0.068 |
| `D_early40` | control: 40 steps | 0.2120 | 0.719 | 0.774 | 0.372 | 154 | 0.013 |

## 3. The finding that matters: PIP is dominated by drift

Across the nine probe-D arms, **drift → PIP correlates at r = +0.917 (Spearman +0.917)**, while drift → class-NN
is flat (r = +0.05). In this regime PIP is not measuring "instability" in any abstract sense; it is measuring
**how far fine-tuning moved the encoder away from the pretrained one**.

The drift-matched table, which is the only fair comparison:

| drift | arm | PIP | class-NN |
|---|---|---|---|
| 0.0003 | `ema999` | 0.0289 | 0.717 |
| 0.012 | `ema99` | 0.1739 | 0.719 |
| 0.013 | `early40` | 0.2120 | 0.719 |
| 0.015 | `sharp_ema` | 0.2341 | 0.733 |
| 0.019 | `order_ema` | 0.2114 | 0.709 |
| 0.023 | `anchor10` | 0.2165 | 0.717 |
| 0.032 | `base` | 0.2761 | 0.713 |
| 0.061 | `order` | 0.3572 | 0.701 |
| 0.068 | `sharp_order` | 0.3873 | 0.738 |

- `ema999` is **not** a stable trained model: with decay 0.999 over 150 steps the average is dominated by the
  initial weights (drift 0.0003). Its PIP of 0.029 is "almost did not train", not a method.
- At **matched drift** (0.012–0.013) EMA 0.99 gives PIP 0.174 against early-stopping's 0.212 — a real but modest
  **−18 %**, at identical quality (0.719 vs 0.719). This is the only genuine variance-reduction evidence so far.
- `sharp_ema` at drift 0.015 beats both on *quality* (0.733 / 0.787 / 0.388) while giving up PIP (0.234).

## 4. Probe A — the temperature schedule, re-read against drift

| arm | T̄ | PIP | class-NN | nDCG | r@100 | rank | drift |
|---|---|---|---|---|---|---|---|
| `A_base_t05` | 0.050 | 0.2761 | 0.713 | 0.761 | 0.362 | 159 | 0.032 |
| `A_soft_t30` | 0.300 | 0.1647 | 0.681 | 0.724 | 0.318 | 155 | 0.114 |
| `A_sharp_t01` | 0.010 | 0.3661 | 0.736 | 0.785 | 0.390 | 144 | 0.042 |
| `A_anneal_30_01` | 0.155 | 0.1435 | 0.642 | 0.694 | 0.288 | 169 | 0.097 |
| `A_anneal_30_08` | 0.190 | 0.1152 | 0.629 | 0.681 | 0.277 | 172 | 0.103 |
| `A_adapt` | 0.255 | 0.1431 | 0.638 | 0.690 | 0.284 | 169 | 0.115 |
| `A_anneal_late` | 0.241 | 0.1850 | 0.648 | 0.696 | 0.290 | 165 | 0.111 |

Within probe A, PIP and class-NN correlate at **+0.94 (Spearman +0.96)**: one axis, stability bought with quality,
≈0.015 class-NN per 10 % PIP. Pooled with probe D the picture resolves into **two regimes**:

| drift band | n arms | mean class-NN | mean nDCG | mean PIP |
|---|---|---|---|---|
| [0.00, 0.02) | 5 | 0.719 | 0.774 | 0.172 |
| [0.02, 0.05) | 3 | 0.722 | 0.770 | 0.286 |
| [0.05, 0.09) | 2 | 0.720 | 0.768 | 0.372 |
| **[0.09, 0.13)** | **5** | **0.648** | **0.697** | **0.150** |

**Quality is flat below drift ≈ 0.09 and falls off a cliff above it.** Every arm that produced a large PIP
reduction through temperature (soft 0.114, anneal 0.097–0.103, adapt 0.115) sits *in the collapsed band*. So its
"stability" is not stability: it is a smoothed embedding that no longer fits instance detail, and the seed
variance falls because the model has stopped learning anything seed-specific.

## 5. What this does to the claims

| claim as previously written | status on the real encoder |
|---|---|
| "order owns two thirds of the disagreement" | **unproven and unstable**: −11 % at 200 steps (larger run) but **+29 %** at 150 steps (probe D). Sign flips with budget and corpus. |
| "annealing gives ~60 % less disagreement with accuracy going up" | **refuted**: −48 % PIP with −0.071 class-NN, −0.067 nDCG, −0.074 recall. |
| "adaptive controller lands at the near-optimal temperature" | **true but empty**: it reproduces the anneal (T̄ 0.255, PIP 0.143, cnn 0.638) — it inherits the collapse, it does not avoid it. |
| "the temperature optimum is interior" | **still true**, and now explained: the "sharp" side is high-PIP/safe-quality, the "soft" side is low-PIP/collapsed-quality. The interior optimum is the drift cliff, not a sweet spot of stability. |
| "PIP measures seed instability" | **confounded**: PIP ≈ drift (r = +0.92) below the cliff. Any stability claim must be drift-matched. |
| new: Polyak averaging | **survives**: −18 % PIP at matched drift and equal quality. Modest, standard, honest. |
| new: sharp temperature T=0.01 | **quality lever**: class-NN 0.736 / nDCG 0.785 / r@100 0.390 vs base 0.713 / 0.761 / 0.362, at **+33 % PIP**. It is the best embedding in the study and the least stable one. |

## 6. What the paper can still be (unchanged in kind, changed in content)

1. **The measurement, done properly**: the source decomposition, the drift confound we found ourselves, and the
   drift-matched evaluation protocol. That protocol is the methodological contribution — it is what stops anyone
   (including us) from reporting "60 % more stable" when they only trained less.
2. **The trade-off law**: below drift 0.09 quality is flat and PIP rises with drift; above it quality collapses.
   Two regimes, one boundary, measured.
3. **One honest method claim**: Polyak averaging reduces spread at matched drift without costing quality; sharp
   temperature buys quality. Both are standard components; the contribution is knowing where the cliff is.

## 7. What must be measured next (queued)

- **Drift-matched sweep** — *implemented as probe E* in `kaggle/spex_probe.py`. Four levers (base, ordering,
  Polyak 0.99, sharp T=0.010), each swept over a **per-lever** learning-rate grid chosen so all four reach the
  same drift window; 150 steps, 3 seeds, 16 arms, ~12 min. PIP is compared by interpolating inside each lever's
  own drift curve, so "matched drift" is enforced rather than assumed. Verdict vocabulary: GENUINE STABILISER /
  STABILITY BOUGHT WITH QUALITY / SAME AS TRAINING LESS / HURTS. Built-in check: `E_base_lr30` is the same
  configuration as `D_base` and must reproduce PIP 0.2761, drift 0.032.
- **Ordering at matched drift** — the sign flip (−11 % vs +29 %) must be resolved before the claim is written.
- **Cliff localisation** — bisect drift ∈ {0.07 … 0.11} with 5 arms to put the boundary inside ±0.01.
- **Second corpus** — every number here is agnews only.

## 8. Artefacts

`/kaggle/working/spex_probe/probe_A_agnews.json`, `probe_D_agnews.json`, per-seed embeddings under
`spex_probe/state/`. Probe code: `kaggle/spex_probe.py` (probes A–D, `PROBE` at the top).
