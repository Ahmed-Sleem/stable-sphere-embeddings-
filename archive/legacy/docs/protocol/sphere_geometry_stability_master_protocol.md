# Sphere-embedding stability project — single source of truth
**Version/date:** 2026-12-19 (Africa/Cairo). **Status:** fixed protocol draft; actual encoder confirmation is BLOCKED until encoder/training code and a runnable pinned setup are available in this workspace.

> Read this entire file and `landmark_algorithm_history.md` before every genetic-search work block. This file supersedes scattered stability-test notes for future experimental choices. Keep historical outcomes unchanged; append new evidence here and to the history. User notes apply to new candidates, not as permission to stop ordinary genetic cycles. Do not run a genetic cycle unless asked to resume.

## 1. Actual research question
On the **same ordered dataset, same model/configuration, and same training budget**, do independently launched normal sphere-embedding runs produce materially different embedding geometry? If so, can a method reduce that run-to-run geometry variation without damaging semantic/retrieval quality, neighborhood structure, or useful spherical geometry?

The object under test is the embedding generator and generated document vectors—not clustering frozen vectors and not post-processing a fixed embedding matrix alone. Compare pairwise cosine/Gram relations and neighborhoods; coordinate-wise vector difference is secondary because rotations can change coordinates while preserving the sphere geometry.

### Claims that are currently unresolved
- The user's observation that ordinary embeddings vary across nominally identical runs is a **hypothesis to verify**, not an established result in this workspace.
- Existing handoff evidence reports one SciFact same-seed encoder replay over 512 anchors (Gram correlation 0.99999934; max absolute Gram difference ~2.45e-4). That single pair suggests near-replay for that one configuration, but cannot establish general stability or refute variation when run seeds/default randomness differ.
- No actual encoder run was performed by the landmark/genetic scripts. Those were synthetic post-processing proxies. They cannot verify the generator-level problem.

## 2. Freeze the challenge before comparing methods
Use one immutable challenge manifest shared by every baseline and candidate:
1. One real text dataset and exact version; ordered train/validation/test document IDs and checksums. No resampling between methods.
2. One existing sphere-producing encoder/model and pinned checkpoint/revision; exact tokenizer, preprocessing, truncation, pooling, normalization, and embedding dimension.
3. Exact training settings: loss, batch construction, optimizer/scheduler, epochs/steps, augmentations, dropout, data-loader worker/order behavior, precision, initialization policy, and all hyperparameters.
4. Pin code commit, dependency versions, hardware/device, deterministic-kernel settings, and environment variables. Document limitations; do not promise bitwise portability across platforms.
5. Save each run's ordered output matrix, document IDs, data/config/code/model hashes, every RNG seed, runtime/hardware, training logs, and output SHA-256.
6. If model initialization is itself part of ordinary stochastic variation, independently initialize for the variable-seed arm. For same-seed replay arm, reset to identical initial state and all random streams.
7. Use the identical compute/training budget for each candidate and its comparator. Candidate-side reference/anchor data must use train-only or validation-only data as designated; never use test labels or test geometry to tune.

**Blocked prerequisite:** no actual sphere generator/training implementation is present among current workspace files. The handoff points to `research_journey/paper_work/33_FINAL_KAGGLE_TAU_SPHERE_STABILITY.py` and associated project files, but those paths are absent in this workspace. Do not replace this prerequisite with a synthetic projection and call it validation. Ask the user to provide/attach the actual code, checkpoint/setup, or a runnable archive before real encoder testing.

## 3. Fixed baseline arms — do not pool these conditions
A. **Ordinary independent-run baseline (primary phenomenon test):** same dataset/configuration, fresh training runs with distinct run seeds. Minimum screening set: 5 seeds; if expensive, first do 3-seed pilot and profile, then decide before expanding. Report all pairwise run comparisons. This tests the user's claim about normal runs.
B. **Ordinary fixed-seed replay baseline:** same explicit seed and deterministic settings, at least 3 independent fresh processes from the same initialization/checkpoint. This determines if conventional seeded training already reproduces. Also run 2 same-process repetitions only as a diagnostic, not a replacement.
C. **Ordinary fixed-seed, nondeterministic-kernel diagnostic (optional):** same seed but leave normal nondeterministic kernels enabled; separates RNG seeding from backend nondeterminism.
D. **Candidate independent-seed arm:** same candidate with the same seed list as A, paired by seed/config/split.
E. **Candidate fixed-seed replay arm:** same candidate and exact seed as B, independent fresh processes.

