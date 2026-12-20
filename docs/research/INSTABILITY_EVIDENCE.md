# INSTABILITY EVIDENCE — how instability is actually proven, study by study

Purpose: this is the evidence base for the project's central premise. It records **how** each study
operationalises "instability", **what exactly varied**, **how many runs**, **which metric**, and **what
the result does not license**. Every claim below is tied to a source ID in `SOURCE_LEDGER.md`.

Evidence tags: **P** primary (abstract + method/results read), **P–** primary abstract only,
**V** number verified in the source text this session, **U** unverified.

---

## 0. The definition everyone uses (and the one nobody states)

Across the literature the working definition is:

> **Instability = the difference between two outputs of the same algorithm, on the same input, with
> the same configuration, when only the random seed (and the incidental numerical ordering) changes.**

Three things follow immediately, and all three matter for our framing:

1. It is a **distributional** claim, not a property of one run. You need several runs to state it.
2. It is **comparative by construction** — a pair (or set) of outputs, which is why every study is a
   matrix of pairwise comparisons, not a single number.
3. It is **metric-dependent**. There is no ground truth for "the same embedding"; there are only
   metrics that quotient out some transformations and not others. Every study therefore has to argue
   for its metric — and this is where the fields diverge.

---

## 1. Study-by-study: design, metric, result, and what it does not show

### S02 — Wendlandt, Kummerfeld, Mihalcea (NAACL 2018): word embeddings

| Item | Detail |
|---|---|
| Design | 2,521 words × 7 text domains (NYT sections + Europarl) × 3 algorithms (word2vec, GloVe, PPMI) × several dimensions; **5 randomisations per embedding** (**V**) |
| Instrument | **Nearest-neighbour overlap**: the fraction of a word's k nearest neighbours shared between two embedding spaces; k is varied and reported as a sensitivity axis (**V**) |
| Analysis | Ridge regression over **27,794,025** word×condition×dimension instances to predict per-word stability from word, data and algorithm features (**V**) |
| Result | Even words with 100–200 occurrences are often unstable; **domain and part-of-speech are the biggest factors**; downstream tasks using embedding features are affected, but letting embeddings shift during training reduces the effect (**V**) |
| Not shown | No absolute noise floor (no same-seed repeat); no sphere constraint; no contextual/transformer encoder; k is not fixed across the write-up |

**Why it is the anchor citation.** It established that (a) neighbour overlap is the community metric,
(b) instability is not a rare edge case, and (c) it has *explanatory factors*, so it is a measurable
phenomenon rather than a complaint.

### S03 — Schumacher et al. (2021): node embeddings — the most complete template

This is the design closest to ours, and the one worth copying almost wholesale.

| Item | Detail |
|---|---|
| Design | 5 algorithms (HOPE, LINE, node2vec, SDNE, GraphSAGE) × 5 empirical graphs + synthetic graphs (Barabási–Albert, Watts–Strogatz, sweeping density and size); **30 embeddings per algorithm per dataset**; **d = 128** (**V**) |
| Sources varied | Only the seed and the algorithm's own internal randomness (init, edge sampling, random walks, negative sampling, neighbour sampling) — all run with default parameters (**V**) |
| Metric 1 | **Aligned cosine similarity**: normalise, solve the orthogonal Procrustes problem `Q* = argmin_{QᵀQ=I} ‖Z_l Q − Z_m‖_F`, then take the per-node cosine after alignment (**V**) |
| Metric 2 | **k-NN Jaccard** at **k = 20**: `|N_k^(l)(v) ∩ N_k^(m)(v)| / |N_k^(l)(v) ∪ N_k^(m)(v)|` (**V**) |
| Metric 3 | **Second-order cosine**: cosine between the vectors of a node's similarities to the union of its neighbours in both embeddings — i.e. "same relative position among the same neighbours" (**V**) |
| Downstream | Node classification (AdaBoost, decision tree, random forest, MLP; 10-fold CV × 10 repetitions, 75/25 split); reports micro-F1 **and** the **stable core** — the fraction of nodes receiving the same class across runs (**V**) |
| Result | Large geometric instability for most algorithms, **independent of node centrality** (PageRank); **classification accuracy is essentially unaffected while the individual predicted classes vary substantially**; HOPE, whose only randomness is an SVD initialisation, is nearly constant (**V**) |
| Not shown | No separation of *same-seed* replay from *different-seed* spread; no text; no sphere; no training of a transformer |

