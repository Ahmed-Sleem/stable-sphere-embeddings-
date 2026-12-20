# GPU probes — what the real encoder actually does

`A`, `B`, `C`, `D`, `E`, `F`, `G`, `H`, `I`, `J` … appended as they run.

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

## 6. What the write-up can still be (unchanged in kind, changed in content)

1. **The measurement, done properly**: the source decomposition, the drift confound we found ourselves, and the
   drift-matched evaluation protocol. That protocol is the methodological contribution — it is what stops anyone
   (including us) from reporting "60 % more stable" when they only trained less.
2. **The trade-off law**: below drift 0.09 quality is flat and PIP rises with drift; above it quality collapses.
   Two regimes, one boundary, measured.
3. **One honest method claim**: Polyak averaging reduces spread at matched drift without costing quality; sharp
   temperature buys quality. Both are standard components; the contribution is knowing where the cliff is.

## 7. What must be measured next (queued)

- **Drift-matched sweep** — *implemented as probe E* in `probes/spex_probe.py`. Four levers (base, ordering,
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
`spex_probe/state/`. Probe code: `probes/spex_probe.py` (probes A–D, `PROBE` at the top).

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

What the write-up is now: PIP is not a stability metric, it is a drift proxy with a lever-dependent slope; the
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

the write-up is now about a **measured trade-off surface**, not a free lunch:

- spread and quality are both controlled by the amount of movement (drift);
- at matched drift the **temperature** chooses where you sit: soft buys −67 % spread for −0.012 quality, sharp buys
  +0.040 quality for +12 % spread;
- the annealing schedule — the method this repository was named after — is **dominated by a constant soft
  temperature** and should not be used;
- every previous "free stability" number was a drift artefact.

Next: map the frontier continuously over T (probe G), pick the recipe, ship it as runnable code (A46), replicate
on a second corpus, then the multi-corpus test.

---

## 12. Probe G — the temperature frontier (18 arms, 630 s)

Six fixed temperatures × three learning rates, grids chosen so all six reach drift 0.02–0.15 together.

| T | best arm (lr → drift) | class-NN | nDCG | r@100 | PIP | rank |
|---|---|---|---|---|---|---|
| **0.005** | 3.5e-5 → 0.064 | **0.741** | **0.790** | **0.397** | 0.443 | 139 |
| 0.010 | 4e-5 → 0.071 | 0.740 | 0.786 | 0.393 | 0.447 | 139 |
| 0.020 | 3.5e-5 → 0.049 | 0.738 | 0.781 | 0.395 | 0.502 | 133 |
| 0.050 | 3e-5 → 0.032 | 0.713 | 0.761 | 0.362 | 0.276 | 159 |
| **0.100** | 1.5e-5 → 0.076 | **0.618** | 0.678 | 0.283 | 0.100 | 179 |
| **0.300** | 8e-6 → 0.070 | 0.714 | 0.756 | 0.353 | **0.080** | 149 |

### 12.1 The matched pair — the cleanest statement in the whole campaign

Two single arms, drift matched to within 9 %, no interpolation:

| arm | drift | PIP | class-NN | nDCG | r@100 |
|---|---|---|---|---|---|
| T = 0.005, lr 3.5e-5 | 0.0636 | **0.443** | **0.741** | **0.790** | **0.397** |
| T = 0.300, lr 8e-6 | 0.0696 | **0.080** | 0.714 | 0.756 | 0.353 |

**Same amount of movement. 5.6× less seed disagreement (PIP −82 %) for −0.027 class-NN, −0.033 nDCG, −0.045
r@100.** That is the trade-off, and it needs no modelling to read: two runs, one comparison.

### 12.2 Both ends dominate the default temperature

Against the base recipe (T = 0.05, lr 3e-5: class-NN .713 / nDCG .761 / r@100 .362, PIP .276, drift .032):

| choice | class-NN | nDCG | r@100 | PIP |
|---|---|---|---|---|
| T = 0.005 (quality) | **+0.028** | **+0.028** | **+0.036** | +0.167 |
| T = 0.300 (stability) | +0.001 | −0.005 | −0.009 | **−0.196 (−71 %)** |

T = 0.05 — the value this project started from — is **dominated at both ends**: it is neither the most accurate
nor the most reproducible.

### 12.3 Quality saturates for T ≤ 0.02

0.741 / 0.740 / 0.738 across T = 0.005/0.010/0.020, with class-NN *flat to slightly rising* in drift
(+0.0004, +0.0004, +0.0007 per 0.01). Sharpening has no further headroom below 0.02; 0.005 is not special, it is
the left edge of a plateau. Effective rank keeps falling (146 → 130) without quality following.

### 12.4 T = 0.10 is a hole, and we do not know why

class-NN 0.618 / 0.600 / 0.582 at drift 0.076–0.118 — **worse than both neighbours** (T = 0.05 → 0.713,
T = 0.30 → 0.714), and with the *highest* effective rank of any arm (179–183, versus 149–159 everywhere else). So
it is not collapse: the embedding stays high-dimensional but stops separating classes. Every other temperature
shows a monotone quality trend; 0.10 alone inverts.

This is unexplained and it is a single probe, so it is recorded as an open anomaly (A50), not as a claim. It does
not affect the frontier — T = 0.10 is dominated by T = 0.30 at every matched drift — but a reviewer will notice,
so one confirmation run over T ∈ {0.06, 0.08, 0.10, 0.12, 0.15, 0.20} is queued.

### 12.5 The recipes

| goal | recipe | measured (agnews, 3 seeds) |
|---|---|---|
| **maximum quality** | T = 0.005, lr 3.5e-5, 150 steps, batch 32 | class-NN **0.741**, nDCG **0.790**, r@100 **0.397** |
| **maximum reproducibility at matched drift** | T = 0.30, lr 8e-6 | class-NN 0.714, nDCG 0.756, **PIP 0.080** |
| *rejected* | annealing 0.30 → 0.01 | dominated by the constant soft temperature (§11) |
| *rejected* | T = 0.05 | dominated at both ends (§12.2) |
| *unexplained* | T = 0.10 | anomaly, do not use (§12.4) |

### 12.6 What is left

The knobs are settled; the remaining work is not exploration:

1. **Multi-corpus replication** (probe H): the same four objectives on agnews, emotion and 20ng. If the reordering
   holds on all three, it is the write-up's result; if it holds on one, it is a corpus artefact and we say so.
2. **The method package** (A46): the two recipes above, plus the PIP/drift/matched-drift metrics, as importable
   code in this repository.
3. **No genetic search.** Quality saturates for T ≤ 0.02 and the spread axis is monotone in T; a search would
   rediscover the two endpoints at GPU cost. The earlier plan for one is dropped for cause, not skipped.

---

## 13. Auto-temperature — what is possible, and the version that is not broken

The question: instead of trying temperatures by hand, can the method *pick* its own temperature, or adapt it
during training so it is always right? Two designs were considered. One is structurally broken; the other is
probe I.

### 13.1 The obvious design is blind where it matters

The natural "adaptive" idea is to fix the **effective number of negatives** in the softmax — `exp(H)` of the
similarity distribution — and let T follow, since that is what T actually controls. The harness already did
this: `_solve` binary-searches T so that `log(neff)` is hit, and `neff_target` anneals it from 0.8·batch to
0.06·batch. That is exactly what probe A ran as `A_adapt` — and it behaved like the anneal family and lost
quality (0.638).

The reason is not the schedule, it is the parameterisation. Measured on a MiniLM-like 32×32 similarity matrix:

| T | 0.005 | 0.02 | 0.05 | 0.10 | 0.30 |
|---|---|---|---|---|---|
| effective negatives `exp(H)` | **1.0000** | **1.0000** | 1.0119 | 2.04 | 25.9 |

**Everything below T ≈ 0.05 collapses to neff = 1.0000.** The entire quality corner — T = 0.005 to 0.02, where
probe G's best arms live — is a single point on the neff axis. A knob measured in neff cannot tell the best
temperature from the middle of the range; it only resolves the soft half. This was caught by pre-registering the
grid on synthetic matrices *before* spending GPU time, and it is why the neff design was dropped.

### 13.2 The design that works: measure T in units of the data's own scale

The temperature only matters relative to the spread of similarities, so the scale-free quantity is

> **α = T / median|sim|**, measured on one batch of the frozen encoder.

On agnews the frozen encoder's `median|sim|` is ≈ 0.40, so:

| α | T | which is |
|---|---|---|
| 0.0125 | 0.005 | probe G's **quality** optimum |
| 0.05 | 0.020 | also on the quality plateau |
| 0.25 | 0.100 | the soft middle (and the T = 0.10 anomaly region) |

α has uniform resolution across the whole range, which is the property neff lacks. And it is *portable by
construction*: a corpus with `median|sim|` = 0.2 gets T = 0.0025 from the same α = 0.0125, with no tuning. That
is the "no trial and error" claim, and it is falsifiable — it requires the frontier to sit at the same α on more
than one corpus. Probe I measures the mechanism; probe J will test portability across the three corpora.

### 13.3 The adaptive version, done right

Two variants, both in the run:

- `_off` — T = α · s₀ fixed at initialisation from the frozen encoder. This is just a constant temperature with a
  better-chosen value, and it is the **control**.
- `_on` — T is recomputed **every step** as α · median|sim_t|, so as training grows the logits the temperature
  follows them instead of the objective quietly getting sharper. Verified numerically: when the similarity scale
  grows 3×, `_on` moves T from 0.005 to 0.0155 while a fixed T stays at 0.005.

So `_on` is the "keep it always right" version: one portable number (α), no schedule, and the objective's
sharpness is held constant through training rather than drifting because T was written down once.

### 13.4 What this cannot do — and must not claim

A controller cannot give the best accuracy *and* the best spread. Probe G measured that frontier: at matched
drift the two ends are class-NN .741 / PIP .443 and .714 / PIP .080. Any method claiming both would contradict
our own measurement. What an auto-temperature method can honestly deliver is:

1. **one portable knob** (α) that means the same thing on any corpus or encoder, instead of a temperature grid;
2. **a frontier you can move along predictably** rather than search blindly;
3. **no schedule** — every schedule we tested (annealing, late anneal, adaptive-annealing) is dominated.

### 13.5 Probe I — the run

12 arms on agnews: α ∈ {0.0125, 0.05, 0.25} × {`_off`, `_on`} × 2 learning rates, ~6 min.

Reads: at matched drift, does each `_on` arm beat its own `_off` twin? If yes, holding the sharpness constant
through training is a real improvement over a hand-picked temperature. If the twins coincide, the controller adds
nothing and we report that — a null result here is still a usable answer ("just set T = α·s₀ and stop thinking
about it").

---

## 14. Probe H — the big test: three corpora, and the claim replicates

36 arms, 1265 s, 3 seeds each, 150 steps, `all-MiniLM-L6-v2`. Four objectives at three learning rates on agnews
(4 classes), emotion (6 classes, short texts) and 20ng (6 categories, truncated to 64 tokens).

### 14.1 The replication table

Matched-drift medians against T = 0.05, the project's original default. Each corpus is compared only with itself,
at three drift values inside its own common range.

| corpus | median drift | t005 (sharp) dPIP / Δq | **t300 (soft) dPIP / Δq** | anneal dPIP / Δq |
|---|---|---|---|---|
| agnews | 0.0752 | +13.9 % / +0.034 | **−76.1 % / +0.005** | −71.9 % / −0.034 |
| emotion | 0.1668 | −10.2 % / −0.006 | **−84.4 % / +0.006** | −82.6 % / +0.010 |
| 20ng | 0.0787 | +23.5 % / +0.043 | **−83.9 % / +0.029** | −81.1 % / −0.001 |

**The stabiliser claim holds on all three corpora: a soft fixed temperature cuts seed-to-seed disagreement by
76 %, 84 % and 84 % at matched drift, and quality does not fall — it rises slightly on 20ng.** Absolute spread
ratios at the centre of each window: **4.8× (agnews), 5.7× (emotion), 7.7× (20ng)**.

### 14.2 What replicated, what did not

| claim | status after probe H |
|---|---|
| soft temperature is a genuine stabiliser at matched drift | **replicated 3/3** (−76 %, −84 %, −84 %, Δq ≥ 0 everywhere) |
| sharp temperature is the quality lever | **replicated 2/3** (+0.034 agnews, +0.043 20ng; emotion has no headroom — see 14.3) |
| annealing is dominated by a constant soft temperature | **replicated 2/3**: worse on agnews (−0.034 vs +0.005) and 20ng (−0.001 vs +0.029); ties on emotion (−0.004) |
| T = 0.05 is dominated at both ends | **replicated 3/3** (t300 ≥ t050 on quality at every matched drift; t005 > t050 on 2 corpora) |

### 14.3 emotion is a corpus with no quality headroom

Every arm on emotion lands between class-NN **0.383 and 0.414** regardless of temperature or drift — a spread of
0.03 across all twelve arms, against 0.11 on agnews and 0.15 on 20ng. Fine-tuning at these settings does not
improve class separation on emotion at all; if anything it moves slightly away from it. So emotion is a clean
test of the **spread** axis and says nothing about the quality axis, which is why the sharp-temperature and
anneal claims cannot be confirmed or refuted there. Recorded as corpus-dependent headroom, not as a failure.

### 14.4 The weak cell, stated plainly

Emotion's matched-drift window is **[0.1603, 0.1732]** — 0.013 wide, containing two arms — because its drift per
learning rate is 2–3× agnews's. Both families are compared at the extreme top of their own ranges there. This is
the most fragile comparison in the study and it must be described that way in the write-up, not presented as equal
in strength to agnews and 20ng (windows 0.027 and 0.035 wide).

### 14.5 The one number for the abstract

At matched drift, on three corpora, the same story: **a soft temperature moves the encoder just as far, lands in
a much more similar place across seeds (5–8× less disagreement), and costs nothing measurable in quality.** The
sharp temperature buys accuracy where accuracy is available and pays for it in spread. Neither is a free lunch —
but which one you want is now a single, measured choice, and the annealing schedule that this repository was
built around is worse than simply choosing soft.

### 14.6 Final recipes after the big test

| goal | recipe | evidence |
|---|---|---|
| **reproducibility** | T = 0.30, lr tuned to drift 0.05–0.10 (agnews 8e-6, emotion 4e-6, 20ng 4e-6) | −76…−84 % PIP at matched drift, 3/3 corpora, no quality cost |
| **accuracy** | T = 0.005, lr 3e-5–4e-5 | +0.034 / +0.043 class-NN on the two corpora with headroom |
| *rejected* | anneal 0.30 → 0.01 | dominated by T = 0.30 on both corpora with headroom |
| *rejected* | T = 0.05 | dominated at both ends, 3/3 |
| *open* | T = 0.10 | anomaly, A50 |

---

## 15. Probe J — the same two questions on a corpus that CAN show a quality difference (pre-registered)

### 15.1 Why emotion is being replaced, precisely

Probe H's emotion result is not wrong, it is **uninformative on one of its two axes**, and the reason was measured
(§14.3): every one of its twelve arms landed in class-NN **0.383–0.414** whatever the temperature or the drift. Its
PIP result (−84 % for the soft temperature at matched drift) stands. What emotion cannot do is adjudicate a
*quality* claim — the sharp-temperature gain and the anneal penalty were both untestable there, which is why §14.2
reads "2/3" for those two rows.

The mistake was in the design, not in the corpus: probe H never measured the untrained encoder, so the headroom of
each corpus was assumed rather than checked. **Probe J checks it first and prints it before any verdict**, and it
refuses to read a quality claim off a flat corpus.

### 15.2 The corpus, and why this one

`fancyzhx/yelp_review_full` (fallback `Yelp/yelp_review_full`, then `SetFit/sst5`): 5-way star rating, reviews
truncated to 64 tokens, 3000 train / 600 anchor / 150 query, same as every other corpus. Chosen because it is the
opposite regime to emotion — 5 fuzzy ordinal classes, long noisy text, a frozen sentence encoder is genuinely bad
at it — so class-NN sits in the middle and the training has room to move it. It also adds a domain (reviews) and a
label type (ordinal) that no other corpus in this study has, which is a stronger generality test than a fourth
news corpus.

### 15.3 What it runs (21 arms, ~13 min) — AMENDED after probe I (§16.5)

| part | arms | question |
|---|---|---|
| 1 | probe H's twelve: t005 / t050 / t300 / anneal × 3 lrs | does H's pattern reproduce where quality actually moves? |
| 2 | **exact adaptive twins of the three constant temperatures**, 9 arms: alpha = T_init / this corpus's measured scale, same lrs, same data | does re-reading the similarity scale every step beat freezing it at init? |
| — | frozen baseline, zero steps | the headroom reference: printed *before* any verdict |

The twins are exact by construction, so an `_on` arm differs from its `_off` control only in the controller. The
original design (probe I's α grid, transported to this corpus) was withdrawn because probe I showed the grid was
calibrated against a scale 6× too large and half its adaptive arms sat on the TBAND floor (§16).

### 15.4 Pre-registered pass / fail

Declared before the run, so it cannot be read backwards afterwards.

| gate | criterion | consequence if it fails |
|---|---|---|
| **headroom** | trained-arm class-NN spread ≥ 0.02 **and** best arm ≥ frozen + 0.01 | the corpus is flat like emotion: report it as a spread-only probe and **stop**, do not substitute a narrative |
| **Q1 replication** | t300 dPIP ≤ −10 % with Δq ≥ −0.005 at matched drift vs t050 | H's stabiliser claim is corpus-particular, and §14.2 must be softened to 2/3 → 1/3 |
| **Q2 adaptive** | the `_on` twin has dPIP ≤ −10 % with Δq ≥ −0.005 vs its own `_off` twin at matched drift, on **≥ 2 of 3** temperatures, **and** `clip_frac` < 25 % **and** its own temperature drifts < 50 % | the controller adds nothing; it is dropped and the repo ships a constant temperature |
| ~~Q3 units~~ | *withdrawn after probe I*: the α grid was calibrated on an assumed scale that was 6× wrong, and with exact twins the α/T question is arithmetic, not empirical | — |

### 15.5 The limit that is already known, and will be printed by the run itself

alpha and T differ only by the corpus's similarity scale. agnews's scale is 0.400 (probe I, §13.2). If yelp's scale
is close to that, **this run cannot separate the two parameterisations** — it can only fail to contradict them, and
THE RUN SAYS SO in part 3 rather than leaving the reader to notice. A real portability test needs a corpus whose
scale is far from 0.40; if yelp's scale turns out to be similar, that is itself the finding, and the portability
argument rests on the synthetic checks already recorded in §13.3 instead.

### 15.6 Search vs holdout

The t005/t050/t300/anneal recipes and the alpha grid are **already fixed** by probes G, H and I, so part 1 and the
alpha *values* of part 2 are holdout measurements on a new corpus. Anything that would change a recipe (for
example picking a different alpha as the default) is **search** on yelp, and must then be confirmed on agnews and
20ng before it is quoted. No arm from this probe may be quoted as a best-of-sweep recipe on its own corpus.

---

## 16. Probe I ran — and it is void, for two independent reasons

12 arms, 409 s, agnews, 3 seeds. Both problems are calibration errors in the design, both are visible in the log
the probe itself printed, and both change what probe J has to be.

### 16.1 Error 1: the scale was assumed, and the assumption was 6× off

The grid was built as α = T/scale with `scale ≈ 0.40` taken from §13.2. The probe measured it:

```
similarity scale of the frozen encoder (one batch of 32): median |sim| 0.0682  mean 0.086  p90 0.188
```

So α {0.0125, 0.05, 0.25} produced **T {0.00085, 0.0034, 0.0170}** — the whole sweep sits inside, and mostly
below, the quality optimum measured by probe G (T = 0.005), while the frontier's stability end (T = 0.30)
corresponds to α = 4.40 and was never reached. Three of the six levers were also given only **two learning
rates**, so `analyse_sweep` correctly refused per-lever fits and every matched-drift number here is a straight
line between two points.

### 16.2 Error 2: the TBAND floor silently converted half the "adaptive" arms into constants

`temp_mode="scaled"` clips T into `TBAND = (0.005, 2.0)`. With the α grid below 0.005, two of the three `_on`
arms were pinned at the floor for the entire run — their reported temperatures are literally the constant:

| lever | T at init | T̄ reported | interpretation |
|---|---|---|---|
| `a0.0125_off` | 0.00085 | 0.00085 | truly that sharp |
| `a0.0125_on` | 0.00085 | **0.005** | pinned at the floor: it ran as a constant 0.005 |
| `a0.05_off` | 0.0034 | 0.0034 | truly that sharp |
| `a0.05_on` | 0.0034 | **0.005** (end 0.00514) | pinned at the floor all run |
| `a0.25_off` | 0.0170 | 0.0170 | free |
| `a0.25_on` | 0.0170 | 0.019 → 0.031 | free: the only genuine adaptive arm |

### 16.3 What the probe printed, and why the criterion it passed is void

The pre-registered Q2 criterion (from §15.4) was "the `_on` twin has dPIP ≤ −10 % with Δq ≥ −0.005 vs its own
`_off` twin, on ≥ 2 of 3 α". Taken literally, **it passed**: −13.9 %, −15.4 %, −12.0 %, Δq −0.002 / −0.002 /
−0.004. That pass is void:

- for α = 0.0125 and 0.05 the `_on` arm was a **constant T = 0.005** for 100 % of its steps, and probe G already
  measured that T = 0.005 beats anything sharper. The "adaptive win" is the *quality optimum* beating an arm that
  was set 6× too sharp — a fact about temperature, not about adaptivity;
- the only free arm (α = 0.25) does show −12.0 % PIP at Δq −0.004, but its own temperature drifted from 0.0170 to
  0.0310 over the run, so its gain is confounded with being, on average, a **softer temperature**. One number,
  two causes.

### 16.4 What does survive from probe I: the left edge of the plateau

Probe G tested T ≥ 0.005 and could not see below it. Probe I did, and the frontier does not extend there. At
matched drift 0.0341, the sharpest arm (T = 0.00085) has PIP **0.360** against **0.303** on the probe-H agnews
t005 line (`PIP = 0.236 + 1.98·drift`) — **+19 % spread for +0.001 class-NN**. Its `_on` twin lands at 0.306, i.e.
exactly on the t005 line, for the reason given in 16.2. So:

> **T ≈ 0.005 is the left edge of the quality plateau, not a point on a slope.** Going sharper buys nothing and
> costs spread monotonically. F22. The frontier is bounded on *both* ends, and the T = 0.10 hole sits inside it.

Pooled over the twelve arms, drift → PIP r = **+0.982** (ρ +1.000): the "is it just how far you moved" answer is
unchanged and this sweep is the cleanest demonstration of it yet.

### 16.5 What it changes

Probe J is rewritten before it runs (§15 amended below): its α arms are now **exact twins** of its fixed arms
(α = T_init / this corpus's measured scale, same lrs, same data), so an `_on` arm can only differ from its `_off`
control by the controller. `Run` now counts the steps where an adaptive temperature was clipped to a bound
(`clip_frac`), that column is printed in every sweep table, and `print_j` refuses to call a twin an adaptive win
when more than a quarter of its steps were pinned, or when its own temperature drifted more than 50 %.

---

## 17. Probe J ran — on the pre-fix design, and it broke one of our own claims

860 s, 24 arms, `yelp_review_full` (5-way stars, reviews truncated to 64 tokens, 15854 usable rows).
The run predates the exact-twin rewrite (§15.3): it used the old α grid, so PART 2 is the withdrawn design.
PART 1 is valid and it is the part that matters.

### 17.1 The headroom gate fired, correctly

```
frozen encoder, no training at all: class-NN 0.261 · nDCG@10 0.277 · r@100 0.203 · effective rank 128
quality headroom: trained arms span 0.256-0.273 (spread 0.017); best arm +0.012 vs the untrained encoder
  !! FLAT CORPUS
```

The gate was written into the probe *because* emotion fooled us (§15.1) and it did its job on the first corpus
afterwards. Class-NN 0.261 against chance 0.20 for five classes: a frozen MiniLM barely separates star ratings at
this truncation, and 150 gentle steps do not change that. **Second corpus pick for the quality axis, second
failure — and this one I chose on purpose for having headroom.** The lesson is that headroom cannot be predicted
from a task description; it has to be measured, which is now what the harnesses do first.

Headroom, all four corpora, as the trained-arm class-NN spread that is actually measured everywhere:

| corpus | labels | trained class-NN | spread | verdict |
|---|---|---|---|---|
| 20ng | 6 categories | 0.625–0.773 | **0.148** | headroom |
| agnews | 4 topics | 0.701–0.740 | **0.039** | headroom |
| emotion | 6 affect classes | 0.383–0.414 | 0.031 | flat |
| yelp | 5 stars | 0.256–0.273 | 0.017 | flat |

Both flat corpora have **fine-grained labels the encoder cannot resolve** (affect, stars); both corpora with
headroom have **topic labels it partly resolves**. Quality axis: 2 of 4.

### 17.2 The spread result replicated a fourth time, and harder than anywhere else

The four-way matched-drift comparison returned "no common range", because on this corpus drift per learning rate
is ~4× agnews's at the same temperature: the t300 arms start at drift 0.183 while the t005 arms stop at 0.186, and
the anneal arms start at 0.204. That is a grid failure, not a null result — so the comparison was run **pairwise**,
each pair inside its own shared window:

| pair | window | dPIP | dclass-NN |
|---|---|---|---|
| t300 vs **t050** | 0.183–0.226 | **−85.9 %** | +0.001 |
| anneal vs t050 | 0.204–0.258 | −84.1 % | +0.003 |
| t005 vs t050 | 0.051–0.186 | **+48.5 %** | −0.008 |

And the cleanest pair in the whole study — both arms measured, no interpolation at all:

> drift **0.1855** → t005 PIP **0.3545**, class-NN 0.258
> drift **0.1829** → t300 PIP **0.0257**, class-NN **0.266**
> **−93 % spread, +0.008 quality, at the same movement.**

So the stabiliser claim now stands on **four corpora, two domains and two label types**, with effects of
−76 %, −84 %, −84 % and **−86 %** versus the default, and no quality cost anywhere.

### 17.3 The claim this run broke

Every earlier sweep reported drift → PIP correlations of +0.45 to +0.98 and the repository's headline said the
controlling variable is *how far the run moved*. On yelp, pooled across temperatures, that correlation is
**−0.202**:

| lever | mean drift | mean PIP |
|---|---|---|
| t005 | 0.085 | 0.221 |
| t050 | 0.127 | 0.180 |
| t300 | **0.218** | **0.038** |

The soft arms move **2.6× further** and disagree **5.8× less**. Within a family the old law holds exactly
(R² 0.96–0.99 in all four families), with slopes that the temperature scales 4× — t005 1.38, t050 0.90,
t300 0.34, anneal 0.40 per unit drift:

```
t005   PIP = 0.104 + 1.38·drift        t300   PIP = -0.035 + 0.34·drift
```

At drift 0.20 those two lines predict **0.379** and **0.033**. So the corrected statement is narrower and more
useful:

> **Drift is a within-temperature law, not a universal one. Temperature sets the price of movement; drift sets how
> much movement you got. Matching on drift is therefore necessary to compare two levers — and still not
> sufficient to make them interchangeable: after matching, temperature separates spread by 76–93 %.**

### 17.4 The pre-fix run, for the record (PART 2 of it is withdrawn)

Two things, both informative and neither a win for adaptivity:

- when the controller actually held T (α = 0.05: off 0.0136, on 0.0133→0.0152), **dPIP +0.4 %** — the twins
  coincide;
- when it drifted (α = 0.25: the model's own scale *shrank*, so T fell from 0.0679 to a mean 0.0334), spread rose
  **+157 %**. That is the monotone law of §17.3 firing in the direction the temperature moved, which is the same
  conclusion probe I reached from the other side.
- α = 0.0125 sat on the 0.005 floor again (off T = 0.0034, on T = 0.005) → −2.1 %, meaningless.

Three sweeps, one conclusion: **the controller's only measurable effect runs through the temperature it picks.**
Nothing here shows adaptivity beating a constant, and the repository does not claim it does.

### 17.5 The pre-registered exact twins, finally run — and they settle the α question

Second run, 21 arms, **328 s** (corpus cached), on the post-fix commit. Headroom gate fired again (trained span
0.256–0.272, spread 0.016, best arm +0.011) and PART 1 reproduced arm for arm. PART 2 is the design that was
pre-registered in §15.3 and never executed until now: `alpha = T_init / median|sim|` **at init**, so each twin
starts at exactly its control's temperature, with the same lr, same data, same seeds — only the controller differs.

| twin | T_init | off T̄ | on T̄ → end | floored | dPIP | Δclass-NN | verdict |
|---|---|---|---|---|---|---|---|
| t005 | 0.0050 | 0.0050 | 0.0058 → 0.0075 | 20 % | **−1.4 %** | +0.000 | adds nothing |
| t050 | 0.0500 | 0.0500 | 0.0337 → 0.0345 | 0 % | **+23.7 %** | −0.004 | confound |
| t300 | 0.3000 | 0.3000 | 0.0782 → 0.0671 | 0 % | **+133.9 %** | +0.001 | confound |

Every twin was scored against the three conditions written down before the run: win at matched drift, spend little
of the run pinned at a bound, **and not drift far from its starting temperature**. No twin passes:

- **t005 is the only honest test of adaptivity and it returns −1.4 %.** The controller holds its temperature
  (0.0050 → 0.0058) and the twin lands where its control lands. One row, and it is a null result. Its 20 %
  floored fraction is the α sitting on the temperature floor again (A55), which is why it can barely move.
- **t050 and t300 fail the third condition, and they fail it in the same direction.** T fell from 0.050 to 0.034
  and from 0.300 to 0.078 — a 33 % and a 74 % drop — then sat there. Since a sharper temperature spreads more at
  matched drift (§17.3 ladder, and probe H on all three responsive corpora), +23.7 % and +133.9 % are what the
  *temperature they moved to* predicts, not what "adaptivity" predicts. The harness prints the confound itself.

**Why the temperature collapses, which is the mechanism nobody had written down.** `T = alpha · median|sim|` is
re-read every step, so the run's temperature is the corpus's own similarity scale times a constant. On yelp that
scale *shrank* during training — by a factor of ~4 at T = 0.3 — so an "automatic" temperature walked itself down
to a quarter of where it started, and the run ended up behaving like a sharp run. Under a soft temperature the
fine-tune pulls typical similarity *down*; the controller reads that as "cool off" and does exactly the thing the
ladder says increases spread.

So the α question closes with the pre-registered design, on the fourth corpus, with three seeds, at equal budget:

> **The controller is a temperature selector, not a stabiliser. When it holds, it changes nothing (−1.4 %). When it
> moves, it moves where the similarity scale moves — and on this corpus that direction costs spread (+24 %, +134 %).
> Nothing in four sweeps shows it beating a constant, and the repository does not claim it does.**

Also fixed: `analyse_sweep` printed a pairwise table and then, four lines later, "no matched-drift claim here",
because `_matched_stats` still returned `None` on an empty joint window. Both code paths now carry the same
pairwise fallback as `spex.metrics.matched`, and the harness says "PAIRWISE" instead of contradicting itself.

---

## 18. Probe L ran on a new corpus — the rule lands on the spread floor and cannot see past it

561 s, 23 measured arms, `SetFit/bbc-news` (5 news categories). The corpus has only 1225 rows, so the split was
scaled to **980 train / 196 anchor / 49 query** — and that scaling is the whole story. Chance 0.200, frozen
class-NN **0.758**, trained span 0.048, best arm **+0.021** over frozen: marginal headroom, and a 49-row query set,
so a 0.04 class-NN difference sits at the noise edge. Say it once and mean it: **this is the weakest corpus in the
study and it is reported as such.**

The rule ran first, from the frozen encoder, before anything was trained:

```
T_unif 0.640  ->  T* = rho*T_unif = 0.45 * 0.640 = 0.288   (neff there 29.4)
median |off-diagonal sim| 0.0676   (agnews 0.068, yelp 0.272, emotion 0.166)
```

### 18.1 The ladder — and the drift matching that did not fully happen

| T | lr | drift | PIP | class-NN | neff |
|---|---|---|---|---|---|
| 0.005 | 1.71e-05 | 0.0409 | 0.2751 | 0.7845 | 1.2 |
| 0.050 | 2.84e-05 | 0.0638 | 0.3818 | 0.7202 | 6.6 |
| 0.200 | 1.14e-05 | **0.0770** | 0.0729 | 0.6694 | 27.6 |
| 0.288 | 1.23e-05 | **0.0770** | 0.0778 | 0.7136 | 29.4 |
| 0.800 | 8.72e-06 | **0.0804** | 0.0753 | **0.8104** | 30.8 |

The two-pilot lr solve hit the 0.08 budget for three temperatures and undershot for two (0.041, 0.064). No
cross-temperature claim is made from those two rows; every conclusion below uses the **matched triple at
0.077–0.080**, which is the drift range the comparison needs.

### 18.2 What the matched triple says, and it is not what the last four corpora said

At drift ≈ 0.077–0.080, with the temperature rising: class-NN goes **0.669 → 0.714 → 0.810** while PIP stays flat
(0.073 → 0.078 → 0.075).

**On this corpus, softer is better on BOTH axes.** Quality rises with temperature here, where on agnews it falls
and on 20ng it falls. The most plausible mechanism is the training set: 980 rows is small enough that a sharp
temperature fits the batch rather than the task, so annealing the objective is not needed — the *objective itself*
does the regularising. That is a hypothesis this probe cannot separate from the corpus being a different domain;
it can only report the reversal.

### 18.3 The three verdicts

**Law — fails.** `PIP·sqrt(neff)` across the ladder: mean 0.501, CV **49 %**. The law was a hope, not a
measurement; it is now a measurement and it says no.

**Transfer — misses, with a precise reason.** Harmony argmax is **T = 0.800** at every λ from 0.2 to 2.0; the rule
said **0.288**, a ratio of 2.78×. But look at what the rule got right: its T* sits at PIP **0.0778** against the
ladder minimum **0.0729** — a difference of 6 %, inside the seed noise. **The rule found the spread floor.** It
missed the harmony optimum because that optimum was set by the *quality* axis, which the rule does not model and
which on this corpus points the same way as stability. A spread-only rule cannot choose correctly on a corpus
where quality also rewards softness.

**Controller — moves in the right direction and still loses.** `neff`-held started at T = 0.05 and walked **up** to
a mean 0.677 (end 0.693) — the exact opposite of the `alpha` controller, which on yelp collapsed downward and paid
+134 % spread. The direction problem is solved. The *target* was not: it held `k = 29.4`, the rule's neff, and got
PIP 0.0921 at drift 0.0888 against T = 0.8 fixed at 0.0753/0.0804 — **+22 % spread and −0.011 quality**. A better
target (k = 30.8, the ladder's own optimum) would have won. So the mechanism works and the calibration does not,
which is a more useful statement than either alone.

The `alpha` control ran at drift 0.0173 (it never moved), so it contributes nothing here beyond confirming that a
scale-following controller stalls on a corpus whose scale is stable.

### 18.4 What this costs the method

Three claims were pre-registered with their death conditions (METHOD_V2_DESIGN §"Three claims"). All three died.

That is not a wasted run, and it is not a null result either. What survives is narrow and worth having:

1. **Temperature's effect on quality has no universal sign.** Five corpora, four of them larger, and this one
   reverses it. Any recipe that assumes "soft costs a little quality" is wrong on small training sets.
2. **A frozen-encoder rule can find the stability floor in milliseconds.** 0.0778 vs 0.0729 is a real hit, and it
   was computed before a single training step.
3. **A neff-targeted controller is mechanically correct** — it moves T the right way — so the remaining problem in
   adaptive temperature is calibration, not mechanism. Three controller designs have now been measured; two failed
   in mechanism, this one failed only in target.

And the repository now says what it should have said from the start: the deliverable is the **measured table plus the
matched-drift protocol**, not a formula.

### 19. Probe G2 — the reference ladder's missing soft levers (2026-12-19)

Probe N's live answer landed off probe G's grid twice, and the second time it was not an instrument error: the corpus's
best measured quality sits at **T = 0.5** (0.729) while the ladder stops at **0.3** (0.692). A reference that stops
where the answer starts cannot adjudicate, so the grid gets closed before probe N is run a third time.

- **What it measures:** T = 0.5 / 0.8 / 1.0, agnews, drift target **0.1007** (probe G's own drift), **3 seeds** per
  arm, same 150 steps and batch 32.
- **Cost:** 3 learning-rate solves (2 one-seed pilots each) + 9 seed-runs = **15 runs**, a few minutes on one T4.
- **Output:** the widened ladder table, its harmony argmax at λ = 0.2/0.5/1.0/2.0, and one paste block:
  `G_LADDER_EXT = [...]`. Paste it verbatim into `probes/spex_probe.py`; probe N then scores against it with no other
  change, and prints how many arms the reference has.
- **Cell:** `os.environ["PROBE"] = "G2"`, fresh clone, `%run .../probes/spex_probe.py` (README has it verbatim).
- **What it decides:** whether probe N's answer is *inside* the widened reference (then the pre-registered verdict
  applies and A64 closes on a pass or a fail) or still off-grid (then the honest answer is that this corpus has no
  interior test to give, and the claim stays unexercised).

### 20. Probe G2 result — and what it does to the interior test (2026-12-19)

| T | drift | PIP | class-NN |
|---|---|---|---|
| 0.5 | 0.1018 | 0.1404 | 0.7286 |
| 0.8 | 0.1027 | 0.1319 | 0.7501 |
| 1.0 | 0.1025 | 0.1309 | 0.7558 |

Frozen encoder 0.718. On the widened nine-row ladder the harmony argmax is **T = 1.0, the soft edge, at λ = 0.2, 0.5,
1.0 and 2.0**, so agnews has no interior optimum: quality rises through the T ≈ 0.1 dip and finishes 0.038 above the
frozen encoder. The previously reported "interior argmax at T = 0.300" was the last rung of a grid that stopped at 0.3 —
`ladder_harmony` normalises inside whatever grid it is handed, so a truncation always reports itself as an optimum.
`PROBE="N"` is retired as an interior test (A64); it now says out loud when the reference's own argmax is an edge.

**Run protocol, learned the hard way.** A fresh clone reuses `/kaggle/working/spex_repo`, so a kernel that has already
imported `spex` keeps the old package in `sys.modules` while `%run` executes the new probe file. Probe N's third run did
this: it printed the pre-fix pick with new-looking instrumentation. The probe now purges `spex*` and prints a sha1 of
`spex/select.py`; quote that hash in every live report.
