# GPU probes — what the real encoder actually does

`A`, `B`, `C`, `D`, `E`, `F` … appended as they run.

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

> **CORRECTION (probe E, below).** That "cliff at drift ≈ 0.09" is **confounded with the temperature regime**.
> Probe E measures base quality out to drift 0.069 and finds it essentially intact (0.719 → 0.706), i.e.
> **−0.0010 class-NN per 0.01 drift**. Extrapolating base to drift 0.10 predicts **0.707**, but the probe-A arms
> that actually sat there measured 0.629–0.648 — roughly **0.06 below** what their drift alone explains. So most
> of the "cliff" is the *soft/annealed objective*, not the distance travelled. Probe F tests this directly. Keep
> the table, drop the cliff interpretation until F reports.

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

---

## 9. Probe E — the drift-matched sweep (16 arms, 150 steps, ~10 min)

The question: since PIP tracks drift at r = +0.92, is any lever a *stabiliser* or are they all just slower
optimisers? Four levers, four learning rates each, lr grid chosen per lever so all four curves reach the same
drift window. Compared by interpolating **inside each lever's own curve** at three matched drift values.

**Harness check first:** `E_base_lr30` = the same configuration as `D_base` → PIP **0.2761**, class-NN **0.713**,
drift **0.0324**. Reproduced to four decimals in a different session. The two-T4 pipeline is sound.

| lever | lr grid | PIP | class-NN | drift |
|---|---|---|---|---|
| base | 1e-5 / 2e-5 / 3e-5 / 4e-5 | .1145 / .2071 / .2761 / .3289 | .716 / .716 / .713 / .712 | .0044 / .0162 / .0324 / .0506 |
| order | 5e-6 / 1e-5 / 1.5e-5 / 2.5e-5 | .0711 / .1352 / .1932 / .2993 | .716 / .715 / .713 / .708 | .0017 / .0068 / .0151 / .0417 |
| ema99 | 3e-5 / 5e-5 / 7e-5 / 9e-5 | .1739 / .2500 / .3202 / .3814 | .719 / .716 / .711 / .706 | .0116 / .0275 / .0476 / .0688 |
| sharp | 8e-6 / 1.5e-5 / 2.5e-5 / 3.5e-5 | .1106 / .2015 / .3160 / .4101 | .725 / .730 / .734 / .738 | .0036 / .0120 / .0304 / .0559 |

### 9.1 There is no stabiliser

Pooled over 16 arms: **drift → PIP r = +0.955, ρ = +0.985**. The per-lever fits are the whole story:

| lever | PIP = a + b·drift | R² | b relative to base |
|---|---|---|---|
| base | +0.115 + 4.51·drift | 0.95 | 1.00× |
| order | +0.088 + 5.30·drift | 0.95 | **1.17×** |
| ema99 | +0.142 + 3.59·drift | 0.99 | **0.80×** |
| sharp | +0.119 + 5.53·drift | 0.96 | **1.23×** |

Matched drift (common range 0.0116–0.0417), cells are PIP / class-NN:

| drift | base | order | ema99 | sharp |
|---|---|---|---|---|
| 0.0161 | 0.2068 / .716 | 0.1974 / .713 | 0.1955 / .718 | 0.2272 / **.731** |
| 0.0267 | 0.2517 / .714 | 0.2394 / .711 | 0.2458 / .717 | 0.2927 / **.733** |
| 0.0372 | 0.2900 / .713 | 0.2813 / .709 | 0.2837 / .714 | 0.3410 / **.735** |

| lever | ΔPIP at matched drift | Δclass-NN | verdict |
|---|---|---|---|
| order | **−4.5 %** | −0.003 | SAME AS TRAINING LESS |
| ema99 | **−2.3 %** | +0.002 | SAME AS TRAINING LESS |
| sharp | +16.3 % | **+0.019** | more PIP at the same drift — but for more quality |

Per-arm PIP seed-spread is 0.02–0.03 on a mean of 0.20–0.33, i.e. **8–12 % per arm**. The −4.5 % and −2.3 % are
inside that noise. So: **ordering and Polyak averaging are not stabilisers on a real encoder. Both are slower
optimisers, and once you match drift their advantage is gone.** That closes the whole "disagreement reduction"
programme as originally framed.

### 9.2 Sharpening inverts the quality–drift relationship

Fitting class-NN against drift per lever:

