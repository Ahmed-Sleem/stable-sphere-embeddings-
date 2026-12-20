# AUDIT AND TODO — open gaps, risks and blockers

> **Path note (2026-12-19 cleanup):** entries dated before this line use the *old* layout. The records now
> live in `docs/records/`; old protocol/history/study files are in `archive/legacy/docs/` (see
> `archive/MANIFEST.md`). The text of past entries is not rewritten.

**Rule:** a gap is not closed without proof. Nothing is silently dropped. Last updated 2026-12-19
(session 2). Owner column = who can close it.

## A. Scientific blockers (the important ones)

| ID | Gap | Evidence of the gap | Owner | Next action |
|---|---|---|---|---|
| A1 | **CLOSED 2026-12-19.** An equivalent runnable setup now exists: a real pretrained encoder (`all-MiniLM-L6-v2`), three pinned corpora with disjoint train/anchor/query slices, and six independent runs per dataset at an identical budget — all as one paste-and-run Kaggle cell (`kaggle/spex_kaggle.py`). The user's own generator code was never supplied and is no longer needed for the premise. | `docs/records/KAGGLE_ENCODER_RESULTS.md`, `results/csv/kaggle_encoder_*.csv` | — | Nothing; keep the checkpoint and slices pinned |
| A2 | **CLOSED 2026-12-19 — verified.** Six encoder runs differing only in seed give PIP 0.38 / 0.45 / 0.25 (20ng / agnews / emotion) while keeping class-NN 0.73 / 0.70 / 0.42, with a measured replay floor W ≈ 1.5e-6: the premise holds on a real encoder and is *not* numerical noise. | `docs/records/KAGGLE_ENCODER_RESULTS.md` §0, §4.1 | — | Nothing |
| A16 | **The frozen SPEX genome does not transfer to the real encoder.** Pooled paired ΔPIP vs raw **+0.96** [0.78, 1.08] with no usefulness gain; worse on all three datasets. The rank clip (r = 10, calibrated at width 12) is the dominant atom and is monotone-harmful at width 128; the head ensemble, EMA, view consistency and the aggregation rule are **inert** (heads 1 vs 6 differ by 0.03 %). | `docs/records/KAGGLE_ENCODER_RESULTS.md` §4.2–§4.5 | Owner | Decide the paper's route: reposition on the phenomenon + negative transfer, or test the run-level ensemble (H = 3) first. See §6 of the record |
| A17 | **The only arm that beats raw on both axes is not SPEX.** Coordinate standardisation: ΔPIP −0.0715 [−0.083, −0.056] pooled with class-NN +0.001 and nDCG +0.003. It is two lines and has no mechanism. | `results/csv/kaggle_encoder_paired_delta.csv` | Agent | Either fold it in as a mandatory pre-processing step for any future arm, or report it as the honest baseline it is |
| A18 | **Whitening "wins" on PIP by collapsing the geometry.** ΔPIP −0.152 (best of all) while class-NN falls 0.615 → 0.388 and the off-diagonal Gram spread 0.088 → 0.037. Any future table that reports PIP without a usefulness column would have selected it. | `results/csv/kaggle_encoder_arms.csv` | Agent | Keep `class_nn`, `ndcg@10` and `gram_std` beside every PIP number; never rank on PIP alone |
| A19 | **Heads × clip interaction untested.** The head sweep ran at the frozen clip, the keep sweep at six heads, so "the ensemble is inert" is conditional on a rank-10 output. | `KAGGLE_ENCODER_RESULTS.md` §5 | Agent | One extra arm set: heads ∈ {1, 3, 6} at keep 106/128 — minutes of GPU |
| A20 | **`full` preset never run.** Everything above is `quick`: 6 runs, 800 anchors, 64 tokens, one lr regime. | `kaggle/README.md` | Agent | Run `MODE="full"` (8 runs, both regimes, 96 tokens, ~1 h) before any encoder number goes in the paper |
| A24 | **The RT campaign's win is real but one-dimensional.** PIP is a monotone function of drift from the pretrained representation (Spearman +0.987, log-log slope 0.53, 14 configurations): every eligible candidate is a different way of writing "move less". | `docs/records/RT_CAMPAIGN_RESULTS.md` §3; `results/csv/rt_drift.csv` | Agent | Accept nothing as a mechanism unless it sits below the drift curve (`e < 0`) at non-inferior accuracy |
| A25 | **The unsupervised fine-tune buys no quality** (class-NN 0.637 / nDCG 0.671 vs 0.648 / 0.681 with no fine-tune), so stability there is free and meaningless. With a supervised signal the fine-tune earns +0.077 class-NN / +0.061 nDCG and stability costs accuracy. | `CALIBRATION_RESULTS.md`, `RT_CAMPAIGN_RESULTS.md` §4–§5 | Owner | Decide the study's setting: supervised recipe (needs one GPU re-run to stay aligned) or measurement paper |
| A26 | **Only one of ten mechanisms is admissible under a supervised fine-tune**, and it is prior art (L2-SP / trust region): −7.2 % PIP for −0.4 % nDCG. | `results/csv/rt_frontier.csv` | Agent | Route 1: search objectives (harder negatives, memory queue, self-distillation, agreement distillation) not regularisers |
| A27 | **The ten-cycle hunt's winner is a trajectory, not a mechanism.** Temperature annealing (`.30 → .005`) wins raw PIP by −49.6 % on the search corpora and −43.0 % on the holdout with accuracy *up*, but a no-anneal geometry surface (drift + Gram contrast, R² 0.955) predicts its PIP to within 1.07–1.22×, and its residuals are **positive** (+0.029 to +0.085 dex) against a −0.115 dex threshold. | `docs/records/RT_HUNT_RESULTS.md` §3; `results/json/rt_confound.json`, `rt_hunt_v2.json` | Agent | Never select on raw PIP again; select on the residual against the geometry surface, and report the residual beside every PIP number |
| A28 | **No mechanism in the slate beats the geometry surface.** 22 configurations screened at equal compute: the most negative residual is +0.019 dex (trust region), and the "stabilisers" are the worst — rank clip +0.247/+0.279 (4–5 σ), input noise +0.158, output averaging +0.153. | `results/json/rt_residual.json` | Agent + owner | Either propose mechanisms that act on the shared *relational* structure (the read-out suggests agreement distillation, not weight-space regularisation), or accept the negative result as the paper's finding |
| A29 | **The drift–PIP relation is a hump, not a power law.** On a budget curve PIP rises to a peak at 3,200 sample-passes (0.357) then falls to 0.057 at 19,200; the committed +0.53 slope sampled the rising branch, the new surface fit samples the falling one (−0.580). Both were honest; neither is the law. | `results/csv/rt_isocompute.csv`, `rt_confound.csv`; `docs/records/RT_CAMPAIGN_RESULTS.md` §3 | Agent | Report the two-coordinate law and the hump in the measurement paper; do not quote a single drift exponent |
| A30 | **The method claim that survives is compute efficiency, unverified off this instrument.** Annealing reaches the plain recipe's PIP/class-NN/nDCG in 1.83–1.91× fewer sample-passes (paired intervals exclude 0), but everything here is numpy-emulated 384-d TF-IDF/SVD features, 3 seeds × 2 corpora. | `docs/records/RT_HUNT_RESULTS.md` §4.3; `results/json/rt_isocompute.json` | Agent | Re-run the iso-compute curve on the real encoder (`kaggle/spex_kaggle.py`) before any efficiency number enters the paper; add the B38/B30 comparator row at equal budget |
| A31 | **Rank guard is load-bearing and was hit twice.** Annealing at lr 8e-4 gives PIP 0.0652 with class-NN 0.787 (better than the winner) but effective rank 102 = 0.73 × base; a further variant reaches class-NN 0.808 at rank 66. Both were culled. | `results/json/rt_hunt_v1.json` (`g9_m2`), `rt_hunt_v2.json` (`g9_m1`) | Owner | If those variants are wanted in the paper, the 0.75 × rank guard has to be re-argued explicitly, not relaxed silently |
| A32 | **The bar used in the ten-cycle hunt was too low.** It compared annealing only with the plain same-recipe fine-tune. The full catalogue slate (120 rows: 8 encoders × 15 second-stage rows, equal 6,400 sample-passes) shows the best catalogue row **is** the plain fine-tune (PIP 0.1809); every catalogue mechanism is either inert (B31 +0.3 %, B32, B34), unsound (B10 centering, B12 abtt, B39 standardise), actively worse (B30 rank clip 0.2944) or the collapse trap (**B11 whitening: PIP 0.0000 with class-NN .247**), and the paper's own SPEX family loses badly at width 128 (1.45 / 0.54 / 1.47). | `docs/records/RT_HUNT_RESULTS.md` §8; `results/csv/rt_leaderboard.csv` | Agent | Keep the 120-row slate as the reference table for any future candidate; never rank a PIP-only row again |
| A33 | **The annealing advantage is not universal and dies under standardisation.** Ours wins 8/15 second-stage rows and loses under centering, abtt8, standardise, PCA/spectral and two SPEX rows; pooled ΔPIP +0.047 [−0.011, +0.114]. `B39_standardise`: ours 0.3025 vs base 0.1813. A per-coordinate z-score cannot remove a gain that lives in *directions*, so this is independent evidence that the arm moves scale/shape, not relational structure (consistent with A27). | `results/json/rt_refine.json` (`second_stage`); `RT_HUNT_RESULTS.md` §8 | Agent | Treat "wins on raw" as insufficient; any candidate must be reported across the second-stage slate |
| A34 | **The v2 winner fails the holdout rank guard and has been demoted.** On `reuters` seeds 15/16 it reaches PIP 0.0446 (−65 %) with class-NN .945 but effective rank 74 vs 102 = 0.73×, under the 0.75× floor. The guard-fitting setting (lr 5e-4, T .30 → .010, cosine) passes on both corpora: −63.5 % search / −58.0 % holdout, rank 0.90× / 0.82×, class-NN .751/.941, nDCG .766/.954. | `results/json/rt_refine.json`, `rt_leaderboard.json` (`holdout`) | Agent | Use lr 5e-4 / T .30→.010 as the candidate of record; re-check the guard on the GPU run |
| A35 | **No comparator row at the published setting.** B30 is approximated only as a training-time rank clip (and lost); **B38 REZE is not implemented at all** — not even the spectral-shrinkage approximation. The Q1 bar in `GAP_AND_NOVELTY.md` §4 still requires both at equal budget. | `docs/research/BASELINE_CATALOGUE.md` B30/B38; absence in `code/rt_engine.py` | Agent + owner | Implement REZE's adaptive per-eigencomponent shrinkage and re-run the leaderboard; both comparators need the real encoder before anything is claimed |
| A36 | **Batch order owns two thirds of the cross-seed disagreement; dropout owns none.** Making the order seed-independent leaves PIP 0.0600 (33.2 % of base 0.1809) with class-NN *up* (.720) and rank unchanged; making dropout seed-independent leaves 0.1854 (102.4 %); both → PIP exactly 0 (determinism control). Every inert regulariser in the catalogue was applied to the wrong source. | `docs/records/RT_SOURCES_RESULTS.md` §4; `results/json/rt_sources.json` | Agent | Lead the measurement strand with this decomposition; re-run it on the real encoder before submission |
| A37 | **Adaptive temperature is available and is preferable to a tuned ramp.** `adapt="neff"` bisects the temperature each step to hold the effective number of negatives on a soft→sharp schedule: +52.0 % PIP vs +53.2 % for the best fixed cosine ramp, with the starting temperature irrelevant and the ramp shape/endpoints removed from the hyperparameter list. | `results/json/rt_sources.json`; engine knobs `adapt/neff_start/neff_end` | Agent | Use the adaptive form as the paper's method; keep the fixed ramp as the ablation |
| A38 | **Pinning the Gram contrast costs stability — third independent proof that PIP is geometry.** Forcing the batch Gram's contrast back to the pretrained level gives −3.6 % alone and drags annealing from +53.2 % to +48.7 %. The low PIP is bought by the flattening, not caused beside it. | `results/json/rt_sources.json` §3 | Agent | Report as a negative result next to the standardisation wipe-out (A33) |
| A39 | **The two-component candidate is the method of record.** Deterministic data order + adaptive/annealed temperature at lr 5e-4: search PIP 0.0198 (−89.1 %), holdout 0.0156 (−87.8 %), class-NN .753/.938, nDCG .755/.945, rank 0.90×/0.82× — passes every guard on both corpora at equal compute. Caveat that must travel with it: a *removed* source is not a reproducible one, so the base number (0.1809) is reported beside the recipe number, and `fixed_both = 0` stays a control. | `docs/records/RT_SOURCES_RESULTS.md` §5; `docs/paper/CLAIMS_AND_EVIDENCE.md` C1–C3 | Agent | GPU re-run, then write the method section around it |
| A40 | **The near-optimal temperature cannot be computed from a batch statistic** (owner's hypothesis, tested): log temp* vs log(batch similarity spread) has slope 1.86, R² 0.87, but the ratio drifts 9.7 → 2.3 over training, and the closed form `temp = κ·spread` loses the gain at every κ (2.5 → +3.2 %, 4 → −15.7 %, 8 → −35.0 %). The optimum is parameterised by the intended number of effective negatives, which the bisection controller solves directly. | `docs/records/RT_SOURCES_RESULTS.md` §9; `code/rt_engine.py` (`trace`, `adapt="scale"`) | Agent | Ship the bisection in the GPU code; keep `scale` as a documented negative |
| A41 | **GPU code for the method of record is written but unrun** — `kaggle/spex_v2_kaggle.py` (single paste-and-run cell, two T4s interleaved, resume cache, five arms, replay floor W, bootstrap). No GPU is available in this sandbox, so the file is syntax-checked only. | `kaggle/spex_v2_kaggle.py` | Owner | Run it on Kaggle; nothing from the CPU instrument enters the paper until its direction reproduces there. the in-cell `MODE="selftest"` runs 24 assertions over the real training loop on CPU with a tiny random encoder; CUDA execution remains the unverified surface |
| A42 | **The first CUDA attempt failed and the cause is recorded**: `embed_texts` passed `mask.to(dev)` inline to the model but then pooled with the CPU copy of `mask` — invisible on CPU, `Expected all tensors to be on the same device` on CUDA. Fixed by rebinding both tensors before use, plus device assertions in the embedding path and in the training step. Second finding from the same attempt: the cell had no faithful GPU analogue for B30, so it is not carried over (a batch-level rank-128 projection is a silent no-op at batch 64) and the run now prints which comparators are missing. | `kaggle/spex_v2_kaggle.py`; `kaggle/README.md` | Agent | Rerun `MODE="selftest"` then `"quick"` on Kaggle |
| A43 | **The cell now defaults to the real-data run with a preflight gate.** `MODE="quick"` (12 arms × 6 seeds × 200 steps, agnews/emotion/20ng) is the default; three real steps of `base` on the first corpus check that the encoder loaded, the weights move and the embeddings are finite before the session is spent. Two guards added from a dry run: the no-signal threshold moved to PIP < 1e-3 (or < 5·W) because percentages were being printed on 1.25e-4, and cache keys now include a code version so a changed training path cannot silently reuse old embeddings. 20ng's HuggingFace fallback selects the same six categories by name and refuses otherwise. | `kaggle/spex_v2_kaggle.py` | Agent | First real numbers still pending; B38/B30 remain open |
| A44 | **PIP is confounded with drift, and we found it ourselves.** Across nine probe-D arms, drift→PIP r = +0.917 while drift→class-NN is flat; across probe A's high-drift arms quality collapses (0.72→0.65) exactly where PIP looks best. Consequence: every stability claim must be drift-matched, the earlier "88 %" and "accuracy went up" claims are withdrawn for real encoders, ordering is unproven (sign flips with budget), and the only surviving method claim is Polyak averaging at matched drift. | `docs/records/GPU_PROBES_A_D.md` | Agent | Next: drift-matched lr sweep, ordering at matched drift, cliff localisation, second corpus |
| A21 | **The CPU proxy's method verdict is an artefact and has been retired as a selection instrument.** 73.7 % of SPEX's advantage came from giving the method a data-frame initialisation while `raw` stayed random; 16.4 % from EMA; 10 % from the ensemble + clip (the last two individually failing the rank guardrail). None of it transfers to a fine-tuned encoder. | `docs/records/CALIBRATION_RESULTS.md` §4; `results/csv/m6_ablation.csv` | Agent | Select nothing on `code/stability_lab.py` again; screen with `code/realtext_lab.py` and require sign agreement with the GPU slate |
| A22 | **The calibrated local test is validated but thin**: 4/5/5 classes, 900 train / 350 anchor / 120 query, 6 runs, one lr regime, TF-IDF+SVD features instead of a transformer. It reproduces the *ordering* (Spearman +0.969) and every delta's sign, not the absolute PIP. | `CALIBRATION_RESULTS.md` §3, §6 | Agent | Before quoting any single number from it, re-check against the GPU slate; treat 0.02-level differences as noise |
| A23 | **Two of the three corpora are substitutes** for the GPU run's (20-Newsgroups and `dair-ai/emotion` are unreachable from this sandbox). | `data/real_text/MANIFEST.json` | Agent | If the owner can supply those two files, re-run `realtext_lab.py` on the exact corpora and update §3 |
| A3 | **Superseded 2026-12-19 (see A21):** the CPU-proxy win is 74 % an initialisation artefact and does not transfer. Kept for the record: on the CPU proxy a candidate beats raw *and* the prior-art combination under the frozen eligibility rules and a fixed compute budget (holdout PIP 0.0603 vs 0.2424 / 0.0702). Still unproven on any real encoder. | `docs/records/M3_M4_RESULTS.md` §5–§6 | Agent | Repeat the curve on the GPU stage; do not call it a method until then |
| A3b | **No candidate method had beaten raw under a fair guardrailed comparison before this block | `archive/legacy/results/landmark_genetic_search_results.json` (archived) holdout: raw `.33264/.88730/.77039` best; all evolved candidates slightly worse | Agent | Do not claim a method; redesign the selection rule only with user approval |
| A4 | Novelty is unestablished and probably low at ingredient level | `docs/research/GAP_AND_NOVELTY.md` §3–§5; `docs/research/LITERATURE_REVIEW.md` §5 | Agent + user | Prior-art review with URLs before any novelty wording; no moat claimed from names |
| A5 | Kaggle portability of every current candidate is **unproven** — all five are post-processing proxies | protocol §"Literature and portability addendum" | Agent | Reformulate finalists as training-time mechanisms; validate on a small differentiable CPU sphere encoder first |
| A9 | **The best stability numbers are bought with effective rank.** The 6-head family reaches PIP 0.0519 on the holdout but drops the low-rank world's effective rank from 2.70 to 2.00, missing the 25 %-drop guardrail by 1.2 %. The fully compliant best is 0.0625 | `M5_CYCLE2_RESULTS.md` §2–§3 | Owner | Decide whether the rank allowance is right: 25 % is arbitrary and is now the binding constraint on the mechanism |
| A10 | **Cycle 1's final five were declared eligible on search seeds only**; the same genomes fail the holdout rank check (2.01 vs 2.03) | `M5_CYCLE2_RESULTS.md` §4 | Agent | Any future "eligible" claim must be checked on both seed sets before it is written down |
| A11 | **The method's gain does not hold on every data draw.** Replicated over 12 draws: 11/12 better, mean +20.2 %, worst −3.3 % (draw 71, where the data's own spectrum is flat). The loss is identical for r = 9/10/11, so it is the draw, not the knob | `PAPER.md` §7, `results/csv/m7_replication.csv` | Owner | Decide whether +20.2 % mean / 11-of-12 is enough to carry a methods paper, or whether a decay-conditioned exchange is required first |
| A12 | **The rank allowance (25 %) is arbitrary and the rule is noisy.** SPEX spends ~20 % rank; over 12 draws the *baseline itself* trips the rule twice and SPEX three times, because the threshold is computed against a random reference | `PAPER.md` §8, App. B | Owner | Replace the 0.75-of-raw rule with a reference that is not itself random (e.g. the data frame's own rank) before any encoder comparison |
| A13 | **A perfect PIP is reachable by destroying the representation.** Keeping the *least-supported* directions gives PIP = 0.0000 with class-NN 0.25. The primary metric alone would rank it first; only the quality guardrails stop it | `PAPER.md` §6 controls | Owner | If the primary metric is ever reported alone (abstracts, slides), it must carry the class-NN and rank numbers beside it |
| A14 | **The method loses in a heavy-tailed world.** G4 (Student-t df 3, never used by any search): SPEX −8.8 % vs the prior-art combination, and no variant in the family wins there. Precondition: the six-head ensemble must already beat the baseline on the target data | `PAPER.md` §8(b) | Owner | Before an encoder run, check the ensemble-vs-baseline precondition on real data; if it fails, do not apply the arithmetic |
| A15 | **Which rank rule to use.** The frozen `0.75 × raw` rule flags SPEX in G5 at 1.93 while the data's own rank there is 2.08 (raw sits at 3.74×). A data-referenced rule is seed-independent and every benchmarked method sits at 0.85–0.98 of it | `PAPER.md` §8.5 | Owner | Adopt the data-referenced rule for any encoder comparison, or run both and report both |
| A7 | **The winning mechanism is assembled from prior art** (seed ensembling + iterate averaging + data-determined init). Its contribution is the exchange-rate evidence under a compute budget, not a new ingredient | `M3_M4_RESULTS.md` §5 "prior-art honesty" | Agent + user | The Q1 claim needs either a genuinely new ingredient or a sharper empirical statement; decide which before M8 |
| A8 | **The proxy's winning mechanism may not transfer.** Six heads × one step wins where the initialisation dominates the solution; a converged encoder may see a flat or reversed curve | `M3_M4_RESULTS.md` §7 | Agent | This is the single most important thing the GPU stage must test; treat a negative as a real result |
| A6 | **The replay floor has never been measured where it is physical.** `W_exact = 0` and `W_across_paths ≈ 1e-8` are CPU numerics; the GPU/training floor (kernel nondeterminism, atomics, TF32/BF16) is unknown and is 2–6 orders larger | `logs/m1_gate_receipts.log` receipt 5; `docs/records/M1_M2_RESULTS.md` §4 | Agent | Measure `W` on the GPU stage before quoting any `R` there; every table prints `R` beside the floor that produced it |

## B. Repository / evidence-hygiene gaps

| ID | Gap | Detail | Owner | Next action |
|---|---|---|---|---|
| B1 | `spherical_landmark_round8.py` is missing | Only `archive/legacy/logs/spherical_round8.log` (archived) survives | User (if it exists) | Recover the script or mark round 8 as log-only evidence |
| B2 | `archive/legacy/logs/spherical_round4.log` (archived) is invalid | Wrong metric (Gram matrices treated as feature vectors); only `spherical_round4_v2.log` is valid | — | Never cite the invalid log; noted in `code/README.md` |
| B3 | Round 18 produced no log | Its two identical JSONs (`results/json/replay_a.json`, `replay_b.json`) are the record | — | Keep as is |
| B4 | The 64 MB dossiers are Git-ignored | `archive/dossier/` is workspace-only; SHA-256 recorded in `docs/records/REPLAY_AUDIT.md` | User | Say if they should be committed instead (repo would grow from ~15 MB to ~80 MB) |
| B5 | Bitwise replay is environment-pinned | Fresh rerun matched all metrics to 1e-15 but 6/10 output hashes differ across NumPy builds | — | Any bitwise claim must pin the exact wheel/LAPACK build |

## C. Rule-conflict items that needed a decision (recorded, not hidden)

| ID | Conflict | Resolution taken | Where recorded |
|---|---|---|---|
| C1 | `prompts/03_research/EXPERIMENT_CODE_MASTER_RULES.md` §5.1 says *do not* save result files (stdout is the record, files only for resume cache), while the archived project practice saved `*.log`, `*.json`, `*.csv` | Historical artifacts stay untouched (they are the record of past runs). **New** Kaggle experiment code follows the library rule: print everything, keep only a resume cache | `MAP.md` §11 (precedence), this file |
| C2 | `docs/protocol/PROTOCOL.md` §8 fixes 10 candidates / top-5 / 5 generations; `docs/playbooks/ITERATIVE_CANDIDATE_SEARCH_PLAYBOOK.md` leaves population size and *k* open | Project file governs the numbers; the generic playbook governs validity, reporting sections, offspring mix and stopping rules | `MAP.md` §7 |
| C3 | Legacy dossier framing (trained capacity / temperature / clustering) vs current stability aim | Legacy = background only; one replay pair is the only directly relevant datum | `README.md` §1, `MAP.md` §2 |

## D. Records the research law asks for and this repo does not yet have

Mandatory three are now created (`docs/records/AUDIT_AND_TODO.md`, `IMPLEMENTATION_LOG.md`,
`CHANGELOG.md`). Still recommended, still missing — each is a real gap, not a formality:

- [ ] `PROJECT_BRIEF.md` — one-page problem brief (scope, users, success criteria).
- [ ] `RESEARCH_QUESTION_AND_CLAIM_LEDGER.md` — every claim with status, artifact, limit, upgrade path.
- [x] `RELATED_WORK_SOURCE_LEDGER.md` → `docs/research/SOURCE_LEDGER.md` (30 entries, URL/DOI, access
      date 2026-12-19, maturity tag P/S/U, exact use). Companion files: `LITERATURE_REVIEW.md`,
      `BASELINE_CATALOGUE.md`, `BENCHMARKS_AND_METRICS.md`, `GAP_AND_NOVELTY.md`.
- [ ] `DATASET_AND_SPLIT_MANIFEST.md` — blocked on A1 (no dataset/checkpoint pinned yet). The
      candidate datasets and their sizes are recorded in `docs/research/BENCHMARKS_AND_METRICS.md` §2.
- [ ] `EXPERIMENT_REGISTRY.md` — can be seeded from `code/README.md` + `results/` once runs are real.
- [ ] `REPRODUCIBILITY_MANIFEST.md` — the required field list is drafted in
      `docs/research/BENCHMARKS_AND_METRICS.md` §7; it can only be *filled* after A1.
- [ ] `PROJECT_BRIEF.md` — still missing; the short plain-language brief exists in `README.md` §1–§2.

### D1b. Repository state after the cleanup (2026-12-19)

- [x] Superseded programme archived with a manifest; live tree contains only the current direction.
- [x] One protocol instead of three; one history file instead of ten; records in `docs/records/`.
- [x] **M1 done (2026-12-19):** the two tests exist in `code/m1_two_tests.py`, the archived regression
      reproduces with zero delta, the collapse control is flagged ineligible, and the harness is
      deterministic across processes. Gate observed passing; receipts in `logs/m1_gate_receipts.log`.
- [x] **M2 done (2026-12-19):** plain baselines measured, `R` written down against **both** floors
      (`W_exact = 0` → undefined; `W_across_paths ≈ 1e-8` → `R ≈ 5e6`), saved to `results/json|csv`.
- [x] **`R` is now in a code path**, with a run-level bootstrap and the floor printed in the same row.
- [x] **Standardised variant implemented** (S32). Result: it *raises* dispersion in all three synthetic
      families — recorded as a finding, not a fix (`M1_M2_RESULTS.md` §2).
- [~] **Milestone tracker discipline:** applied for the first time this block (opened at the start,
      updated at the end). Standing rule; keep doing it.
- [x] **M3 active 2026-12-19:** 20-row baseline slate measured and saved; gauge controls (Procrustes,
      neuron sort) reproduce raw exactly, and the "train longer" and "remove the randomness" rows are
      both worse than the campaign's best.
- [x] **M4–M6 active 2026-12-19:** 10 atomic methods, ten generations, ablation, refinement. Final five
      on holdout: 0.0603–0.0612 PIP vs 0.2424 raw. Two structural failures recorded: the GA stalled for
      eight generations, and the final five collapse to three genotypes.
- [ ] **New (M5):** the breeding operators produce too many degenerate offspring (dropout-mask-style
      nudges push `ema` to 1.28 or destroy the frame init). A repair rule that bounds numeric knobs to
      their valid ranges is needed before cycle 2. **Owner's call whether to spend a block on it.**
- [ ] **New (M1/M2):** discrete neighbour metrics (overlap, Jaccard) saturate at the floor on
      CPU — they cannot distinguish "stable" from "stable to within 1e-8". Do not use them as the primary
      ruler; `PIP` carries the resolution. Revisit if the GPU floor turns out to be large enough to move
      top-k sets.

### D2. Gaps introduced or sharpened by the literature pass (2026-12-19)

- [ ] **No full texts were read.** All 30 sources were read at abstract + key-results level through
      search. Before any citation enters a paper, the PDF must be read and the quoted number checked
      against it. Ledger rows marked **U** (S19 Ethayarajh, S21 CSLS, S28 SciFact) must not be cited
      at all until verified.
- [~] **Citation-graph follow-up — partially done.** Additional top-tier search found **S35 REZE
      (ACL 2026 Long)** and **S34 (ICLR 2026 workshop, SAE seed dependence)**; neither reports cross-seed
      *geometry* for text encoders, so the gap survives. Still not enumerated: papers citing S26 and S35.
      Highest-value remaining search.
- [ ] **Two new sources are unverified (U):** S38 Kernel-Whitening and S39 Zipfian Whitening are known
      only through citations inside S35 and secondary summaries. Verify or drop before use.
- [ ] **S35 REZE was read at abstract/introduction level only (P–).** Its method and numbers must be
      read in full before it appears as a comparator row in a results table.
- [ ] **Venue-tier claims need a check.** "IEEE Access is borderline Q1/JCR-Q2" is a general
      characterisation, not verified against the current JCR/Scopus lists for the relevant category.
      Confirm before making any venue-tier statement in the paper.
- [ ] **Framing is now normative — propagate it.** `docs/research/PROBLEM_FRAMING.md` (2026-12-19)
      replaces the informal framing; the protocol's §1 question should be read through it. The stability
      ratio **R = S / W** is not yet in the frozen protocol; adding it is a protocol change and needs the
      owner's word.
- [ ] **One wording conflict to settle with the owner.** `MAP.md` §10 says "do not reinterpret the aim
      as … cross-seed robustness", while the protocol §1 and the five arms A–E test exactly cross-seed
      variation. Current reading: §10 forbids the *legacy* meaning (robustness of clustering quality
      across seeds), not the protocol's geometry question. Owner should confirm or correct the wording.

## E. Scope notes (deliberately out of scope here)

- `prompts/01_engineering/`, `02_design/`, `05_business_and_study/`, and the Cyrkil `DESIGN_SYSTEM.md`
  are unrelated to this research project. They are kept because the user supplied the library as a
  whole, and are not applied unless a task needs them.
- `prompts/08_personal/` (Ahmed's profile, Q1 paper prompt) applies only when explicitly requested.