Keep dataset/split seed fixed in the primary block. Later change dataset split/seed as a separate robustness block; do not mix that variation into the same-data stability estimate.

### What “baseline stability” means
- Same data + same config + different run seed: run-to-run variability under usual stochastic training.
- Same data + same config + same seed + fresh process: reproducibility/replay.
- Same input embedding matrix + deterministic post-processor replay: post-processing determinism only, **not generator stability**.
Never describe one measure as another. A standard baseline can be unstable across distinct seeds and stable under exact seeded replay at the same time.

## 4. Fixed metrics and quality guardrails
Compute on the **same ordered held-out documents** for every run; exclude self-neighbors consistently.

### Primary geometry stability (pairwise across runs)
- Relative Frobenius/ PIP error between cosine Gram matrices: `||G_i-G_j||_F / ||G_ref||_F` (lower is more stable).
- Spearman correlation of upper-triangle Gram entries (higher).
- Top-k neighbor Jaccard/overlap, k=10 and 50 (higher).
- Report every run pair plus mean/median, SD, and bootstrap interval resampling at the run level. Do not treat all document pairs as independent samples.

### Coordinate/replay diagnostics
- Exact embedding array hash, max absolute vector difference, row ordering, and finite/unit-norm checks.
- Procrustes-aligned coordinate error may be diagnostic only; Gram/neighborhood metrics decide geometric stability.

### Meaning/quality protection
- Fixed held-out retrieval task and metrics already appropriate to the project (e.g., Recall@k/nDCG@10) with labels/qrels never used in training/tuning.
- Geometry-to-reference fidelity, neighborhood label purity only where meaningful, effective rank/variance spectrum, collapse and hubness checks.
- Runtime, memory, training steps, and extra data/model cost.
- Pre-register a noninferiority margin for retrieval (suggestion: 1% relative, subject to user/project scale before first actual run) and a minimum stability effect. A method is eligible only if it improves the primary run-to-run geometry endpoint with uncertainty support and does not violate retrieval, collapse, norm, or cost guardrails. Lower PIP alone never wins.
- Same-seed replay pass is reported separately and does not establish cross-seed stability benefit.

## 5. First actual experiment sequence
1. Intake actual generator, data, config, environment, prior run manifests; verify documents/order and embeddings. No candidate modifications yet.
2. Run baseline A (distinct seeds) and B (same seed fresh-process repeats) with 3 runs first; compute metrics and verify pipeline. If baseline A has negligible variance, investigate why user's prior runs differed (hidden preprocessing/order/checkpoint/device/settings) before inventing stabilization methods.
3. If A confirms material geometry variance, expand baseline and candidate evaluation to the fixed seed list with matched compute.
4. Run candidates on the exact same challenge, paired seed list. Use a development/validation split to tune candidate strengths, then one untouched test set for confirmation.
5. Freeze test data/results before candidate selection. Keep detailed table of all methods and failures; do not reuse the test set for another search cycle.
6. Only then run genetic search: 10 total (eligible candidates plus fixed baseline controls), test all matched; retain top five active candidate methods, discard other five from active pool; create five documented offspring; repeat for five generations. Baselines always remain controls and are ranked by evidence. If the required 10 methods cannot all be implemented fairly, stop and resolve, do not pad with duplicate configs.
7. Never force a winner. If no candidate beats baseline with quality preserved, report that and keep baseline as recommendation.

## 6. Historical method audit and same-challenge status
The audit must include every identifiable method from `landmark_algorithm_history.md`, `seeded_spherical_stability_research.md`, `landmark_15_method_results.md`, `seed_stability_cpu_screen.py`/memo, and the prior genetic search. Freeze a method registry with method ID, family, train-time vs post-processing status, source file, configuration, reason for include/exclude, and matched-test status. Do not discard a historical method without recording why.

### Generator-level candidates (relevant to the user's stated problem)
- A/B: full deterministic seed/RNG wrapper and common-random-stream/shared initialization. These are baseline/engineering controls, not novelty claims.
- C: frozen reference-geometry tether during encoder training.
- D: anchor-neighborhood preservation during training.
- E: two-view geometry consistency.
- F: spectrum/rank stabilizer.
- G: ensemble geometry teacher.
- H: checkpoint/EMA averaging.
- I: validation-driven geometry-stability controller.
- Landmark-tether family screened in the CPU proxy: FCLT, LBLE, MSLT, PER, UALT and 10 landmark variants. These only become generator candidates if implemented as training-time losses/constraints; fixed-matrix transforms are not equivalent.
- Geometry-aware round 14/19 guarded pivot methods, prior genetic search variants, raw/random/central/FPS/pivot/Nyström, spectral powers, LBO/multiscale, consensus, Procrustes, Gaussian/sparse projection, RBF landmark features, and fixed-vector clustering must be preserved in audit. Most are post-processing/control or wrong-target and are not eligible as direct generator candidates without a principled training-time formulation.

