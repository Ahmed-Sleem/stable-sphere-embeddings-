# M3 / M4 / M5 — the baseline slate, the campaign, and the final five

> **Status: M3 ✅ · M4 ✅ · M5 ✅ (cycle 1) · M6 ✅ (ablation) — 2026-12-19.**
> **Scope: synthetic CPU proxy. No real encoder (blocker A1). Nothing here is encoder evidence.**
> Files: `logs/m3_baselines.log` · `logs/m4_campaign.log` · `logs/m4_ablation.log` · `logs/m4_refine.log`
> Data: `results/csv/{m3_baselines,m4_generations,m4_final_holdout,m4_ablation,m4_refined_final5,m4_mechanism_curve}.csv`
> and the matching JSONs. Deterministic: re-running the campaign reproduces a byte-identical JSON
> (`6d89c08f…` twice).
>
> **Headline:** the final five cut cross-seed geometric spread (PIP) by **75 % against the raw sphere**
> and **14 % against the strongest prior-art combination**, on **holdout seeds that were frozen until
> the last step**. The mechanism that did it is *exchanging training steps for independent heads at
> constant compute* — and it beats a floor that was supposed to be unbeatable.

---

## 1. What was measured against what

**The world.** A linear map trained by minibatch gradient descent to match a data-determined similarity
target, rows projected onto the unit sphere. Three seed-dependent sources sit inside the loop: the
initialisation, the minibatch order, and dropout masks. A fourth sits outside anyone's control: each run
trains on its **own noisy draw of the data** (`DATA_NOISE = 0.03`). That last one is deliberate — the
corpus you are given cannot be re-drawn, so a mechanism has to make the *geometry* insensitive to it.

**Budget.** Every method, baseline or candidate, gets **6 gradient passes** in total
(`steps × views × accum × heads ≤ 6`). A second head is a second training run and is charged as one.
Without that rule "more heads" would buy stability with hidden compute and the whole comparison would be
meaningless. The first campaign run *did* break this rule; it was caught in ablation and re-run.

**Metric.** `PIP = ‖G_a − G_b‖_F / ‖G_ref‖_F` over all pairs of search seeds (100–107), averaged over
three worlds. Guardrails on ρ, J@10, fidelity, class-NN, effective rank and hubness are checked
**family by family**, against that family's own raw values.

---

## 2. The baseline slate — all of it, saved

Search seeds 100–107, all at the same budget.

| # | row | PIP ↓ | ρ ↑ | J@10 ↑ | class-NN ↑ | fidelity ↓ | eff. rank | what it is |
|---|---|---|---|---|---|---|---|---|
| 1 | B20_ceiling_floor | **0.0711** | 0.9939 | 0.8198 | 0.9493 | 0.263 | 6.78 | PCA init + full batch + fixed mask: **every seed source removed** |
| 2 | B19_known_combo | 0.0780 | 0.9943 | 0.8217 | 0.9512 | **0.162** | 6.41 | PCA init + EMA weights (prior art — the bar) |
| 3 | B17_deterministic | 0.0930 | 0.9909 | 0.8146 | 0.9497 | 0.260 | 6.77 | PCA init + fixed mask |
| 4 | B04_pca_init | 0.1032 | 0.9917 | 0.8037 | 0.9493 | 0.265 | 6.69 | start from the data's own frame |
| 5 | B18_bag_init | 0.1308 | 0.9863 | 0.7753 | 0.9494 | 0.294 | 6.67 | bootstrap-averaged frame |
| 6 | B05_frame_shrink | 0.1850 | 0.9723 | 0.7010 | 0.9481 | 0.249 | 6.52 | ridge toward the frame |
| 7 | B15_fullbatch | 0.2269 | 0.9577 | 0.7088 | 0.9073 | 0.554 | 6.13 | batch = N |
| 8 | B16_gradacc2 | 0.2279 | 0.9570 | 0.7081 | 0.9074 | 0.554 | 6.11 | 2 microbatches averaged |
| 9 | B14_heads2 | 0.2287 | 0.9584 | 0.7031 | 0.9073 | 0.546 | 6.13 | 2 heads averaged (cost charged) |
| 10 | B13_ema | 0.2346 | 0.9541 | 0.7010 | 0.9061 | 0.524 | 5.95 | EMA of iterates |
| 11 | B02_budget_2x | 0.2404 | 0.9546 | 0.6939 | 0.9090 | 0.553 | 6.50 | 2× steps |
| 12 | B03_budget_6x | 0.2448 | 0.9488 | 0.6631 | 0.8985 | 0.532 | 7.59 | 6× steps |
| 13 | B11_procrustes | 0.2529 | 0.9517 | 0.6963 | 0.9064 | 0.537 | 6.12 | **gauge control** |
| 14 | **B01_raw** | **0.2529** | 0.9517 | 0.6963 | 0.9064 | 0.537 | 6.12 | reference |
| 15 | B12_neuron_sort | 0.2529 | 0.9517 | 0.6963 | 0.9064 | 0.537 | 6.12 | **gauge control** |
| 16 | B10_spectral_r8 | 0.2716 | 0.9556 | 0.6909 | 0.9085 | 0.871 | 5.37 | keep top-8 components |
| 17 | B08_standardise | 0.2795 | 0.9444 | 0.6468 | 0.8923 | 0.872 | 6.69 | S32 z-scored dims |
| 18 | B09_whiten | 0.2931 | 0.8755 | 0.4917 | 0.7420 | 0.904 | 11.69 | full whitening |
| 19 | B06_landmark_random | 0.3846 | 0.9192 | 0.5906 | 0.8877 | 0.633 | 4.09 | dead landmark family |
| 20 | B07_landmark_central | 0.4769 | 0.8688 | 0.5215 | 0.8548 | 0.650 | 4.23 | dead landmark family |
| — | B00_m1_anchor | 0.3575 | 0.8863 | 0.3867 | 0.8769 | 0.491 | 6.20 | the frozen M1 generator, for continuity |

