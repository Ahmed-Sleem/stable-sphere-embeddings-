# code/ — the CPU harness

All scripts are CPU-only, NumPy/SciPy, and operate on **synthetic challenges**. They filter ideas; they
are not encoder evidence. Run everything through `run_local.sh` (the scripts write to hard-coded
`/home/user/*.json|csv`, and the wrapper symlinks them back into `results/`).

```bash
python3 code/m1_two_tests.py                      # the FROZEN two tests (M1) + plain baselines (M2)
bash code/run_local.sh landmark_15_method_screen     # regression test of the harness

python3 code/m3_baselines.py       # 20-row baseline slate        (~21 s)
python3 code/m4_campaign.py        # 10 generations + holdout     (~70 s)
python3 code/m4_ablation.py        # leave-one-out on the winner  (~28 s)
python3 code/m4_refine.py          # steps<->heads refinement     (~33 s)
python3 code/m5_campaign2.py       # 10 generations, cycle 2      (~117 s)
python3 code/m5_ablation2.py       # geometric-ablation + clip    (~37 s)
python3 code/m5_master_table.py    # the deliverable table        (~23 s)
python3 code/m6_campaign3.py       # cycle 3: spectrum exchange   (~155 s)
python3 code/m6_campaign4.py       # cycle 4: 0.80 rank margin    (~152 s)
python3 code/m6_ablation.py        # ablation + decomposition     (~64 s)
python3 code/m6_maturity.py        # 5 robustness stress tests    (~112 s)
python3 code/m6_figures.py         # paper figures                (~6 s)
python3 code/m7_replication.py     # 12-draw replication          (~78 s)
python3 code/m7_controls.py        # placebos + fresh seeds       (~68 s)
python3 code/m8_final_exam.py      # noise/d_out/new worlds       (~36 s)
python3 code/m8_baseline_ladder.py # 21 baselines + SPEX ranked   (~22 s)
bash    code/run_all.sh            # everything, in order         (~10 min)
bash code/run_local.sh sphere_stability_cpu_genetic  # proxy GA cycle (only when asked)
```

## Live scripts