### Previously recorded same synthetic challenge screen (not real encoder evidence)
`/home/user/landmark_15_method_screen.py` compared 15 output-space transformations on one fixed 144-point synthetic challenge and eight randomized mock embedding outputs. The published result artifact is `/home/user/landmark_15_method_results.md`. It is same-challenge within that script, but toy geometry has a known reference by construction and does not include neural training or realistic retrieval. Candidate table's PIP etc. are synthetic exploratory scores only. The other old screens used different synthetic challenges/configurations, so their raw scores cannot be pooled/ranked against this one.

### Provisional five screen candidates to carry forward (NOT selected genetic winners)
These are the existing exploratory shortlist in `landmark_15_method_results.md`; they are candidates to re-implement/compare in the real encoder challenge, not validated winners:
1. FCLT / farthest-coverage landmark tether.
2. LBLE / leave-block-out landmark ensemble.
3. MSLT / multi-scale landmark tether.
4. PER / perturbation-ensemble reference.
5. UALT / uncertainty-adaptive landmark tether.
The synthetic screen reported respectively PIP errors .338, .349, .500, .661, .442; Gram rho .969, .959, .914, .837, .951; neighbor overlap .781, .771, .672, .569, .758; class-NN precision .353, .348, .356, .366, .331. Toy reference class-NN was .364. This is a balanced exploratory shortlist, not a reliable Pareto or real-world ranking; PER's higher class-NN does not cancel its poorer stability. The task baseline in that screen had PIP 1.622/rho .289/overlap .171, but this arose from eight random linear-map outputs, **not measured variability of the user's normal embedding generator**.

## 7. Genetic-search operating rules
- Each block: five generations; every generation tests 10 distinct configurations, retain the top five candidate methods, discard the other five from the active set, produce exactly five offspring from retained candidates, then evaluate 10. Archive every method, result, elimination, mutation, rationale, code hash, and baseline.
- Before each block, reread this file and `landmark_algorithm_history.md` (and inspect the actual code/results relevant to the methods). Notes on new methods do not replace/interrupt normal cycles unless user says stop.
- Fitness requires meaningful paired stability improvement against the ordinary independent-run baseline **and** quality/meaning/cost eligibility. Same-seed replay alone gets no stability-improvement credit. Explicitly prevent raw fallback/no-op from gaining a high rank just from safety coverage; mark it as no change and rank baselines on their actual results.
- Add a documented novelty/prior-art score to every candidate at intake and every generation. At each cull, remove the least-unique/most prior-art-overlapping method from the active pool even if its proxy performance is high; performance only ranks the remaining novelty-eligible candidates. Keep the removed method/results in archive. Do not equate a new name or parameter mix with novelty.
- Candidate methods must be explicitly labeled as (a) post-processing-only or (b) integrated into the sphere model/training objective. Only model-integrated methods can advance toward the actual target. Post-processing proxies can screen ideas, but are not presumed to transfer seamlessly to Kaggle; any integrated implementation must be coded and tested against the same actual model baseline.
- Include omitted prior candidates if relevant; notably Round 14/19 guarded pipelines were not represented exactly in previous GA. Deduplicate equivalent methods; don't allow genotype aliases to fill slots.
- Baselines are always evaluated and displayed at their actual rank; active top-five candidates plus required baseline controls in the report. Include a separate stability column and distinguish generator repeatability from post-processing replay.

## 8. Audit log of earlier screens and failures (preserve, don't pool)
- Rounds 1–20 and genetic search: documented in `/home/user/landmark_algorithm_history.md`; synthetic post-processing only. Genetic strict-gate survivors mostly fell back to raw/p=1 and did not beat raw on their holdout. Round 14/19 had mixture gains with vMF/outlier risks. Custom FPS×pivot hybrid did not beat pure pivot clearly. Consensus can win by construction; reject as a fair single-run solution.
- Seeded-generator CPU screen, detailed in `/home/user/seeded_spherical_stability_research.md`: random/sparse projections exact-replayed but distorted geometry at low dimensions; landmark RBF collapsed; orthogonal Givens frame changed coordinates while preserving Gram exactly, which is a control not semantic improvement. It is TF-IDF / synthetic transform evidence, not an encoder.
- Existing project handoff `uploads/SEEDED_SPHERE_EMBEDDINGS_AGENT_HANDOFF.md`: one historical SciFact same-seed near-replay; prior clustering experiments are wrong endpoint. Actual referenced project encoder code is absent from current workspace.
- Landmark 15-method CPU screen: FCLT/LBLE etc. are provisional only; toy test needs multiple held-out challenge conditions and then actual encoder validation.