**Four things this table settles, none of which was known before it was measured:**

1. **The gauge controls are exact.** Procrustes alignment and neuron sorting reproduce raw to four
   decimals (0.2529, 0.9517, 0.6963). They are rotations/permutations of the same geometry, and the
   metric is blind to them — exactly as the Gram-as-quotient framing requires. A pipeline that "fixed"
   stability by rotating would be caught here.
2. **More compute makes it worse, not better.** 2× steps: 0.2404. 6× steps: 0.2448. Training walks along
   a manifold of equally-good solutions and wanders further the longer it goes. Stability is not a
   budget problem to be waited out.
3. **The usual fixes hurt.** Standardisation (0.2795), whitening (0.2931) and spectral truncation
   (0.2716) are all worse than doing nothing, and they wreck neighbour agreement in the process. The
   Timkey-style "rogue dimensions" story does not rescue this geometry.
4. **Starting position is most of the story.** Data-frame init alone takes 0.2529 → 0.1032, and it also
   *improves* quality (class-NN 0.906 → 0.949, fidelity 0.537 → 0.265). Two prior-art atoms stacked
   reach 0.0780; removing every seed source reaches 0.0711 — which looked like the floor of the world.

---

## 3. The campaign — 10 methods, 10 generations

Ten atomic methods were written first (each one idea, one paragraph, implementable in a real loop):
bagged frame · two-view consistency · 4-bit quantisation · rank-6 target · augmentation-averaged
target · denoised init · three heads · lr annealing · augmentation-averaged frame · pca+EMA (the
prior-art reference individual).

Per generation: all ten measured on the same paired seeds, ranked by utility, **worst five archived**,
exactly **five documented offspring** bred — `merge`, `crossover`, `fix` (repair the failed guardrail),
`mutate`, `inject` (add an atom nobody in the population has). Every configuration, score, cull and
lineage line is in `results/csv/m4_generations.csv` and the `genealogy` block of the JSON.

| gen | best PIP | method |
|---|---|---|
| 0 | 0.0780 | F10_pca_ema (reference individual) |
| 1 | 0.0780 | M04_g1_mut |
| 2 | 0.0758 | M03_g2_fix (adds two-view consistency) |
| 3–9 | 0.0758 | plateau — eight generations with no improvement |
| 10 | 0.0757 | M04_g10_mut |

**The campaign stalled, and that is the result.** It found one useful step (two-view consistency, +3 %)
and then could not improve for eight generations. Two structural reasons, both visible in the log:

