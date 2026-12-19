# M5 cycle 2 — ten more generations, the geometric arithmetic, and the guardrail it hits

> **Status: cycle 2 complete (10 generations). 2026-12-19.** Branch `arena/a3c381cc`.
> **Scope: synthetic CPU proxy. No real encoder (A1). Not encoder evidence.**
> Files: `logs/m5_campaign2.log` · `logs/m5_ablation2.log` · `logs/m5_master_table.log`
> Data: `results/csv/{m5_generations,m5_final_holdout,m5_ablation2,m5_master_table}.csv` + JSONs.
> Deterministic: the campaign JSON is byte-identical across two runs (`3562a97c…`).

---

## 1. What was added this cycle

Cycle 1's population could only touch the *model*: init, EMA, dropout views, heads. Cycle 2 added
**arithmetic on the geometry itself** — operations applied to the Gram matrix after the runs exist, which
is where the invariant actually lives.

| atom | what it does | why it is the right kind of move |
|---|---|---|
| `head_agg` | mean · sign · procrustes · gram_mean · median · trimmed · agree | heads differ by a rotation; averaging coordinates without fixing the gauge is a *bug*, not an average |
| `gram_mean` | average the heads' Gram matrices, then re-embed by classical MDS | the Gram is the invariant, so average the invariant, not the coordinates |
| `gram_clip = r` | keep only the top-r eigen-components of the consensus Gram | drops the direction the seeds disagree about most |
| `gram_power = p` | sharpen the consensus Gram through its eigenvalues (G → Gᵖ) | contrast enhancement on the similarity kernel |
| `row_scale` | re-pin row magnitudes (unit / softmax) | a normalisation the sphere allows |
| bounded mutation | every knob is clamped to its valid range | cycle 1 wasted slots on `ema = 1.28`, which diverges |

Ten more generations ran with these in the bank, seeded with cycle 1's five finalists so nothing could be
lost. Bounded mutation fixed the worst cycle-1 defect: this cycle produced no degenerate offspring.

---

## 2. The master table — every row that matters, both seed sets

All rows cost **6 gradient passes**. Search = seeds 100–107 (selection), holdout = seeds 900–907
(opened at the end). Guardrails are checked family-by-family against that family's raw values.

### Holdout seeds (the ones that count)

| method | PIP ↓ | vs raw | vs prior-art combo | ρ ↑ | J@10 ↑ | class-NN ↑ | fidelity ↓ | eff. rank | rank min | guardrail |
|---|---|---|---|---|---|---|---|---|---|---|
| raw sphere | 0.2424 | — | −245 % | 0.9549 | 0.6986 | 0.9081 | 0.569 | 6.09 | 2.70 | ok |
| data-frame init | 0.1015 | −58.1 % | −44.6 % | 0.9913 | 0.8113 | 0.9485 | 0.287 | 6.71 | 2.61 | ok |
| **data-frame init + EMA** (the bar) | 0.0702 | −71.1 % | — | 0.9952 | 0.8300 | 0.9505 | 0.164 | 6.41 | 2.31 | ok |
| + two-view consistency | 0.0707 | −70.8 % | +0.8 % worse | 0.9952 | 0.8314 | 0.9508 | 0.141 | 6.33 | 2.20 | ok |
| 6 heads × 1 step (cycle-1 winner) | 0.0603 | −75.1 % | −14.1 % | 0.9962 | 0.8349 | 0.9508 | 0.078 | 6.13 | 2.01 | **FAIL: rank** |
| 6 heads + gram-mean aggregation | 0.0603 | −75.1 % | −14.1 % | 0.9962 | 0.8348 | 0.9508 | 0.078 | 6.13 | 2.01 | **FAIL: rank** |
| **6 heads + eigen-clip 11** (best PIP) | **0.0519** | **−78.6 %** | **−26.1 %** | 0.9973 | 0.8626 | 0.9515 | 0.090 | 5.76 | 2.00 | **FAIL: rank** |
| 6 heads + eigen-clip 10 | 0.0496 | −79.5 % | −29.3 % | 0.9976 | 0.8757 | 0.9527 | 0.110 | 5.39 | 1.99 | **FAIL: rank** |
| **1 head × 6 steps + eigen-clip 11** (safe) | **0.0625** | **−74.2 %** | **−10.9 %** | 0.9964 | 0.8594 | 0.9519 | 0.147 | 5.95 | 2.19 | **ok** |
| every seed source removed (reference) | 0.0657 | −72.9 % | −6.4 % | 0.9947 | 0.8317 | 0.9493 | 0.259 | 6.79 | 2.47 | ok |

### Search seeds (for the record — this is what the campaign optimised)