| lever | class-NN slope | per 0.01 drift |
|---|---|---|
| base | −0.098 | −0.0010 |
| order | −0.200 | −0.0020 |
| ema99 | −0.230 | −0.0023 |
| **sharp** | **+0.231** | **+0.0023** |

Three levers lose a little quality as they move; **sharpening gains quality as it moves**. `sharp` at drift
0.0559 reaches class-NN **0.738**, nDCG **0.786**, r@100 **0.392** — the best embedding in every probe so far,
and its advantage over base is constant-to-growing across the whole matched-drift range (+0.015, +0.019, +0.022).

### 9.3 What probe E settles, in one line each

1. **No lever beats drift.** PIP ≈ 3.6–5.5 × drift across four levers and sixteen arms (r = +0.955).
2. **Ordering is dead as a stability claim**: −4.5 % at matched drift, inside noise. The old "+67 %" was drift.
3. **Polyak is dead as a stability claim**: −2.3 % at matched drift, inside noise. The old "−89 %" was drift 0.0003.
4. **Sharpening is the only live lever, and it is a quality lever**: +0.019 class-NN at matched drift, positive slope.
5. **The "cliff at drift 0.09" is confounded with temperature** — see the correction in §4. Probe F decides it.

What the paper is now: PIP is not a stability metric, it is a drift proxy with a lever-dependent slope; the
methodological contribution is the *drift-matched protocol* that makes that visible; the constructive result is
that sharper contrastive training raises quality while moving further, so "more stable" and "better" are
opposite directions here.

---

## 10. Probe F — the temperature/drift confound (design, kept for the record)

Question: the "cliff at drift ≈ 0.09" (§4, corrected in §9.3) may be the *soft objective* rather than the
distance travelled. Four objectives, pushed past the alleged cliff to drift ≈ 0.15:

| lever | objective | lr grid | predicted drift |
|---|---|---|---|
| base | T = 0.050 | 6e-5 · 8e-5 · 1.1e-4 | 0.08 · 0.11 · 0.15 |
| sharp | T = 0.010 | 5e-5 · 8e-5 · 1.1e-4 | 0.07 · 0.12 · 0.16 |
| soft | T = 0.300 | 2e-5 · 3.5e-5 · 5e-5 | 0.08 · 0.13 · 0.18 |
| anneal | 0.300 → 0.010 | 1.5e-5 · 2.5e-5 · 3.5e-5 | 0.05 · 0.08 · 0.11 |
| base_dur *(control)* | T = 0.050, **700 steps at lr 3e-5** | 3e-5 | ~0.11 by duration, not by lr |

The control matters: base reaches drift 0.11 twice, once by a high learning rate and once by training longer at
the recipe lr. If the two agree, lr is not the confound and the comparison is clean.

Reads: (a) does base quality hold at drift 0.11 (cliff is temperature) or fall to 0.65 (cliff is drift);
(b) does sharp quality keep rising past 0.08; (c) is the annealed objective worse than *both* of its endpoints at
matched drift — probe A hints it is (anneal 0.642 vs soft 0.681 vs sharp 0.736).

---

## 11. Probe F — results: the cliff was not a cliff, and the soft temperature is a real stabiliser

13 arms, 150 steps (one at 700), 3 seeds, 588 s. No NaN steps anywhere, including lr 1.1e-4.