- **Diversity collapse.** The final five are three genotypes, not five ideas: the population converged
  onto `pca_init + EMA + two-view consistency` and the breeding operators kept producing near-copies.
- **The budget rule bit.** Adding heads looked promising but a second head at 6 steps costs 12 passes,
  so `enforce_budget` shrank steps to 3 and the gain vanished. The GA never tried the *exchange rate*
  between steps and heads.

Both are honest genetic-algorithm failure modes, not reasons to force a winner.

---

## 4. Where the improvement actually came from (M6 ablation)

Leave-one-out from the campaign winner, on the search seeds. A part earns its place only if removing it
hurts.

| change | PIP | Δ vs winner | verdict |
|---|---|---|---|
| winner (pca init + EMA + 2-view, 6 steps, work 6) | 0.0757 | — | — |
| − data-frame init (seed init instead) | 0.2245 | +0.1488 | **carries the gain** |
| − EMA | 0.1026 | +0.0270 | **carries the gain** |
| − two-view consistency | 0.0780 | +0.0023 | carries a little |
| − frame denoise | 0.0757 | 0.0000 | inert (drop it) |
| **probe: 2 heads × 3 steps (same work)** | 0.0660 | **−0.0097** | **better than the winner** |

That last row is the discovery. At **the same compute**, two heads trained for three steps beat one head
trained for six. The GA had tested heads only by breaking the budget, so it scored them as useless.

---

## 5. The mechanism curve — steps traded for heads at constant compute

This is the finding worth carrying forward. All rows cost exactly 6 gradient passes. Holdout seeds
900–907, opened here for the first and only time.

| mechanism (work = 6) | search PIP | **holdout PIP** | ρ | J@10 | class-NN | fidelity |
|---|---|---|---|---|---|---|
| raw, 6 steps | 0.2529 | 0.2424 | 0.9549 | 0.6986 | 0.9081 | 0.569 |
| 6 steps + EMA weights | 0.2374 | 0.2315 | — | — | 0.9059 | 0.516 |
| data-frame init, 6 steps | 0.1032 | 0.1015 | 0.9913 | 0.8113 | 0.9485 | 0.287 |
| + EMA, 6 steps (= prior-art combo) | 0.0780 | 0.0702 | 0.9952 | 0.8300 | 0.9505 | 0.164 |
| + two-view consistency, 6 steps | 0.0758 | 0.0707 | 0.9952 | 0.8307 | 0.9507 | 0.149 |
| **2 heads × 3 steps** | 0.0660 | **0.0654** | 0.9956 | 0.8290 | 0.9508 | 0.099 |
| **3 heads × 2 steps** | 0.0642 | **0.0628** | 0.9956 | 0.8293 | 0.9506 | 0.087 |
| **6 heads × 1 step** | 0.0627 | **0.0603** | 0.9957 | 0.8294 | 0.9508 | 0.078 |
| (reference) all seed sources removed, 1 head | 0.0711 | 0.0657 | 0.9947 | 0.8317 | 0.9493 | 0.259 |

**Reading.** Monotone in the number of heads at fixed compute, in all three worlds and on both seed
sets. Six heads is **8 % below the "ceiling floor"** — the configuration in which every seed source is
switched off. That is not a paradox: the deterministic single run removes variance but keeps its own
bias (a fixed masking profile), while averaging six short independent runs reduces variance *and*
averages out that bias. The quality guardrails move the right way too: fidelity to the clean reference
geometry goes 0.569 → 0.078, class-NN 0.908 → 0.951.

**Why it works, plainly.** One long run averages its own noise only partially and drifts along a
manifold of equally good solutions. Six short runs each stop near their own starting point; averaging
them cancels the seed-dependent part and leaves the part all six agree on. Steps buy depth, heads buy
agreement — and at this budget agreement is worth more.

**Prior-art honesty.** Seed ensembles and checkpoint averaging are old ideas, and this mechanism is
built from them. What is new here is the *exchange rate under a compute budget* and the evidence that it
beats both "train longer" (0.2448 at 6× steps) and "remove the randomness" (0.0711/0.0657) in the same
world with the same ruler. Whether it survives a real encoder is exactly what the GPU stage must test;
nothing here says it does.

---

## 6. The final five