**Two things to keep from this write-up, permanently:**
1. Their explicit rejection of coordinate metrics: *"the outcome of embedding algorithm runs might
   result in rotations of one another … simple and established similarity measures such as the
   Frobenius distance between two embedding matrices are not suitable"* (**V**). Our use of Gram-based
   and neighbourhood metrics is the same argument, made rigorous below in §2.
2. Their downstream design: accuracy **and** the stable core. Accuracy alone hides the damage. This is
   the ancestor of our "retrieval non-inferiority + neighbourhood guardrails" pair.

### S04 — Wang et al. (IEEE TKDE 2022): network embeddings, Q1 journal

Defines stability through nearest-neighbour invariance and studies downstream effects; reinforces the
"metric should be local" position. Graph domain. **P–** (abstract only this session).

### S05 — KG-embedding instability (2026 preprint): the source-isolation design

| Item | Detail |
|---|---|
| Design | Same configuration, one stochastic source varied at a time: **initialisation, triple ordering, negative sampling, dropout, hardware** (**V**) |
| Instrument | **Space-Overlap@K** (shared k-NN across runs) and Pred-Overlap@K; plus standard MRR (**V**) |
| Result | Each source induces instability of **comparable magnitude**; **MRR stays stable while top-10 neighbourhoods diverge** — e.g. two RotatE runs on FB15k-237 share ≈4.3 of 10 neighbours (**V**) |
| Not shown | Knowledge graphs; preprint; no sphere; the "hardware" arm is the one closest to our arm C |

**Framing consequence:** instability is **multi-source and roughly additive**. A method that only pins
one source (say, initialisation) will show a partial gain in one arm and none in another. Any claim of
the form "our method stabilises the embedding" must therefore specify *which* source it addresses.

### S06 — dimensionality and stability (2026 preprint)

30 embeddings per configuration (**V**); stability is **non-monotonic in dimension** and the
stability-optimal dimension is **not** the performance-optimal one (**V**). Consequence for us:
dimension and rank must be *fixed and reported*, never tuned per arm, and "low rank" is not an
automatic fix.

### S31 — Git Re-Basin (ICLR 2023): why the seed looks bigger than it is

> *"for any trained weights Θ there is an entire equivalence class of functionally equivalent weight
> assignments … convergence to any one specific element of this equivalence class, as opposed to any
> others, is determined only by random seed."* (**V**)

Also: after accounting for permutation symmetry, independently trained SGD solutions are close to a
single basin (zero-barrier linear mode connectivity for wide ResNets on CIFAR-10; 67% barrier reduction
on ImageNet) (**V**).

**This is the single most important correction to a naive framing.** A large part of the *weights*
difference between seeds is a symmetry, not a disagreement. The same logic applies to representations:
- if two runs differ by a **permutation of hidden units**, the output vectors' Gram matrix is unchanged;
- if they differ by an **orthogonal transform of the output space**, the Gram matrix is again unchanged.

So a Gram-based metric is, by construction, blind to the exact symmetries the seed is known to explore.
Whatever dispersion we measure in Gram space is therefore **not** symmetry noise — it is a difference in
the function's induced metric on documents. That is a much stronger statement than "embeddings differ".

### S32 — rogue dimensions (EMNLP 2021): the measurement can lie

**1–5 dimensions** dominate cosine similarity in later layers; in the extreme (XLNet layers 10–11) a
single dimension contributes **>99%** of the expected cosine between random tokens (**V**); these
dimensions correlate with position 0 and punctuation; **standardisation**, all-but-the-top, and rank
transforms repair it (**V**); and the dimensions that dominate cosine **do not** dominate model
behaviour (**V**).