## 9. Required report table (every progress response)
Ranked on actual matched evidence; baselines can be above candidates. Include columns:
| Rank | Method (candidate/baseline) | Simple procedure | Same-data independent-run stability | Exact same-seed replay | Quality/meaning guardrails | Evidence scope |
Use `not measured` rather than inventing values. Mark proxy studies as synthetic and clearly separate candidate ranking from genetic active pool. Provide baseline rows raw and random/central (plus ordinary fixed-seed arm) at measured positions.

## 10. Current status and immediate blocker
- No raw encoder stability test has been run in current workspace. The underlying generator, checkpoint, and output matrices are absent; `/home/user/research_journey` and referenced `paper_work` paths do not exist here.
- Audited the supplied consolidated dossier for raw-baseline evidence: it reports one same-seed replay pair for a proposed-method arm (SciFact, seed 13, 512 anchors; Gram rho 0.9999993396923914, max absolute Gram difference 0.00024455785751342773) but explicitly lacks a matching repeated-run ordinary raw baseline. The 57-job cross-seed clustering/ARI results and frozen-vector clustering pilot are not raw embedding-geometry repeatability tests. They cannot tell us what raw baseline instability is to beat.
- Re-ran `/home/user/landmark_15_method_screen.py` unchanged as an audit check; output saved to `/home/user/sphere_stability_proxy_audit.log`. All 15 synthetic proxy methods and controls were compared on the script's same single toy challenge. This is not an actual encoder test and does not cover every historical idea on one unified challenge.
- Next required user-provided input: actual generator/training code and minimal runnable data/model/config or the referenced research_journey archive. Once available, run baseline phenomenon-verification pilot first; do not begin method genetic cycles before that is established and a fixed matched challenge is operational.
- Do not modify old manuscript/results. New outputs go in distinct files and are recorded here.


## Fresh local raw baseline + method audit + GA cycle block (2026-12-19)
This was executed locally on CPU, per user request, with no actual neural encoder. Runner `/home/user/sphere_stability_cpu_genetic.py`; complete stdout `/home/user/sphere_stability_cpu_genetic.log`; machine-readable records `/home/user/sphere_stability_cpu_genetic_results.json`.

### Fixed challenge
Re-used the small fixed challenge in `landmark_15_method_screen.py`: 144 synthetic points, 20-D input, 12-D mock embeddings, 4 synthetic classes, 8 independent random-map/noise mock runs; fixed data-generation RNG seed 31 and per-run RNG seeds 100–107. All methods were evaluated on the same point identities, input data, mock runs, metrics, and reference. Metrics: cross-run pairwise Gram PIP, Gram Spearman rho, top-10 neighbor Jaccard, fidelity to known synthetic input Gram, class-neighbor precision. This directly tests an intentionally stochastic toy embedding generator; it is not a neural encoder and cannot verify the real raw generator.

Raw baseline over independent mock-run seeds: PIP 1.62159, rho .28943, Jaccard@10 .17098, clean-reference error 1.16586, class NN .31016. Reconstructing raw seed 100 on the same X/config/seed gave exact array equality (max abs diff 0; SHA-256 `098ac91487e7457529bac6f4451b3af410964ca4db69dcd3bdfbf88a01dc05ab`). This means this toy raw is unstable across deliberately different seeds yet exactly reproducible under a fixed seed. That is the distinction the real baseline must test.

### Re-screen of all 15 implemented historical fixed-matrix ideas
All 15 methods in `/home/user/landmark_15_method_screen.py` were freshly run on this same fixed challenge in the unified runner. All metrics are in JSON/log. For screening, eligibility used preregistered *toy-only* thresholds: ≥5% PIP improvement, rho and Jaccard drops no more than .01, clean fidelity worsening no more than .05, class NN drop no more than .03. The provisional top 5 by multi-metric utility were:
1. L9 leave-block-out anchor ensemble: PIP .34903; rho .95934; J@10 .77093; ref err .76837; class NN .34748.
2. L5 perturbation-uncertain landmarks: .33759; .96794; .77443; .91806; .33993.
3. L3 farthest-coverage landmarks: .33747; .96917; .78085; .93339; .35269.
4. L4 perturbation-stable landmarks: .33819; .96829; .77986; .96220; .34288.
5. L2 seeded-random landmarks: .33820; .96904; .78259; .98063; .34297.
Raw values above. The ranking prioritizes stability with quality guardrails; these are selected only from this one toy challenge. Note uncertainty-selected landmarks were not uniquely good; top-five margins are not inferential.