| Script | What it does | Writes |
|---|---|---|
| **`m1_two_tests.py`** | **The frozen two-test harness.** Test 1 (PIP, Gram-ρ, Jaccard/overlap@5/10/20/50, second-order cosine, stable core, standardised variant, all pairs) · Test 2 (class-NN purity, clean-reference fidelity, effective rank, hubness) · `R = D/F` against two floors (`W_exact`, `W_across_paths`) · controls (duplicate, rotation, noise dose, collapse) · plain baselines (raw, random/central landmarks) · `eps` calibration against the null world. Config is frozen in the header; holdout seeds 900–907 are reserved and unused. Runs from the repo root in ~12 s. | `logs/m1_two_tests.log`, `results/json/m1_two_tests.json`, `results/csv/m1_*.csv` |
| `sphere_stability_cpu_genetic.py` | The proxy harness: metrics (PIP, Gram-ρ, J@10, fidelity, class-NN, effective rank), the seven controls (duplicate, rotation, noise dose, collapse, raw, random, central), a 15-method screen, and a 10→5 GA loop. **The direct ancestor of the stage-1 test code.** | `logs/sphere_stability_cpu_genetic.log`, `results/json/sphere_stability_cpu_genetic_results.json` |
| `landmark_15_method_screen.py` | The 15 fixed-matrix transforms on one fixed 144-point challenge. Reproduces the archived audit log character-for-character; it is the harness's **regression test**. | stdout → compared with `logs/sphere_stability_proxy_audit.log` |
| `seed_stability_cpu_screen.py` | Small seed/anchor screen with a planted reference geometry (`G_ref`); Procrustes and class-neighbour diagnostics. Prototype of the seed-side test. | stdout only |
| `landmark_genetic_holdout_baselines.py` | Prints the holdout baseline table (raw / random-32 / central-32) still cited in `PROTOCOL.md` §10. | `logs/landmark_genetic_holdout_baselines.log`, `results/json/landmark_genetic_holdout_baselines.json` |
| `landmark_genetic_search.py` | Frozen legacy GA that the line above imports. **Do not extend.** | — |
| `spherical_landmark_round10.py`, `spherical_landmark_round14.py` | Imports of the line above (frozen round code). **Do not extend.** | — |
| `stability_lab.py` | The campaign world and everything shared: a linear sphere encoder trained by minibatch SGD, the four seed-dependent sources, the atoms (init, EMA, view consistency, heads, quantisation, target/frame averaging, spectral gate, gauge fixes), the metrics and the evaluator. Import it, do not fork it. | — |
| `m3_baselines.py` | The 20-row baseline slate on one frozen budget, including the gauge controls and the "every source removed" floor. | `logs/m3_baselines.log`, `results/json/m3_baselines.json`, `results/csv/m3_baselines.csv` |
| `m4_campaign.py` | 10 atomic methods, 10 generations, 5 survivors, 5 documented offspring per generation, full lineage, holdout at the end. | `logs/m4_campaign.log`, `results/json/m4_campaign.json`, `results/csv/m4_generations.csv`, `results/csv/m4_final_holdout.csv` |
| `m4_ablation.py` | Leave-one-out on the campaign winner; asserts the recorded PIP reproduces to 1e-9 first. | `logs/m4_ablation.log`, `results/csv/m4_ablation.csv` |
| `m4_refine.py` | Generation 11: the steps-to-heads exchange rate at constant compute, then the final five on the holdout. | `logs/m4_refine.log`, `results/csv/m4_refined_final5.csv` |
| `m5_campaign2.py` | Cycle 2: ten generations with the geometric atoms (eigen-clip, Gram-mean, gauge-aligned head averaging, sharpening), bounded mutation, holdout at the end. | `logs/m5_campaign2.log`, `results/json/m5_campaign2.json`, `results/csv/m5_generations.csv` |
| `m5_ablation2.py` | Leave-one-out on the cycle-2 winner plus a clip sweep that shows where the rank guardrail stops the mechanism. | `logs/m5_ablation2.log`, `results/csv/m5_ablation2.csv` |
| `m5_master_table.py` | Every row that matters (baselines, cycle-1 and cycle-2 winners, floor) on **both** seed sets with guardrail status. This is the table to read first. | `results/csv/m5_master_table.csv` |
| `m6_campaign3.py` / `m6_campaign4.py` | Cycles 3 and 4 of the genetic search around the spectrum-exchange family; cycle 4 selects at 0.80 × raw rank after cycle 3 exposed the guardrail drift. | `logs/m6_campaign{3,4}.log`, `results/{json,csv}/m6_*` |
| `m6_ablation.py` | Leave-one-out on SPEX, clip and spectrum-mix sweeps, and the rotation-vs-spectrum decomposition the method was designed from. | `results/csv/m6_ablation.csv` |
| `m6_maturity.py` | Five stress tests: data draws, budget, size, matched rank, scale invariance. | `results/csv/m6_maturity.csv` |
| `m7_replication.py` | Freezes SPEX and re-draws the world twelve times: 11/12 wins, mean paired gain 20.2 %. The paper's headline robustness number. | `results/csv/m7_replication.csv` |
| `m7_controls.py` | Placebo controls (random / bottom subspace, reversed / uniform spectrum), fresh evaluation-seed sets, the head-count sweep and a paired bootstrap. | `results/csv/m7_controls.csv` |
| `m8_final_exam.py` | Four tests the method never saw: the noise sweep, the output-dimension sweep, two new worlds (G4 heavy-tailed, G5 nested) and rank against the data's own geometry. | `results/csv/m8_final_exam.csv` |
| `kaggle_paired_delta.py` | Paired run-bootstrap of the Kaggle encoder run: ΔPIP per arm vs `raw`, resampling **runs** so both arms are scored on the same resample. Needs no GPU — reads `results/json/kaggle_encoder_all.json`. | `results/csv/kaggle_encoder_paired_delta.csv` |
| `m8_baseline_ladder.py` | All 21 catalogue baselines and SPEX on the holdout, ranked: SPEX is first of 22. | `results/csv/m8_baseline_ladder.csv` |
| `fetch_real_text.py` | Downloads the three real corpora through `api.github.com` (AG News, Reuters-21578, TREC-6), class-balances them and records commit + SHA-256 in `data/real_text/MANIFEST.json`. | `data/real_text/*.jsonl` |
| `realtext_lab.py` | **The calibrated local test.** Real corpora, TF-IDF→SVD(384) "pretrained" features, six 200-step fine-tunes from a shared start, then the **GPU runner's own arms** (`apply_arm` etc. imported, not re-implemented). Prints the local-vs-GPU rank correlation and the three verdict checks. | `results/json/realtext_quick.json`, `results/csv/realtext_{arms,compare}_quick.csv` |
| `calib_ladder.py` | The 2×2×2 ladder (data × init × width) that shows the old proxy's verdict is not a data effect: post-hoc SPEX loses in all eight cells. | `results/json/calib_ladder.json`, `results/csv/calib_ladder.csv` |
| `rt_engine.py` | The real-text campaign engine: the calibrated fine-tune with ten in-training mechanisms (`Cfg`), the post-hoc baselines, and the metrics/eligibility used by every RT script. | — |
| `rt_campaign.py` | The genetic search on the calibrated test: population 10 (chosen by mechanism) → 5 survivors → 5 offspring × 5 generations, equal compute, prior-art overlap per candidate, holdout on corpus `reuters` + seeds 15/16. | `results/json/rt_campaign.json`, `results/csv/rt_generations.csv`, `logs/rt_campaign.log` |
| `rt_drift.py` | Tests whether the campaign ranked ideas or just movement: PIP against drift from the pretrained representation (Spearman +0.987, log-log slope 0.53). | `results/csv/rt_drift.csv`, `results/json/rt_drift.json` |
| `rt_frontier.py` | The same ten mechanisms under both objectives (unsupervised and supervised) — the stability/accuracy frontier and which candidates are admissible. | `results/csv/rt_frontier.csv`, `results/json/rt_frontier.json` |
| `rt_hunt.py` | The ten-cycle hunt. Population of 10 chosen by mechanism, 5 survivors, 5 novel genotypes per cycle (crossovers must differ from both parents; genotypes memoised), equal compute, prior-art overlap, holdout, and a robustness check of the winner under the unsupervised recipe. `--pop refine` runs the second search around the first winner. | `results/json/rt_hunt{,_v1,_v2}.json`, `results/csv/rt_hunt_generations*.csv`, `logs/rt_hunt*.log` |
| `rt_anneal.py` | Mechanism ablations for the winner: endpoint vs direction vs schedule, batch dilution at matched batch, map and embedding spread, step-budget robustness, and the lr/annealing separation. Prints which predictions held. | `results/json/rt_anneal.json`, `results/csv/rt_anneal.csv`, `logs/rt_anneal.log` |
| `rt_confound.py` | **The disqualifier.** Fits PIP against drift and Gram contrast on a surface with no annealing in it (R² 0.955) and locates the annealing arms as residuals. Writes the coefficients `rt_residual.py` reads. | `results/json/rt_confound.json`, `results/csv/rt_confound.csv`, `docs/paper/figures/rt_anneal_confound.png` |
| `rt_residual.py` | Screens all 22 engine configurations against the fitted surface at equal compute and reports which (if any) are real mechanisms. | `results/json/rt_residual.json`, `results/csv/rt_residual.csv` |
| `rt_isocompute.py` | Budget curves for the plain recipe and the annealed ones, paired bootstrap intervals (run pairs for PIP, seed × corpus for accuracy), and the compute needed to match an annealed run. | `results/json/rt_isocompute.json`, `results/csv/rt_isocompute.csv`, `docs/paper/figures/rt_isocompute.png` |
| `rt_leaderboard.py` | **The bar.** 8 encoders (B00 pretrained/plain, our two annealing arms, B30 rank clip, B31 relational distillation, B32 VICReg, B34 EMA) × 15 second-stage rows (B10/B11/B12/B39, the paper's `combo`/`spex_*`, gauge controls) at equal 6,400 sample-passes, one metric path, guards, collapse-trap flagging, holdout on the leaders. Caches the search stage. | `results/json/rt_leaderboard.json`, `results/csv/rt_leaderboard.csv`, `results/cache/rt_leaderboard_search.json`, `logs/rt_leaderboard.log` |
| `rt_refine.py` | Fits the annealing arm inside the rank guard: `lr` × `temp_end` grid with the rule declared before the run, top three to the holdout, then the survivor across the whole second-stage slate. | `results/json/rt_refine.json`, `results/csv/rt_refine.csv`, `logs/rt_refine.log` |
| `rt_sources.py` | Side experiments with a stated question each: temperature range (interior optimum), adaptive temperature (`adapt="neff"`, bisection on the effective-negatives target), contrast pinning (negative), and **P3 source isolation** — batch order vs dropout vs both. Ends on the holdout with the guards. | `results/json/rt_sources.json`, `results/csv/rt_sources.csv`, `logs/rt_sources.log` |
| `rt_figures.py` | The drift law and the frontier. | `docs/paper/figures/rt_{drift_law,frontier}.png` |
| `kaggle_figures.py` | The four Kaggle-encoder figures **plus** the calibration figure, from the committed CSVs/JSON only — no GPU, no notebook. | `docs/paper/figures/kaggle_*.png`, `calib_local_vs_gpu.png` |
| `kaggle/spex_kaggle.py` (outside `code/`) | The whole real-encoder study as one paste-and-run Kaggle cell; see `kaggle/README.md` and `docs/records/KAGGLE_ENCODER_RESULTS.md`. | `results/kaggle_encoder_*` |
| `run_all.sh` | Reproduces every number in the paper, in dependency order. `--fast` skips the campaigns. | `docs/paper/REPRODUCE.md` |
| `m6_figures.py` | The six paper figures. | `docs/paper/figures/*.png` |
| `run_local.sh` | Runs a script from `code/` with the `/home/user` path shims. | — |

## Not in this folder any more

18 round/consensus/GA scripts and their logs/results were archived on 2026-12-19 because they belong to
method families that never beat the raw sphere (`archive/MANIFEST.md`). They are kept under `archive/legacy/`
(tracked) if a number ever needs re-checking.

## Rules for new code here

1. A metric or control may be **added**, never silently dropped.
2. Any new harness prints the **standardised (z-scored) variant** alongside the raw metrics.
3. Any new harness charges **every** training pass to a fixed work budget — a second head is a second
   run. A method that cannot pay for itself is not a method. Any new harness prints **`R = S/W`** (between-seed spread over replay spread) with a run-level
   bootstrap interval.
4. Controls are wired into the same run as the candidates; a control that cannot fail is not a control.
5. Search seeds and holdout seeds are disjoint, and both lists live at the top of the file.
6. No number is reported without the log line that produced it.
