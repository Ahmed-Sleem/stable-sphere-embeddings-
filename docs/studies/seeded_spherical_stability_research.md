# Seeded spherical embedding stability — research and CPU screen

**Prepared:** 2026-12-19 (Africa/Cairo). This is an idea-screening memo, not a paper claim or a frozen experiment protocol.

## The idea, stated carefully

For each document, the encoder produces a unit vector on a sphere. We want to know whether retraining the same ordinary method on the same documents/settings changes the *relationships* among those vectors, and whether a proposed method reduces that change.

“Different-looking globes” is not enough: coordinate axes may rotate while every cosine and neighbor stays unchanged. Primary comparison should therefore use the same ordered held-out documents and compare cosine Gram matrices `G = Z Zᵀ`, pairwise geometry rank correlation, and top-k neighbor overlap. Coordinate hashes/raw vector error are secondary. Also measure retrieval utility so the method cannot “win” by making all embeddings alike or uninformative.

### Three baseline conditions are essential

1. **Ordinary, independent seeds:** estimates normal run-to-run variation.
2. **Ordinary, same seed, deterministic settings, fresh processes:** tests whether a conventional encoder already replays.
3. **Proposed method, same seed/settings, fresh processes:** tests the user's exact replay goal.

A fixed seed is a replay control, not a unique algorithm. If condition 2 already reproduces the geometry, condition 3 cannot claim a special advantage merely for doing the same thing. To justify a new method, it should also improve geometry agreement across independent seeds, or deliver a distinct useful guarantee/quality trade-off. PyTorch explicitly cautions that reproducibility is scoped to the same environment and may not hold across releases/platforms; deterministic operations can also be slower [1].

## What the supplied project history can legitimately contribute

- **Directly relevant baseline evidence:** the handoff records one SciFact same-seed encoder replay over 512 anchors: Gram correlation `0.9999993396923914`, maximum absolute Gram difference about `2.45e-4`. This is a useful prior, but only one pair/config/runtime—not a comparative or multi-seed result. Source: `uploads/SEEDED_SPHERE_EMBEDDINGS_AGENT_HANDOFF.md`.
- **Relevant cautions, not proof:** the previous 57-job project includes different-seed clustering/ARI comparisons; the more recent seedx pilot clusters frozen vectors and is partial/wrong-target for embedding generation. Do not present these as encoder-stability evidence.
- **Potential engineering reuse:** existing contrastive encoder/data pipeline, SciFact/NFCorpus/20 Newsgroups familiarity, normalized-cosine evaluation, and seeded DA/spherical-k-means code can help form controls or downstream checks. Their results cannot be pooled with the new repeatability study unless inputs/protocols match.
- **Potential paper context:** project evidence about training temperature, contrastive losses, and retrieval capacity can be cited as background or as utility checks, but it does not establish the new stability outcome. Preserve old paper/results unchanged.

The project's own handoff correctly separates dataset seed from method seed and says ordinary fixed-seed methods can replay too. It recommends a matched fixed-seed baseline and independent-seed baseline. That is the right starting point.

## Literature scan: what looks open, and what does not

- Sentence-embedding seed variance and rank regularization are already studied. Jung et al. report rank-reduction regularization and changes in downstream-score variability across seeds; their endpoint is mainly performance/rank, not the exact row-matched Gram geometry contract here [2]. Therefore a bare “rank regularizer makes embeddings stable” claim is unsafe.
- Relational representation distillation already aligns teacher/student similarity distributions using KL-style losses [3]. A generic pairwise/relational consistency penalty is not new by itself.
- Representation similarity measures such as CKA/Procrustes and geometric-stability measures are active topics. A 2026 preprint introduces Shesha for within-representation feature-split robustness; it is not the same as comparing full embedding geometry across fresh training runs, but it is close enough that metric novelty needs care [4].
- Thus the plausible contribution is **not** “we use a seed,” “we use a temperature,” “we use pairwise similarities,” or “we use a rank penalty.” A potentially defensible niche would be a lightweight, training-time, seed-conditioned mechanism with a clear guarantee/algorithmic property, shown to improve *fresh-process replay or cross-seed geometry* against conventional fixed-seed and stochastic baselines, while retaining retrieval quality. No novelty claim is established by this initial search.