| method | PIP ↓ | vs raw | vs combo | rank min | guardrail |
|---|---|---|---|---|---|
| raw sphere | 0.2529 | — | — | 2.66 | ok |
| data-frame init + EMA | 0.0780 | −69.2 % | — | 2.30 | ok |
| 6 heads × 1 step | 0.0627 | −75.2 % | −19.7 % | 2.01 | ok (2.01 ≥ 1.995) |
| 6 heads + eigen-clip 11 | 0.0560 | −77.8 % | −28.2 % | 2.00 | ok (2.00 ≥ 1.995) |
| 6 heads + eigen-clip 10 | 0.0527 | −79.2 % | −32.5 % | 1.99 | **FAIL** |
| 1 head × 6 steps + clip 11 | 0.0698 | −72.4 % | −10.6 % | 2.19 | ok |

---

## 3. What is actually better, and by how much

**A. The unambiguous improvement — eigen-clip of the consensus Gram.**

On the holdout, with every guardrail passing: **0.0702 → 0.0625** (the bar → 1 head × 6 steps + clip 11),
i.e. **11 % lower cross-seed geometric spread than the strongest prior-art combination**, and 74 % below
the raw sphere. It also improves every quality axis: ρ 0.9952 → 0.9964, J@10 0.8300 → 0.8594, class-NN
0.9505 → 0.9519, fidelity 0.164 → 0.147, and it sits comfortably inside the rank guardrail (2.19 vs
2.31 for the bar).

**B. The bigger number that is not clean — 6-head ensembling plus clip.**

0.0519 holdout (−26 % vs the bar) but the low-rank world's effective rank drops to 2.00 against a
threshold of 2.03 (0.75 × raw's 2.70). That is a **1.2 % miss**. On the search seeds the same genome
passes at exactly 2.00 vs 1.995 — it is a coin-flip at the boundary, not a pass.

**C. What the arithmetic contributed, ablated.**

| change | search PIP | verdict |
|---|---|---|
| winner (6 heads, clip 11) | 0.0560 | — |
| − eigen-clip | 0.0627 | **carries the gain** (+0.0067) |
| − 6 heads (1 head, 6 steps) | 0.0698 | **carries the gain** (+0.0138) |
| − EMA | 0.0560 | inert at 1 step (a single iterate is its own average) |
| − two-view consistency | 0.0564 | inert (+0.0003) |
| − frame denoise | 0.0560 | inert |
| gram-mean vs plain mean aggregation | identical | inert — the heads are too similar for the gauge to matter |
| gram sharpening (p = 1.2–2.0) | 0.0546 at p = 1.2 | helps, but the clip dominates it |

So of the six new atoms, exactly one earns its place: **the eigen-clip**. The aggregation arithmetic,
sharpening, row scaling and frame denoise are all inert *in this world*, and saying so is part of the
result — the "obvious" arithmetic is not where the gain is.

**D. The clip sweep shows the mechanism's honest ceiling.**

| clip | holdout PIP | eff. rank | guardrail |
|---|---|---|---|
| 12 (= none) | 0.0603 | 6.13 | pass |
| 11 | 0.0519 | 5.76 | rank-marginal |
| 10 | 0.0496 | 5.39 | fail |
| 9 | 0.0498 | 4.99 | fail |
| 6 | 0.0496 | 3.80 | fail |

The mechanism keeps improving as more of the geometry is discarded, and the rank guardrail is what stops
it. Past clip 11 the "gain" is increasingly just a lower-rank space.

---

## 4. A correction to cycle 1's report

Cycle 1's final five were declared eligible using the **search** seeds only. Checking the same genomes on
the holdout: they also fail the low-rank-world rank guardrail (2.01 vs 2.03). So cycle 1's headline
"−75.1 % vs raw / −14.1 % vs the combination" holds as a *PIP* statement, but **not** as a
fully-guardrailed one. The clean cycle-1 result was the bar itself (0.0702); the clean cycle-2 result is
0.0625. Recorded here rather than quietly fixed.

---

## 5. Verdict

| question | answer |
|---|---|
| Is anything better than the baselines? | **Yes.** Eigen-clip of the consensus Gram: 0.0625 vs 0.0702 on holdout, all guardrails passing, quality improved on every axis. |
| How much better? | **−10.9 %** cross-seed PIP vs the strongest prior-art combination; **−74.2 %** vs the raw sphere. |
| Is the 6-head ensemble worth it? | Only if the rank allowance is relaxed to ~30 %. It gives −26 % but spends 25 % of the low-rank world's effective rank. |
| Did the fancy arithmetic help? | Only the clip. Gauge-aligned aggregation, Gram-mean, sharpening and row-scaling were inert here. |
| Is this encoder evidence? | No. Three synthetic worlds, one budget, one metric family. |

---

## 6. Reproduce

```bash
python3 code/m5_campaign2.py     # ~117 s  ten generations, cycle 2
python3 code/m5_ablation2.py     # ~37 s   leave-one-out + clip sweep
python3 code/m5_master_table.py  # ~23 s   the table above, both seed sets
```