**Consequence:** a stability metric computed on unstandardised coordinates can be dominated by one or
two nuisance dimensions. Two runs can look "stable" because both are dominated by the same rogue
dimension, or "unstable" because the rogue dimension moved while everything else was preserved. Every
measurement must therefore report a **standardised (z-scored) variant** alongside the raw one, and
report hubness/spectrum so the artefact is visible.

### S33 — dimensional collapse (ICLR 2022): why "stability" must beat a trivial solution

Contrastive objectives prevent complete collapse but still produce **dimensional collapse** — e.g. ~30
of 128 singular values at zero in a SimCLR embedding (**V**), driven by strong augmentation and by
implicit regularisation toward low-rank solutions; a projector prevents it in the representation space
(**V**).

**Consequence:** "more stable geometry" is trivially achievable by killing dimensions. Effective rank
and retrieval must be guardrails, not diagnostics we glance at.

### S25 — Shesha (2026 preprint): a different word for "stability"

Measures **within-representation, feature-split** reliability: split the *coordinates* in half, build
two RDMs, correlate them (K = 30 splits; 15 seeds per configuration) (**V**). Provably **not**
rotation-invariant; CKA = 1.000 can coexist with near-zero Shesha after rotating into the eigenbasis,
and removing the top principal component drops CKA to 0.27 while Shesha stays ≈0.95 (**V**).

**Consequence:** the word "geometric stability" is now taken, and it means something else. We must use
**cross-seed (run-to-run) stability** and define it, or reviewers will read the wrong write-up.

### S34 — seed dependence in sparse autoencoders (2026, workshop)

Across seeds, unstable features are individually non-reproducible but **concentrate in reproducible
lower-rank subspaces**; the authors argue seed dependence often reflects **basis ambiguity within a
shared subspace** rather than pure noise (**V**).

**Consequence:** dispersion may be *structured*. Point-level Jaccard can drop while the underlying
subspace is shared. This predicts that a subspace-level method (project both runs onto a common
low-rank basis before comparing) should reduce measured instability — which is both a warning (the
gain may be definitional) and a candidate mechanism.

---

## 2. Why Gram-based metrics are the right quotient (the argument to put in the write-up)

Let `X ∈ ℝ^{n×d}` be the matrix of anchor embeddings from one run, `G = X Xᵀ` its Gram matrix.

- **Fact.** `G` determines the configuration of the n points up to an orthogonal transformation of
  `ℝ^d` (and vice versa). Conversely, for any orthogonal `Q`, `(XQ)(XQ)ᵀ = X Xᵀ`.
- **Consequence 1.** `‖G_i − G_j‖_F / ‖G_ref‖_F` and the Spearman correlation of `G_i` vs `G_j` are
  **exactly invariant** to: global rotation, reflection, permutation of hidden units, and any
  symmetry the seed is known to explore (S31). They are **not** invariant to scale, so normalise.
- **Consequence 2.** Any measured difference in `G` is a difference in the *function*, not in the
  coordinate frame. This answers the standard reviewer objection ("you just rotated the space") before
  it is asked — and it is stricter than aligned cosine (S03), which first applies the Procrustes
  rotation and therefore *removes* rotation freedom by construction.
- **Consequence 3.** Because `G` is a complete invariant, PIP is a **quotient metric**: it measures
  exactly the part of the variation that no allowed symmetry can absorb. That is the cleanest
  available definition of "the sphere moved".
- **Caveat.** Gram is sensitive to rogue dimensions (S32) and to hub structure (S20), and blind to
  *which* points moved. Hence the mandatory companions: standardised variant, Jaccard@10/@50,
  hubness skew, effective rank, retrieval.

This is the correct framing: **we are not measuring coordinate noise; we are measuring the residual
non-identifiability of the representation after quotienting the known symmetries.** No source found in
this pass states it this way for text encoders, which is part of the contribution.