## Candidate ideas (qualitative assessment)

Scores are screening judgments, not probabilities: `Potential` means worth a test, `Novelty risk` means likelihood that the broad ingredient is established.

| # | Idea and simple explanation | How it uses old work | Novelty risk / potential |
|---|---|---|---|
| A | **Deterministic replay wrapper.** Seed every RNG, fix data order, use deterministic kernels, record the full manifest. Same recipe should replay within one pinned software/hardware stack. | Uses the existing encoder and its near-identical SciFact replay as a baseline; easiest way to verify whether the claimed problem exists. | Novelty: **very low** (standard reproducibility engineering). Potential: **high as a control**, not as the main new method. |
| B | **Shared initialization + common random stream.** All runs use the same initial model and identical batch/dropout randomness, then compare. Could reduce variance from differing starts. | Directly tests the current same-seed encoder pipeline; paired initialization already appears in the project's TREP-1 controls (synthetic task, not this encoder claim). | Novelty: **low**. Potential: **medium control**; may only make runs identical because randomness was intentionally held fixed. |
| C | **Reference-geometry tether (best research candidate to test).** A frozen, small reference encoder or fixed initial encoder produces cosine relations for training anchors. During fine-tuning, penalize the new encoder for changing those relations, alongside the normal retrieval loss. It gives every run a common geometric target. | Reuses the project's contrastive training and normalized-sphere setup; old same-seed run is a baseline. Old clustering/DA results are not proof. | Novelty: **high risk** because relational distillation is established [3]. Potential: **medium-high** if a lightweight, carefully chosen tether uniquely improves geometry without harming retrieval. |
| D | **Anchor-neighborhood preservation.** Choose a small fixed anchor bank; for each document, preserve its ranked/soft neighbors among anchors. This is cheaper than all-pairs Gram matching and less sensitive to coordinates. | Can reuse existing datasets and cosine geometry; lends itself to small text batches on T4. | Novelty: **medium-high risk** (relational distillation/anchor methods exist). Potential: **medium-high**, computationally practical; must beat a full relational-loss control. |
| E | **Two-view geometry consistency.** Two augmentations/dropout views of each training batch are encouraged to retain the same pairwise neighborhood geometry, not only pull each item’s two vectors together. | Builds on contrastive learning already used in the project and could be a small add-on. | Novelty: **high risk** (consistency regularization is broad prior art). Potential: **medium**, cheap and easy to ablate, but not specifically seed-locked unless the target is shared across runs. |
| F | **Spectral/rank-shape stabilizer.** Penalize selected variance/effective-rank changes or deviations from a reference spectrum so runs do not drift into very different active subspaces. | The project already discusses effective rank/participation ratio, and the supplied literature reports rank-reduction regularization in sentence embeddings [2]. | Novelty: **very high risk** as a broad idea; project K1–K3 also found PR-based predictors weak for retrieval. Potential: **low-medium**, useful ablation, not lead without new mechanism. |
| G | **Ensemble geometry teacher.** Train several cheap runs, average their row-matched Gram/neighborhood targets, then train one final encoder to match the consensus. | Could reuse multiple existing checkpoints only if they share data, model, IDs, and preprocessing; current old clustering outputs generally lack the required embedding artifacts. | Novelty: **high risk** (ensembles/consensus/distillation established). Potential: **medium** geometry target may be less noisy; compute/data bookkeeping is heavier and the target is run-set-dependent. |
| H | **Checkpoint averaging / EMA.** Average weights or embeddings over late checkpoints within one training run to reduce optimization noise. | Easy to bolt onto the existing training loop; compare against the exact same checkpoint budget. | Novelty: **very high risk** (standard technique). Potential: **medium engineering**, but may not reduce independent-run geometry differences and must not exceed the baseline compute budget. |
| I | **Geometry-aware stability controller.** Measure a small held-out anchor Gram drift during training and adapt a penalty weight `λ` only when drift exceeds a predeclared tolerance; bound `λ` so retrieval loss cannot be overwhelmed. | Uses the project's seed/evaluation/manifest discipline and could build on C or D. | Novelty: **high risk** (adaptive regularization is established). Potential: **medium-high if** it improves stability/quality Pareto over fixed-λ; needs validation-only anchors and no test tuning. |