Excluded from the top five: L1 fixed-uniform landmarks (very close to L2, lower class precision); L6 multiscale (lower PIP but worse neighborhoods); L7 uncertainty-adaptive (worse PIP and class NN); L8 pair-reliability weighting, L10 capped trust region, N1 local rank skeleton, N2 shared PCA, N3 full-Gram tether, N4 perturbation ensemble, N5 Procrustes. Full exact metrics are stored in results. Procrustes correctly did not change Gram metrics. Old all-run consensus was not eligible as a single-run method; it collapses run outputs by construction.

### Five genetic generations
Used initial 10 configurations: the screen top five, each at alpha=.55 and alpha=.85. Retained top five and generated five offspring per generation, only by recombining/mutating genes of surviving families; no eliminated method family re-entered. Each generation evaluated 10 candidates against the same fixed mock runs and raw baseline. Complete parent configurations/scores are preserved in result JSON.
Final generation top-five configs and metrics (same order as above metrics):
1. Farthest coverage + perturbation-stable landmark blend, alpha=.99: PIP .39518, rho .95096, J@10 .73844, reference error .80240, class NN .36102.
2. Leave-block-out + uncertainty-landmark blend, alpha=.98: .41407, .94433, .72083, .75889, .35625.
3. Same L9+L5 pair, alpha=.97: .42926, .94007, .71019, .75847, .35694.
4. Farthest + perturbation-stable, alpha=.95: .45608, .93415, .70337, .79905, .35981.
5. L9+L5, alpha=.94: .47629, .92595, .68150, .75795, .35477.
All pass the toy eligibility thresholds; none should be considered a real model winner. G5 offspring tended toward high alpha, showing increasing tether strength reduces toy run variability. That may reflect the planted common reference, and must be checked on held-out synthetic conditions and actual training.

### Historical audit limitation
This common challenge covers the 15 method functions implemented in the landmark stability screen. It does **not** truthfully retest every old item in rounds 1–20, all round 14/19 pipelines, the previous genetic config family, or training-time methods (reference-geometry loss, anchor-neighborhood loss, two-view consistency, spectrum regularization, EMA, etc.) because those are distinct training implementations and no encoder is present. Their statuses and reasons are recorded in the main protocol/history; do not claim a universal all-history bake-off. To add the training-time candidates later, local CPU code needs a small trainable toy encoder implementing each loss under the same fixed benchmark, then the finalists move to Kaggle.

### Correct interpretation
The local experiment **does** demonstrate a toy target analogous to the user's concern: raw output geometry varies across independent random seeds on the same synthetic data, while the same seed reproduces exactly. It does not establish that the user's normal sphere encoder has the same level/type of instability. The result's broad improvements are synthetic and partly depend on a fixed reference derived from the challenge, so they are optimistically biased. Do not apply the toy ranking directly to production or call the candidates stable without qualification.

## Repository reorganisation and replay re-check (2026-12-19)
Housekeeping and verification only; no rule, threshold, method or historical number was changed.

- The upload was unpacked (including one nested `.md.zip`) and the zips deleted; files were reorganised into `docs/`, `code/`, `logs/`, `results/` and `archive/dossier/`. `project_files/` no longer exists. Full receipt: `docs/audits/2026-12-19_repo_reorg_and_replay_audit.md`.
- `landmark_15_method_screen.py` re-run in a new environment (NumPy 2.4.6 / SciPy 1.17.1 vs archived 2.3.5 / 1.17.0) reproduced `sphere_stability_proxy_audit.log` character-for-character, including the raw toy baseline (PIP 1.6215926835684429, rho 0.2894328536836247, J@10 0.1709821428571429).
- `sphere_stability_cpu_genetic.py` re-run reproduced every metric to <=1e-15, the same eligibility/utility ranking and the same G5 survivors, but 6 of 10 per-config `output_sha256` values differ. The archived same-process `exact_array_match` claims are unaffected; the new datum is that **geometry reproduces across library builds while bitwise hashes do not**. Future bitwise claims must pin the exact wheel/LAPACK build, as section 2 already requires.
- The active top five, the baselines' ranks and all archived logs/results are unchanged. `code/` is intentionally flat because the round scripts import each other by bare module name; `code/run_local.sh` runs them despite their hard-coded `/home/user` paths.