---

## 3. What "proven" means in this literature — and what is missing

**How it is proven (all six studies follow the same skeleton):**

1. Fix data, algorithm, hyperparameters, budget.
2. Run the algorithm N times, varying only the seed (N = 5, 30, 100, up to 1,000).
3. Compute a pairwise metric over all run pairs (not just consecutive ones).
4. Report the **distribution** — mean, spread, sometimes min/max per pair.
5. Add a downstream task and show that its aggregate score is stable while per-item outcomes are not.
6. Conclude that the phenomenon is real and should be reported.

**What is missing, uniformly:**

| Missing | Why it matters | Consequence for us |
|---|---|---|
| **No same-seed replay arm** in any of S02–S06 | without it, "cross-seed instability" could be entirely kernel-ordering noise (S07/S08) | our arms A vs B are the missing control; this alone is a defensible contribution |
| **No hypothesis test** — all descriptive | "significant instabilities" is used loosely, without an interval | we report bootstrap intervals and a ratio (below) rather than adjectives |
| **No metric agreement analysis** | each write-up uses its own metric set; nobody reports how much the conclusion depends on the metric | we report at least three metrics and state when they disagree |
| **No standardisation/rogue-dimension control** (except S32 itself) | the headline number may be one dimension moving | mandatory standardised variant |
| **No collapse check** | a low-rank solution scores "stable" | mandatory effective rank |
| **No sphere/unit-norm case** | all sources are Euclidean or unconstrained | the actual gap |
| **No public protocol** | every write-up re-invents its metrics and thresholds | our frozen protocol + config block is a contribution |

---

## 4. The corrected statistical object: the stability ratio R

Instead of asking "is it unstable?" (unfalsifiable without a reference scale), define, for a fixed
data set, configuration and metric:

- **W** = within-seed dispersion: typical pairwise PIP between runs that share a seed but are launched
  as fresh processes (arm B). This is the **irreducible numerical floor** (S07, S08).
- **S** = between-seed dispersion: typical pairwise PIP between runs with different seeds (arm A).
- **R = S / W.**

Then:

| Observation | Reading | write-up |
|---|---|---|
| R ≈ 1 (CI covers 1) | the seed contributes nothing beyond numerical noise; the field's "instability" does not transfer to this setting | measurement/negative write-up |
| R ≫ 1 (say ≥ 2, CI excluding 1) | a genuine phenomenon at the function level | method write-up is justified |
| R ≫ 1 but driven by one nuisance dimension or by rank loss | artefact | fix the metric, do not build a method |

A method's claim is then crisp: **reduce S (or R) while keeping retrieval within 1% relative and rank
and hubness unchanged** — not "our embeddings are more stable", which is unfalsifiable.

Note the framing gain: this makes the premise *measurable before any method is invented*, and it makes
"instability" a quantity with a null value. That is what the field currently lacks.

---

## 5. Threats to validity (to be answered in the write-up, one by one)

1. **Symmetry inflation** — solved by Gram/PIP (S31, §2).
2. **Rogue dimensions** — standardised variant + spectrum report (S32).
3. **Hubness** — `S_Nk` report; collapse can inflate similarity (S20, S22).
4. **Rank collapse** — effective rank is a printed guardrail, not an afterthought (S33).
5. **Dimension confound** — dimension fixed per block, never tuned per arm (S06).
6. **Metric dependence** — three metrics with stated directions and disagreement reporting.
7. **Backend non-determinism** — arm C isolates it; noise floor W measured (S07, S08).
8. **Small-sample anchors** — 512 anchors is below the number of dimensions of typical encoders, so
   sampling noise in Gram/Spearman is real; bootstrap over anchors and prefer RV2 over CKA (S10).
9. **Post-processing vs training** — a deterministic post-processor is not a stabilised generator;
   this was a real error mode in earlier rounds and stays in the do-not list.
10. **Selection on the search seeds** — holdout seeds disjoint, reported separately.
