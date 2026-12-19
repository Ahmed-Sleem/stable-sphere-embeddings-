# CLAIMS AND EVIDENCE — every sentence the paper is allowed to say

**Purpose.** One row per claim, with the exact number, the artefact that produced it, and its status. If a
sentence is not in this file, it does not go in the paper. Numbers are from the CPU instrument
(`code/realtext_lab.py` features + `code/rt_engine.py` fine-tune: agnews/reuters/trec, TF-IDF→SVD(384),
200 steps × batch 32 = **6,400 sample-passes**, seeds 11–13 search / 15–16 holdout) unless the row says
otherwise. Status legend: **[M]** measured and ready · **[G]** needs the real encoder before submission ·
**[N]** negative result, report as such.

---

## A. The phenomenon (measurement strand)

| # | Claim | Number | Artefact | Status |
|---|---|---|---|---|
| A1 | Six seeds at an identical budget produce materially different similarity geometries on a frozen, real-text corpus | PIP 0.25–0.45 across corpora (GPU encoder: 0.38 / 0.45 / 0.25) | `docs/records/KAGGLE_ENCODER_RESULTS.md` §0; `results/json/rt_hunt_v1.json` | [M] |
| A2 | This is **not** numerical noise: replaying the same seed reproduces the geometry | replay floor **W ≈ 1.5 × 10⁻⁶**; PIP is 10⁵× larger | `docs/records/REPLAY_AUDIT.md`; §7 below | [M] |
| A3 | Seed disagreement is almost fully predicted by **two geometric coordinates** — distance moved from the pretrained map, and the contrast of the Gram matrix | **log₁₀PIP = 1.593 + 0.407·log₁₀ drift + 1.549·log₁₀ gram_std**, **R² = 0.955** over 13 no-anneal configurations | `results/json/rt_confound.json`; `RT_HUNT_RESULTS.md` §3 | [M] |
| A4 | A drift-only law (the earlier campaign's claim, slope +0.53) fits the **rising** branch only; the true relation is a **hump** — disagreement peaks mid-training and falls again | base PIP by budget: .195 (1.6k) → **.357 (3.2k)** → .276 → .181 → .104 → .077 → .057 (19.2k) | `results/csv/rt_isocompute.csv`; `RT_HUNT_RESULTS.md` §4.2 | [M] |
| A5 | **Batch ordering is the dominant randomness source**; dropout contributes essentially nothing | making the order seed-independent leaves **33.2 %** of the base disagreement (PIP .0600 vs .1809, class-NN .720 vs .714, rank unchanged); making dropout seed-independent leaves **102.4 %** (no effect); both → PIP **exactly 0** | `results/json/rt_sources.json`; `RT_SOURCES_RESULTS.md` §4 | [M] |
| A6 | Whitening "wins" on PIP by destroying the geometry — the collapse trap | PIP **0.0000** with class-NN .247 and effective rank 331 (base .714 / 139) | `results/csv/rt_leaderboard.csv`; `RT_HUNT_RESULTS.md` §8 | [M] |

## B. The baselines (what we must beat, measured, not cited)

| # | Claim | Number | Artefact | Status |
|---|---|---|---|---|
| B1 | At equal compute, **no catalogue baseline beats the plain fine-tune soundly** | best catalogue row = plain fine-tune, PIP 0.1809, class-NN .714, nDCG .732, rank 139 | `results/csv/rt_leaderboard.csv` (120 rows) | [M] |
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
| C1 | The two-component recipe reduces seed disagreement dramatically at equal budget, on held-out data | **search PIP 0.0198 (−89.1 %)**, class-NN .753 (base .714), nDCG .755, rank 125 (0.90×) · **holdout PIP 0.0156 (−87.8 %)**, class-NN .938 (base .921), nDCG .945, rank 84 (0.82×) | `RT_SOURCES_RESULTS.md` §5; `results/json/rt_sources.json` | [M] |
| C2 | The adaptive-temperature variant is within noise of the tuned schedule **and has one fewer hyperparameter** | `neff` + order + lr 5e-4: search .0221 (−87.8 %), holdout .0166 (−87.0 %), rank 0.90× / 0.82× | idem | [M] |
| C3 | Both components pay for themselves separately | order alone −66.8 % (.0600); annealing alone at the same lr −63.5 % (.0660); together −89.1 % (.0198) | `results/json/rt_sources.json`, `rt_refine.json` | [M] |
| C4 | There is an **interior optimum** in the temperature programme; "more" is not better | start ∈ {.05, .30, 1.0, 2.0} → PIP {.1273, .0848, .0909, .1476}; end ∈ {.002, .010, .050} → {.0806, .0848, .0943} | `results/json/rt_sources.json` | [M] |
| C5 | Pinning the Gram contrast back to the pretrained level **costs** stability — the low PIP is *bought* by flattening the geometry | contrast pin alone −3.6 % (.1875); on top of annealing +48.7 % (.0928) vs annealing alone +53.2 % (.0848) | idem | [N] |
| C6 | It is **not** a stability mechanism: it is a trajectory + source-removal effect | annealing alone reaches the plain recipe's geometry in **1.83–1.91×** fewer sample-passes (paired bootstrap intervals exclude 0); the gain **disappears under coordinate standardisation** (ours .3025 vs base .1813) | `rt_isocompute.json`; `RT_HUNT_RESULTS.md` §4.3, §8 | [M] |
| C7 | No mechanism in a 22-configuration screen beats the geometry surface — i.e. nothing makes two runs agree *beyond* where they landed | best residual +0.019 dex against a −0.115 dex threshold | `results/csv/rt_residual.csv` | [N] |
| C8 | The recipe has not been run on a real encoder | — | — | [G] |

## D. How the paper must phrase the result

**Allowed:** "at equal compute, deterministic ordering plus a soft-to-sharp temperature programme reduces
cross-seed geometric disagreement by ~88 % on held-out data while accuracy rises slightly; the dominant
randomness source is minibatch order, not dropout; a plain recipe needs ~1.9× more compute to reach the same
geometry."

**Not allowed:** "we make the model stable", "we reduce instability beyond what the geometry implies",
"state-of-the-art", "beats REZE", "reproducible" (we report a measured replay floor, not bit-reproducibility),
or any number that is not in this file.

## E. The statistics that must accompany every table

- **PIP** = mean over run pairs of ‖G_i − G_j‖ / ‖G_ref‖, where G = ZZᵀ of unit-row embeddings and G_ref is the
  pretrained geometry. 0 = identical geometry.
- **R = S / W** — S = spread across seeds (what everyone reports), **W = spread between replays of the same
  seed** (the machine's own floor, measured **1.5 × 10⁻⁶** here). R answers "is this real seed dependence or
  numerical noise?"; R ≫ 1 means real. Every metric gets S, W and R with a bootstrap interval.
- Accuracy side always reported with it: class-NN purity, nDCG@10, Recall@100, effective rank, hubness.
- Paired bootstrap over (seed, corpus) cells for accuracy, over run pairs for PIP.
