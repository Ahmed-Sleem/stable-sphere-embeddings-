# Five candidate methods for stable spherical embeddings

**Date:** 2026-12-19. **Status:** exploratory design + CPU synthetic geometry screen. These are candidate mechanisms, not novelty-cleared algorithms or paper results.

## The target

For the same ordered documents, compare normalized embeddings from fresh training runs using cosine-Gram/PIP error, pairwise-geometry Spearman correlation, and top-k neighbor overlap. Also check retrieval quality. A rotation can move coordinates while preserving the whole cosine geometry, so raw coordinates and plots are not enough.

Keep three controls distinct:
1. Normal encoder, independent seeds (measures ordinary run variation).
2. Normal encoder, same seed + deterministic operations in fresh processes (checks ordinary replay).
3. Candidate method, same seed/settings (tests its replay contract).

A seed alone is not a novel method. If (2) already replays, the method needs to help across independent seeds or provide another measurable benefit. PyTorch says reproducibility is environment-scoped and deterministic operations may be slower [1](https://docs.pytorch.org/docs/2.16/notes/randomness.html).

## The best five candidates

| Rank | Candidate method | How it works, simply | CPU screen: pairwise PIP error ↓ / Gram ρ ↑ / neighbor overlap@10 ↑ | Relation to old project work and paper use | Novelty & potential |
|---:|---|---|---|---|---|
| 1 | **Sparse Landmark-Star Tether (SLST)** | Choose a small, fixed set of training documents as landmarks. Each run learns to preserve each document's similarity pattern to those same landmarks. The full all-pairs target is replaced by a smaller anchor table. | **0.509 / 0.920 / 0.669** | Uses the existing cosine/unit-sphere encoder and can use the old near-replay encoder as the baseline. Old clustering results are not evidence for SLST. Paper use: yes, if it wins a real matched encoder test; old evidence only as motivation/control. | High prior-art risk: anchor/relative embeddings and relational distillation exist. Best screen result and promising compute profile; the exact learned formulation needs a distinctive, defensible advantage. |
| 2 | **Uncertainty-Adaptive Anchor Trust (UAAT)** | Estimate which documents have uncertain neighbors. Pull uncertain documents more strongly toward the shared landmark geometry; leave already-confident documents less constrained. One rule controls the per-document tether strength. | **0.742 / 0.807 / 0.556** | Connects to the project's old seed/temperature interest as a possible data-driven control, but does not reuse old temperature results as evidence. Paper use: possible only after a fixed-vs-adaptive ablation and retrieval-quality check. | High risk (adaptive regularization is broad prior art); promising because it is less forceful than whole-space copying while improving this toy's geometry agreement. |
| 3 | **Local Rank-Skeleton Tether (LRST)** | Preserve the identity and ordering of a small set of nearest neighbors instead of forcing every cosine value to match. This aims to protect “who is near whom” while allowing distances to adjust. | **1.006 / 0.563 / 0.458** | Reuses the project's neighbor/cosine and downstream clustering vocabulary; DA or spherical k-means results can only be downstream controls. Paper use: possibly as an ablation/control if the learned version is viable. | High risk: neighbor-preservation/metric-learning methods are established. Moderate toy outcome; a useful lightweight comparator, not current lead. |
| 4 | **Shared-Subspace Residual Tether (SSRT)** | Give every run a common data-derived subspace, but let it keep some run-specific residual. A single strength parameter trades shared structure against individual fit. | **1.197 / 0.575 / 0.340** | Relates to the project's discussions of effective rank and representation geometry. K1–K3 did not establish a useful rank predictor, so they are context, not support. Paper use: only if a multi-dataset test shows benefit beyond a simple rank/spectral control. | Very high risk: subspace/spectral regularization is well explored. Moderate toy result, useful ablation rather than lead. |
| 5 | **Input-Perturbation Reliability Gate (IPRG)** | Slightly perturb training-only reference vectors, see which pairwise relations stay stable, and tether runs more strongly on reliable relations than fragile ones. | **1.226 / 0.517 / 0.299** | Uses available project emphasis on data/split controls; no old result validates this weighting rule. Paper use: exploratory ablation only unless it beats uniform tether on held-out data. | High risk; weakest of the five screen candidates. Worth keeping as a falsifiable ablation, not a main method yet. |

### Controls and a rejected idea

| Control / screen | Pairwise PIP error ↓ | Gram ρ ↑ | Neighbor overlap@10 ↑ | What it tells us |
|---|---:|---:|---:|---|
| Ordinary independent synthetic runs | 1.622 | 0.289 | 0.171 | Unstable starting point in this constructed toy only. |
| Old full-Gram reference blend (α=.5) | 1.185 | 0.543 | 0.318 | Useful positive control; it is deliberately given the full reference geometry. |
| Old-style mean-Gram consensus (all 8 runs) | **0 by construction** | 1.000 | 1.000 | Shared output requires all runs and extra compute; not a single-run method. |
| Confidence-weighted whole-Gram tether | 1.548 | 0.335 | 0.191 | Underperformed the simple tether here; do not prioritize. |
| Pure coordinate rotation control | about 0 | 1.000 | 1.000 | Coordinates changed, geometry did not. This is why Gram-based comparison matters. |

PIP error is the mean relative Frobenius error between run Gram matrices. Lower is better. The toy's known class-neighbor precision was also tracked; across candidates it ranged about 0.31–0.37, against 0.36 for the reference geometry. The screen did not show a dramatic semantic-quality gain.

## What the CPU test actually tested

**Script:** `/home/user/new_method_cpu_bakeoff.py`  
**Command:** `python new_method_cpu_bakeoff.py` (exit 0).  
**Environment:** NumPy/SciPy on CPU; no PyTorch installed. The screen made 144 synthetic examples, four generated groups, eight independent random linear-map outputs, and 12-D normalized representations. Methods were applied as lightweight geometry transformations/proxies; **they were not implemented as neural training losses and no encoder was trained**.

The strong SLST/UAAT numbers are partly expected: the synthetic reference is derived from the same underlying synthetic data, and the methods are explicitly pulled toward it. This is a mechanism screen, not an independent test of whether a real teacher/anchor bank is trustworthy. It gives us implementation candidates to test next, not proof of success or novelty. Only one synthetic configuration was screened, so rankings may change with data structure, anchor choice, noise, dimension, and tether strength.

## How prior work should enter the eventual paper

| Old material | Use in eventual paper? | How much / boundary |
|---|---|---|
| One SciFact same-seed encoder replay (512 anchors; Gram correlation ~0.99999934; max Gram difference ~0.000245, as recorded in the handoff) | **Yes, narrowly** | One preliminary observed replay pair; cite its exact configuration/runtime and limitations. It motivates the baseline test. Do not call it replicated evidence. |
| Existing 57-job cross-seed clustering comparison (ARI means 0.4262 vs 0.4339, as summarized in handoff) | **Maybe in related context only** | It compares cluster partitions over encoder outputs, not repeated embedding generation under the new protocol. It is not a result for this claim. |
| Fixed-vector DA / spherical-k-means seed pilot | **Only as a downstream/control method** | It clusters frozen vectors; it does not stabilize encoder-generated embeddings. The uploaded pilot was partial. Do not use as main evidence. |
| Older K1–K6, TREP-1, G12/G3, Part 17, and clustering/retrieval experiments | **Mostly background or separate work** | Different questions, losses, splits, or endpoints. Do not pool their numbers into the stability result. Any table inclusion requires artifact-level matching and a clear protocol label. |

**Short answer on how many old experiments:** from the supplied handoff, **one prior replay pair is directly relevant** as preliminary evidence. The 57-job study is related context, not a direct stability test. The other campaigns are not comparable primary evidence. We should not pad the paper with unrelated results; a smaller, matched new study is stronger than a large mixed-results table.

## Success rule for a real Kaggle test

Before coding, freeze the encoder, data IDs/order, split, preprocessing, training steps, batch sequence, seed behavior, and metrics. Run at least three fresh-process repeats for the initial mechanics pilot; plan five or more independent seeds/repeats for the evidence-bearing run if measured runtime permits. Use two T4s as **two independent workers**, one whole training run per GPU, with balanced paired jobs and explicit device logging. Do not split one run across two GPUs.

A candidate advances only if it:
- reduces same-seed replay error or independent-seed Gram/neighbor disagreement against the matched ordinary baseline;
- preserves held-out retrieval within a preregistered non-inferiority limit;
- avoids collapse/constant embeddings and passes finite-value/unit-norm checks; and
- replicates across more than one data/model setting.

Use validation anchors only; never tune on held-out evaluation documents. Compare each candidate against ordinary independent-seed and ordinary fixed-seed baselines, plus a no-tether ablation. T4×2 job balance: alternate matched arms across GPU 0 and GPU 1, record exact device and runtime, and use a job queue with atomic resume cache and full stdout records per the supplied experiment-code rules.

## Novelty check and limits

Generic rank reduction for sentence-embedding stability is already studied [2](https://arxiv.org/html/2405.11297). Generic teacher/student similarity-distribution matching is also established [3](https://arxiv.org/html/2407.12073v5). A 2026 preprint studies geometric stability as a separate metric axis [4](https://arxiv.org/html/2601.09173v5). Therefore none of the five is “novel” merely because it has a new name. The novel contribution, if one survives literature review and experiments, would need to be a specific, justified mechanism and a fair result for this exact same-data spherical-embedding replay/stability problem.

## Sources checked

1. PyTorch reproducibility documentation, same-stack limits and determinism costs: https://docs.pytorch.org/docs/2.16/notes/randomness.html
2. Jung et al., *Unveiling Key Aspects of Fine-Tuning in Sentence Embeddings: A Representation Rank Analysis* (2024): https://arxiv.org/html/2405.11297
3. Giakoumoglou & Stathaki, *Relational Representation Distillation* (2024): https://arxiv.org/html/2407.12073v5
4. Raju, *Geometric Stability: The Missing Axis of Representations* (2026 preprint): https://arxiv.org/html/2601.09173v5

## What remains undone

- No method is yet implemented as a real encoder training objective.
- No real-text/model Kaggle run has tested these five mechanisms.
- The prior-art scan is targeted reconnaissance, not exhaustive novelty clearance.
- Kaggle accelerator/runtime details must be searched and reverified before generating the final experiment code, per the provided code rules.
- Historical raw Kaggle artifacts were not independently re-audited in this task; the old counts above follow the supplied handoff/results.