### Recommended shortlist

1. First establish A/B baselines; do not presume ordinary same-seed runs differ.
2. Screen C (reference geometry) and D (anchor-neighborhood tether) as the two most direct algorithm candidates.
3. Keep E as a light comparison; F/H are secondary ablations, not novelty headlines.
4. G/I only if the first screen indicates a benefit and the compute/data contract is clear.

## Tiny local CPU screen — what I actually ran

**Script:** `/home/user/seed_stability_cpu_screen.py`  
**Command:** `python seed_stability_cpu_screen.py` — exited 0.  
**Environment:** Python with NumPy 2.3.5 and SciPy 1.17.0; no PyTorch installed. Therefore this is a NumPy synthetic geometry simulation, **not** a neural encoder training run and **not** a direct test of optimization losses.

I generated 144 synthetic points, 20 input dimensions, 12 output dimensions, four known directional groups, and eight independently randomized linear maps plus small run noise. The common input geometry served as a toy reference. Metrics: mean pairwise Gram/PIP error across runs (lower is better), Gram-geometry rank correlation (higher), reference Gram error (lower), and same-label top-8 neighbor precision (higher). This deliberately tests the geometry-control mechanisms, not paper efficacy.

| Mechanism | Pairwise Gram error ↓ | Pairwise geometry ρ ↑ | Error to toy reference ↓ | Same-label top-8 precision ↑ |
|---|---:|---:|---:|---:|
| Independent ordinary runs | 1.622 | 0.289 | 1.166 | 0.314 |
| Same-seed exact replay control | **exactly same array** | n/a | n/a | n/a |
| Shared initialization, but run noise differs | 0.959 | 0.755 | 1.216 | 0.251 |
| Post-hoc Procrustes alignment | 1.622 | 0.289 | 1.166 | 0.314 |
| Reference Gram blend, α=.25 | 1.475 | 0.373 | 1.053 | 0.327 |
| Reference Gram blend, α=.50 | 1.185 | 0.543 | 0.851 | 0.352 |
| Reference Gram blend, α=.75 | 0.732 | 0.803 | 0.612 | 0.369 |
| Mean-Gram consensus (one shared output; uses all 8 runs) | 0 within consensus output by construction | n/a | 0.732 | 0.365 |
| Pure coordinate rotation control (same globe, 8 rotations) | 8.0e-16 | 1.000 | 1.118 | 0.324 |

For the rotation control, raw coordinate RMSE was about 0.406 despite essentially identical Gram geometry. This directly illustrates why vector coordinates/plots alone are not a valid “different globe” test.

**Interpretation:** In this toy, stronger pull toward the shared reference reduced run-to-run geometry error and improved the simple class-neighbor measure. That is expected from the construction and is not evidence the method works on language. Shared initialization helped somewhat but was not enough when each run had other noise. Procrustes alignment did not improve Gram geometry because it only rotates coordinates; it is a useful control against confusing coordinate changes with geometry changes. Consensus can produce a common output, but it requires many models and is not a single-run method. The toy does not show novelty, causal value, or behavior of a trained transformer. The data were synthetic and small; all values are a screen only.

## How to run a legitimate experiment

### Phase 1: establish the phenomenon (must come first)

- Pin one small public text dataset and exact ordered training/evaluation IDs; select a small training subset (for example, 1–3k texts) and one compact encoder already available/downloadable on Kaggle. Verify dataset/model access and licenses before finalizing.
- Freeze preprocessing/tokenizer/model revision, pooling/normalization, train/validation/test split, batch order policy, optimizer, training budget, and output document order.
- Arms: ordinary random-seed runs; ordinary fixed-seed deterministic fresh-process repeats; then the candidate method with same-seed repeats and independent-seed repeats. Minimum engineering pilot: 3 fresh processes per condition; serious result should plan 5+ seeds/repeats if runtime allows.
- Primary: pairwise cosine Gram/PIP error on the exact same ordered held-out texts; report every pair. Secondary: upper-triangle Spearman, top-10/20 neighbor overlap, vector/hash replay, held-out retrieval (e.g. nDCG@10/Recall@k), norm/finite checks, throughput/runtime.
- Never call a different-seed run the same input/output repeat unless the stochastic seed is the variable under study. Keep data sampling seed separate from method seed.