| family | objective | arms (drift → class-NN / PIP) |
|---|---|---|
| base | T = 0.050 | 0.096 → .702/.428 · 0.150 → .689/.523 · 0.245 → .669/.751 |
| sharp | T = 0.010 | 0.107 → **.740**/.502 · 0.230 → .726/.757 · 0.388 → .706/1.405 |
| soft | T = 0.300 | 0.096 → .695/**.130** · 0.124 → .676/.183 · 0.155 → .665/.238 |
| anneal | 0.300 → 0.010 | 0.072 → .675/.100 · 0.089 → .652/.132 · 0.104 → .633/.156 |
| base_dur | T = 0.050, **700 steps** at lr 3e-5 | 0.157 → .667/.586 |

### 11.1 There is no cliff — quality falls smoothly, at a family-specific rate

| family | class-NN = a + b·drift | rate per 0.01 drift | range fitted |
|---|---|---|---|
| sharp | 0.736 − 0.060·drift | −0.0006 | 0.004–0.388 |
| base | 0.720 − 0.203·drift | −0.0020 | 0.004–0.245 |
| soft | 0.739 − 0.493·drift | −0.0049 | 0.096–0.155 |
| anneal | 0.776 − 1.391·drift | −0.0139 | 0.072–0.104 |

Base at drift 0.096 measures **0.702**; §9 predicted 0.707 from the low-drift line. **The drift explanation holds
for base — the "cliff" was never a discontinuity.** But the *annealed* family sits far below its own drift
prediction, so part of the original probe-A collapse was the moving schedule after all. Both earlier readings
were half right; this table is the resolution.

### 11.2 At matched drift, the temperature is the trade-off knob

All four families reach drift 0.105, so the comparison needs no extrapolation except anneal's last arm:

| family | PIP | class-NN | ΔPIP vs base | Δclass-NN |
|---|---|---|---|---|
| sharp (T .01) | 0.499 | **0.740** | +12.4 % | **+0.040** |
| base (T .05) | 0.444 | 0.700 | — | — |
| **soft (T .30)** | **0.148** | 0.688 | **−66.8 %** | −0.012 |
| anneal (.30→.01) | 0.156 | 0.633 | −64.8 % | −0.067 |

**This is the finding of the whole campaign.** At a matched amount of movement, a *soft fixed* temperature gives
**two thirds less seed disagreement for 0.012 class-NN** — about one seed-sd, at the edge of resolution. That is
the original stability thesis, finally measured with the right control, and it is *not* an artefact of training
less: the soft arms move the same distance as base, they just move to more similar places across seeds.

It also kills the annealing schedule, which was our method of record:

- anneal reaches the same PIP reduction as soft (0.156 vs 0.148) but costs **0.067 class-NN instead of 0.012**.
- so **annealing is dominated by plain soft training** — same stability, five times the quality bill.
- anneal is also worse than *both* of its own endpoints at matched drift (soft .688, sharp .740, anneal .633),
  which is the signature of a moving target: the model spends part of the run at each objective and pays for both.

### 11.3 PIP is sublinear in drift

Base, seven arms spanning drift 0.004–0.245:

| drift | .0044 | .0162 | .0324 | .0506 | .0963 | .1501 | .2448 |
|---|---|---|---|---|---|---|---|
| PIP | .1145 | .2071 | .2761 | .3289 | .4284 | .5231 | .7511 |
| local slope | 7.85 | 4.26 | 2.90 | 2.18 | 1.76 | 2.41 | — |

**PIP = 1.29 · drift^0.45** (log-log R² = 0.994; a straight line fits only 0.973). The exponential scale of the
spread grows like √drift, not like drift. Any "PIP reduced by X %" headline therefore hides a non-linear
reduction in actual movement; quotes must be given at a stated drift.

### 11.4 Drift is not a sufficient statistic

The `base_dur` control reaches drift 0.157 by **700 steps at lr 3e-5**; base reaches 0.150 by **8e-5 for 150
steps**. Same drift, different path:

| path | drift | PIP | class-NN | rank |
|---|---|---|---|---|
| high lr, short | 0.150 | 0.523 | 0.689 | 158 |
| low lr, long | 0.157 | 0.586 | 0.667 | 161 |

Training longer at equal drift is **+12 % PIP and −0.022 class-NN worse**. So drift explains most of PIP but not
all of it; §10's matched-drift comparisons remain valid because within a family they compare *the same recipe at
different strengths*, but cross-family claims carry this caveat.

### 11.5 Effective rank: sharp concentrates, soft does not

| family | drift → effective rank |
|---|---|
| base | 0.096 → 159 · 0.150 → 158 · 0.245 → 150 |
| sharp | 0.107 → 133 · 0.230 → 123 · 0.388 → **112** |
| soft | 0.096 → 152 · 0.124 → 156 · 0.155 → 158 |
| anneal | 0.072 → 163 · 0.089 → 167 · 0.104 → 170 |

Sharpening *reduces* rank while raising class-NN: it concentrates the representation into fewer directions and
still classifies better. The soft arms keep full rank and simply move less per seed — so soft's low PIP is not
dimensional collapse, which was the obvious alternative explanation.

### 11.6 State of the project after F

The paper is now about a **measured trade-off surface**, not a free lunch:

- spread and quality are both controlled by the amount of movement (drift);
- at matched drift the **temperature** chooses where you sit: soft buys −67 % spread for −0.012 quality, sharp buys
  +0.040 quality for +12 % spread;
- the annealing schedule — the method this repository was named after — is **dominated by a constant soft
  temperature** and should not be used;
- every previous "free stability" number was a drift artefact.

Next: map the frontier continuously over T (probe G), pick the recipe, ship it as runnable code (A46), replicate
on a second corpus, then the multi-corpus test.