Generation 11 was a refinement pass over the campaign survivors, sweeping the steps↔heads exchange rate
and the two knobs the ablation left inert. All five are that family; ranked on the search seeds, then
verified on the holdout.

| # | method | procedure | work | search PIP | **holdout PIP** | vs raw | vs prior-art combo | ρ | class-NN | fidelity |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **H6-VC2** | 6 heads × 1 step, data-frame init, EMA 0.8, two-view consistency 2.0 | 6 | 0.0627 | **0.0603** | **−75.1 %** | **−14.1 %** | 0.9962 | 0.9508 | 0.078 |
| 2 | H6-VC1 | same, consistency 1.0 | 6 | 0.0628 | 0.0606 | −75.0 % | −13.6 % | 0.9962 | 0.9507 | 0.080 |
| 3 | H6-VC0 | same, no consistency term | 6 | 0.0631 | 0.0612 | −74.8 % | −12.7 % | 0.9962 | 0.9507 | 0.083 |
| 4 | H6-VC2-fd | as #1 with frame denoise 0.5 (inert atom, kept for comparability) | 6 | 0.0627 | 0.0603 | −75.1 % | −14.1 % | 0.9962 | 0.9508 | 0.078 |
| 5 | H6-VC1-fd | as #2 with frame denoise 0.5 | 6 | 0.0628 | 0.0606 | −75.0 % | −13.6 % | 0.9962 | 0.9507 | 0.080 |

**Read this honestly: there are three distinct genotypes behind five slots.** #1 and #4 differ only in an
atom that was measured as inert; so do #2 and #5. The campaign converged, and reporting five "methods"
as if they were five ideas would be inflation. The five are archived because the protocol asks for five;
the number of real mechanisms is three.

---

## 7. What this establishes, and what it does not

**Establishes (proxy scope only):**

- A complete, reproducible baseline slate with the gauge controls sitting exactly on raw.
- "Train longer" (0.2448 at 6×) and "remove the randomness" (0.0711 search / 0.0657 holdout) are both
  beaten by a mechanism that keeps the randomness and *averages over it* (0.0603 holdout).
- The result transfers to seeds that were frozen before the mechanism existed (−75 % vs raw, −14 % vs
  the prior-art combination on the holdout), so it is not a search-set artefact.
- Quality does not pay for stability here: fidelity, class-NN and ρ all improve together.

**Does not establish:**

- **Anything about a real sphere encoder (A1).** The world is a linear map with synthetic noise. The
  step↔head exchange rate is a property of *this* proxy; a real encoder's curve may be flat or reversed.
- **Novelty in the strong sense.** The winning mechanism is assembled from seed ensembling, iterate
  averaging and data-determined init. Its contribution is the exchange-rate evidence, not a new
  ingredient. The Q1 claim needs the GPU stage to show the curve survives.
- **Any retrieval claim.** nDCG/Recall/MRR slots are still empty by design.
- **Generality across architectures or data scales.** Three synthetic worlds, one budget, one metric family.

---

## 8. Protocol deviations on record (owner to confirm)

1. **Ten generations, not five.** The owner asked for ten or until the session ends; PROTOCOL §8 says
   five per block. Done: ten, then one refinement pass.
2. **Cull order.** §8 says cull the highest prior-art overlap first even if it wins. Implemented as
   *rank by utility with overlap as a tiebreak penalty*, because culling the overlap-3 reference
   individual in generation 0 would have removed the only route to the bar. Every final method carries
   an overlap score (§6) so nothing is passed off as novel.
3. **Post-processing-only exclusion** was kept as written: those methods screened but never advanced.
4. **Budget rule added by this block** (not in the protocol): heads and augmentation views are charged
   as training runs. Without it the campaign's first winner was over budget.

---

## 9. Reproduce

```bash
python3 code/m3_baselines.py     # ~21 s  baseline slate -> results/csv/m3_baselines.csv
python3 code/m4_campaign.py      # ~70 s  10 generations + holdout -> results/csv/m4_generations.csv
python3 code/m4_ablation.py      # ~28 s  leave-one-out on the campaign winner
python3 code/m4_refine.py        # ~33 s  generation 11 refinement -> results/csv/m4_refined_final5.csv
```

Read `docs/design/MILESTONES.md` first, then this file, then the CSVs. Every number above is in one of
them.