### Phase 2: method screen

Implement A/B/C/D/E with identical encoder updates and compute budgets. For C/D, reference anchors must come from train-only data or a public frozen base model; no held-out test information. Tune `λ` only on validation data, using a small predeclared set such as {0, 0.01, 0.05, 0.1}; report the full sweep, not only the winner. Add retrieval non-inferiority bound and collapse checks. The main comparison must be paired by data split and seed where possible.

### Phase 3: independent confirmation

Freeze one or at most two finalists. Run fresh seeds and an untouched evaluation set. Aggregate uncertainty by seed/run (not by millions of pair entries as if they were independent). A successful claim requires lower geometry error than both stochastic and fixed-seed ordinary baselines, while preserving retrieval within a preregistered acceptable margin. If only fixed-seed replay is demonstrated, report it as reproducible engineering, not a novel embedding algorithm.

## Kaggle T4 × 2 plan (for code stage, not implemented here)

- One independent complete training job per GPU; two workers, explicit device assignment, shared queue. Balance the queue by alternating paired jobs and log device/runtime. Never put both compared arms only on different GPUs; pair conditions on the same GPU type, and distribute seeds/arms symmetrically.
- Short jobs and compact encoders/data subset; load tokenizer/model once per worker, but fully reinitialize model/optimizer/RNG per run. Use immutable tokenized data and hash it. Do not split one training job across both GPUs.
- Follow the provided experiment rules: one self-contained Kaggle cell; current Kaggle limits researched before coding; config constants at top; seed Python/NumPy/Torch/CUDA/sampler/dropout; deterministic mode must error if unsupported; atomic per-job resume cache; all per-run results and aggregates printed; per-job try/except; smoke, budget-stop, and resume tests; no hidden dataset/model cache assumptions. User's research rules also say no experiment result files unless explicitly requested, while the project expects internal resume caches—resolve that policy in the actual code prompt before generation.
- Measure a single paired job on Kaggle first and estimate total time from observed runtime. Do not assume small dataset automatically means a short Transformer run; loading dominates when the model is small.

## Sources searched/read

1. PyTorch reproducibility documentation: same-environment scope, deterministic-algorithm controls, and slowdown caveat. [1](https://docs.pytorch.org/docs/2.16/notes/randomness.html)
2. Jung et al., *Unveiling Key Aspects of Fine-Tuning in Sentence Embeddings: A Representation Rank Analysis* (2024): rank reduction and reported seed-to-seed performance variation. [2](https://arxiv.org/html/2405.11297)
3. Giakoumoglou & Stathaki, *Relational Representation Distillation* (2024): teacher/student similarity-distribution alignment, making generic relational matching prior art. [3](https://arxiv.org/html/2407.12073v5)
4. Raju, *Geometric Stability: The Missing Axis of Representations* (2026 preprint): feature-split geometry stability differs from representation similarity; nearby metric work to account for. [4](https://arxiv.org/html/2601.09173v5)
5. Local project records: `uploads/SEEDED_SPHERE_EMBEDDINGS_AGENT_HANDOFF.md`, `uploads/ALL_EXPERIMENT_RESULTS.md`, and the relevant current-state / stability sections in the extracted dossier. Their claims remain at their original evidence status; I did not independently rerun archived Kaggle jobs.

## What remains unknown

- Whether ordinary encoder runs with independent seeds actually produce materially different Gram geometries on the chosen dataset/model; the historical same-seed replay suggests this is an empirical question.
- Whether exact deterministic same-seed baseline already meets the user's desired replay target.
- Whether C/D improve over a fixed-seed ordinary baseline, rather than merely distilling known prior geometry.
- Which compact encoder, dataset portion, and quality floor best fit a legitimate Kaggle T4×2 budget.
- Whether a genuinely novel contribution survives a systematic citation-chain/prior-art search. This first scan is reconnaissance, not a novelty clearance.
