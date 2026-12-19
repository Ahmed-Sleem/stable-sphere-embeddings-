# Agent handoff — seed-controlled spherical document embedding generator

**Prepared:** 2026-12-12 (workspace may contain files with later timestamps; trust actual artifacts and this handoff's described executed actions rather than relying on file dates alone).  
**Purpose:** Give the next agent enough context to continue without reverting to the earlier clustering/consensus framing or repeating completed screens.

---

## 1. Read this first: user's exact aim

The user wants an algorithm with an explicit interface:

```text
sphere_embeddings(dataset, hyperparameters, seed) -> spherical document embeddings
```

They provide the dataset, hyperparameters, and a seed; the algorithm creates the spherical document embeddings. If the exact same dataset, settings, seed, code, and runtime are used again, the generated embeddings should be identical (ideally bitwise identical within a pinned environment). Different seeds may produce different embeddings.

The user's comparison intuition is that ordinary baseline runs can produce different spheres while the proposed seeded process reproduces its output for a given seed. Do not silently reinterpret the aim as cross-seed semantic robustness or clustering reproducibility.

### Essential fairness distinction

A conventional baseline that is correctly seeded and run with deterministic operations may also reproduce the same output for the same seed. Therefore, compare at least:

1. Proposed method, same data/config/seed, independent fresh-process reruns.
2. Ordinary baseline, **same explicit seed**, same controls, independent fresh-process reruns.
3. Ordinary baseline with independent seeds/default randomness, to describe variation between ordinary runs.

If both proposed method and same-seed baseline replay, report both pass; do not claim a unique algorithmic advantage from seeding alone. Different seed output hashes can differ while the underlying cosine geometry remains identical (e.g., an orthogonal coordinate change); discuss coordinate identity vs geometric identity separately.

### Non-negotiable scope boundaries

- Main outcome is **generated document embedding vectors**, not cluster assignments from one frozen matrix.
- Do not substitute entropy-DA, spherical k-means, vMF, spectral clustering, consensus, or Procrustes averaging for the requested generator.
- Do not edit manuscript or prior results without explicit user approval.
- Preserve failures, partial results, historical status, provenance, and scope limitations.
- Do not assert novelty or effectiveness from fixed-seed replay alone. Keep a focused prior-art review and matched baseline central.
- Explain simply; keep dataset seed distinct from method seed; report data/hash, settings, seed, environment, output identity, and geometry metrics.

This exact requirement is also saved in `/home/user/research_journey/READ_THIS_FIRST_SEEDED_SPHERE_EMBEDDING_AIM.md`. It is linked at the start of `/home/user/research_journey/README.md`; read it before coding.

---

## 2. Immediate state / best next action

The current work has reached a **research readout**, not an encoder experiment. The immediate next step is to build a reproducibility wrapper around the existing sphere-producing encoder already used in prior experiments, then run a small fresh-process replay matrix and matched-seed controls.

**Do not restart the TF-IDF screen unchanged**; it has already been run, repeated across process, and its results are below. Do not claim it validates a neural encoder.

Recommended execution sequence:

1. Re-read the aim note, this handoff, and `paper_work/38_CORRECT_EMBEDDING_REPEATABILITY_TEST_PLAN.md` plus `paper_work/39_METHOD_STATUS_AND_EVIDENCE_PLAIN_LANGUAGE.md`.
2. Inspect the existing encoder training code and pinned data/model artifacts, especially `paper_work/33_FINAL_KAGGLE_TAU_SPHERE_STABILITY.py`, `paper_work/35_EXPERIMENT_READOUT_AND_NEXT_STEPS.md`, `paper_work/36_SEEDX_REPEATABILITY_KAGGLE_PILOT.py`, and `paper_work/37_SEEDX_PILOT_PARTIAL_RESULTS_AUDIT.md`.
3. Freeze what “dataset,” “hyperparameters,” and `seed` mean in the callable API and run manifest. Fix exact document ordering, tokenizer/model checkpoint, preprocessing, splits, train order, optimizer, steps, and extraction/pooling/normalization.
4. Implement complete RNG initialization (Python, NumPy, framework CPU/GPU, samplers, dropout/data augmentations) and deterministic-kernel settings in a fresh process. Fail loudly if deterministic mode is requested but unsupported. Pin software/hardware scope; do not promise cross-version/platform bitwise identity.
5. Save embedding matrices with ordered document IDs, output hash, config hash, data hash, model/tokenizer revisions, seed(s), runtime versions, hardware, and deterministic flags.
6. Test a small matched matrix first: proposed fixed-seed run twice in separate processes; baseline fixed-seed run twice; baseline with independent seeds. Add another seed only after the run path is reliable.
7. Report exact array hashes/max absolute error and row-matched cosine Gram errors/correlation. Check finite values, unit norms, output order, and same input identity. Keep downstream utility as a guardrail, not a substitute for the replay requirement.
8. Compare the outcomes candidly. Existing prior evidence suggests the ordinary encoder already nearly replays with one fixed seed in the tested runtime; a new mathematical method may not be required to satisfy same-seed identity.
9. Do not edit the paper, prior experiment summaries, or the consolidated dossier unless approved. Add new code/results as separate artifacts and record provenance.

The more elaborate 189-run matrix in `38_CORRECT_EMBEDDING_REPEATABILITY_TEST_PLAN.md` is a proposed future design, not an already-run study. Profile actual runtime before scaling; do not run 189 costly full training jobs without checking duration and the user's approval if needed.

---

## 3. Previously established project evidence (scope-critical)

### Direct same-seed encoder evidence

An earlier SciFact same-seed encoder rerun from scratch compared 512 anchor embeddings and reported:

- Pairwise Gram/cosine geometry correlation: **0.9999993396923914**
- Maximum absolute Gram difference: **0.000244557857513** (historical artifact has a slightly longer precision)

This is **one replay pair, one configuration, one runtime**. It is relevant to whether the existing encoder is already close to same-seed replay. It is not a repeated multi-seed benchmark, not proof of a novel method, and not a matched comparison against all baseline conditions.

### Earlier clustering results that are not generator evidence

- A previous 57-job cross-seed clustering comparison reported mean ARI **0.4262** for full-transfer DA and **0.4339** for fixed-alpha DA; full transfer won 11/18 and lost 7/18 matched configurations. This measures partition agreement over encoder outputs, not repeated embedding generation.
- A later pilot froze embedding matrices and repeatedly ran entropy-DA/spherical k-means. That pilot addressed the wrong target. Some same-seed clustering runs replayed exactly; ordinary fixed-seed k-means replayed exactly too. This is useful as a reminder that standard seeded algorithms can replay, but does not validate an embedding generator.
- The latest pilot upload was partial (only five of nine inputs, no final summary); see `37_SEEDX_PILOT_PARTIAL_RESULTS_AUDIT.md`.
- Existing entropy-DA, spherical k-means, vMF, spectral, and consensus candidates all cluster already-generated vectors. They are not embedding-generation methods for the user's stated aim.
- A 20 Newsgroups “real-text” clustering branch in a later benchmark was marked `BLOCKED_OR_ERROR` due to a zero-norm row. It produced no valid real-data clustering result. Do not reuse those outputs as valid evidence.

### Existing manuscript boundary

The current manuscript in `paper_work/paper.tex` is about temperature and positive aggregation in contrastive retrieval, with specific synthetic, sampled BEIR/custom metric, and TREP results. Those outcomes do not establish same-seed sphere embedding generation. Keep that paper and its historical evidence separate unless the user explicitly approves a protocol-matched integration. No manuscript or historical results were edited during the current work.

---

## 4. Restart screen performed in this session

### Artifacts

- Screen code: `paper_work/42_SEED_CONTROLLED_SPHERE_GENERATOR_SCREEN.py`
- Results: `paper_work/42_SEED_CONTROLLED_SPHERE_GENERATOR_RESULTS.json`
- First log: `paper_work/42_screen_run.log`
- Second-process log: `paper_work/42_screen_run_b.log`
- Detailed interpretation: `paper_work/43_RESTART_SEED_CONTROLLED_GENERATOR_RESEARCH_READOUT.md`

### Data/protocol

- Cached scikit-learn 20 Newsgroups training split; categories `comp.graphics`, `sci.med`, `rec.sport.baseball`, `talk.politics.misc`; headers/footers/quotes removed.
- TF-IDF: `max_features=3000`, `min_df=2`, stop words English; after removing zero-norm rows, **1,144 documents × 3,000 features**.
- This is a method-development data transform screen, **not an encoder or fine-tuned language model**.
- Six explicit method seeds: **3, 11, 29, 47, 83, 101**.
- Core metrics: same-seed array equality/hash, unit norms, geometry Spearman vs TF-IDF cosine, top-10 neighbor overlap, effective rank, cross-seed Gram errors/correlation.

### Tests and outcomes

The screen covered Gaussian random projection, sparse random projection, seeded cosine-landmark/RBF features, and a seeded Givens coordinate-frame transform. Re-running the complete script in a separate Python process produced matching hashes for all **24 method × seed outputs** (4 methods × 6 seeds) at the script's default dimension.

1. **Gaussian projection, d=128:** same-seed exact; different-seed hashes differ. Mean sampled cosine-rank Spearman ≈ **0.217**, top-10 neighbor overlap ≈ **0.324**. Too much geometry loss for a lead method at this size.
2. **Sparse projection, d=128:** same-seed exact; different-seed hashes differ. Mean Spearman ≈ **0.221**, top-10 overlap ≈ **0.321**. Similar problem.
3. **Seeded cosine-landmark/RBF, 128 landmarks:** exact replay but severe effective-rank concentration and weak neighborhood preservation. Tau sweep from 0.1 to 5 did not fix it; effective rank ranged approximately 8.2 down to 1.0. **Reject this configuration.**
4. **Seeded Givens after fixed 128-D Gaussian projection:** exact same-seed replay and different-seed coordinate arrays, but inherits weak 128-D projection geometry. It preserves its base Gram matrix by construction.
5. **Gaussian projection dimension sweep** (three seeds per dimension):

| Dimension | Mean cosine-rank Spearman vs source TF-IDF | Mean top-10 overlap |
|---:|---:|---:|
| 128 | 0.217 | 0.324 |
| 384 | 0.347 | 0.555 |
| 768 | 0.446 | 0.684 |
| 1,536 | 0.549 | 0.782 |

At d=1,536, six-seed pairwise Gram correlation averaged **0.611**, relative Gram error **0.824**. Same seed 3 repeated to the same hash; seed 11 differed. Higher dimensionality improved preservation but does not make random projection novel or exact.
6. **Full-dimensional 3,000-D seeded Givens frame on TF-IDF vectors:** six seeds; each same-seed reconstruction was bitwise identical. Different seeds had different output hashes. Maximum unit norm error ≈ `2.7e-15`; maximum absolute Gram deviation from original ≈ `1.4e-15`; mean relative cross-seed Gram error `1.93e-16`; Gram correlation ≈ `1.0`. Different coordinate arrays but the same pairwise geometry; mean cosine of same-row output vs original coordinates ≈ `0.14`. This is the cleanest demonstration of the contract, but it is an orthogonal coordinate change, not a new semantic embedding method.
7. **Seeded Givens after fixed d=1,536 random projection:** six seeds; same geometry across seeds; Spearman vs original ≈ `0.554`, top-10 overlap ≈ `0.754`. It simply preserves the projected base geometry.

### Errors already corrected / do not repeat unchanged

- The first screen run exposed a sparse-matrix conversion issue in sampled top-10 evaluation; fixed by converting the sparse product to a dense row before ranking.
- Initial landmark features produced zero rows for documents with no overlap to selected anchors; revised to positive cosine-RBF features. The revised features still collapsed; the failure is retained.
- An initial 3,000-D Givens attempt with too many rotations/resources was killed. It was not analyzed. Reworked dimension-appropriate screen completed. A separate full-dimensional 3,000-D test later completed successfully in a bounded command.
- Do not interpret partial or killed commands as results.

---

## 5. Candidate decisions after restarting around the user's aim

### Provisional implementation target: deterministic seeded wrapper for the existing encoder

This best fits the user because the existing encoder already has direct same-seed near-replay evidence. Implement an API and run manifest around the encoder's deterministic path, not a new loss just for the sake of novelty. It is likely an engineering/reproducibility contribution unless further tests show a distinction the baseline lacks.

The method seed should drive all stochastic operations intentionally. Dataset/split seed remains separate. The output must be tied to input data hash, config/model hashes, document order, environment, and seed; same seed alone without fixed inputs/environment is underspecified.

### Diagnostic/control: seed-keyed orthogonal coordinate frame

Passes the exact array-level requirement and lets different seeds make distinct output arrays while preserving geometric relations. Useful to explain coordinate identity vs geometry and to test the seed interface. **Not a lead semantic method or safe novelty claim.** Orthogonal transforms are established mathematics and this transform does not improve semantic structure.

### Not retained

- Low-dimensional Gaussian/sparse random projections: exact replay but geometry loss; known technique.
- Tested cosine landmark features: rank collapse and poor neighborhoods; reject.
- Relational Gram-target optimization: previous synthetic-only screen passed a toy check but it was not framed as the user's explicit seeded generator; target known by construction and generic relational distillation is established prior work. Not an active candidate.
- Procrustes ensemble averaging: post-hoc averaging of multiple runs, established prior art, not this generator aim.
- Any fixed-vector clusterer: wrong target even if ARI or same-seed clustering replay looks strong.

### Prior-work carry-forward estimates from the readout

These are qualitative guesses about relevance/reusability, not measured fractions, novelty scores, or acceptance probabilities:

- Seeded deterministic wrapper around existing sphere encoder: **~45%** of prior infrastructure and protocol-compatible evidence could be relevant; not 45% of all artifacts.
- Orthogonal coordinate frame: **~25%**.
- Seeded high-dimensional random projection: **~20%**.
- Failed landmark features: **~15%**.

Most historic clustering results do not transfer to an embedding-generation claim. A focused literature review is still needed before any novelty claim.

---

## 6. Literature / conceptual cautions

See citations and source detail in `paper_work/38_CORRECT_EMBEDDING_REPEATABILITY_TEST_PLAN.md`, `paper_work/43_RESTART_SEED_CONTROLLED_GENERATOR_RESEARCH_READOUT.md`, and `paper_work/31_SIMPLE_METHOD_DESIGN_DECISIONS.md`.

Relevant established points:

- Embedding stability literature separates algorithm randomness from dataset/sampling variation; hold the exact dataset/split fixed for the same-input replay test, then vary other sources separately.
- Benchmark conclusions can vary by data sampling, initialization, data ordering, and tuning. Separate the dataset seed from the method RNG seed.
- SimCSE and other sentence-embedding work report multiple training seeds for performance stability; those are not the same as independent same-seed fresh-process replay.
- Framework seed controls do not guarantee cross-hardware/software version reproducibility. Pin and state execution environment.
- Shared-space Procrustes averaging, relational knowledge distillation, relational representation distillation, random projections, and orthogonal coordinate changes are prior-art families. Do not claim novelty for their generic use.

---

## 7. Suggested initial experiment matrix (adapt after timing)

The old `38_CORRECT_EMBEDDING_REPEATABILITY_TEST_PLAN.md` outlines a larger pilot and is a design proposal only. Start small and profile:

- One existing dataset/split and one pinned encoder configuration.
- Proposed wrapper: same method seed repeated in **3 fresh processes** from a clean checkpoint/model/optimizer initialization.
- Standard baseline: same explicit seed and same deterministic controls repeated in 3 fresh processes.
- Standard baseline: 3 distinct seeds, fresh runs, for between-seed description.
- Keep data/split seed fixed during those repeat groups. If assessing another data split, change data seed and hold it as a separate block.
- Hold model checkpoint/revision, tokenizer, input order, batch construction/order, optimizer, steps, pooling, normalization, and runtime fixed within condition.
- Run an output-order/hash test and unit-sphere check before costly training.

If full training is prohibitively expensive, do a measured pilot first; do not replace it with fixed-vector clustering. Request user approval before substantially expanding compute if appropriate.

---

## 8. Claim language that is safe at this stage

Safe:

- “In one historical SciFact configuration, one same-seed rerun produced nearly identical pairwise embedding geometry.”
- “In a local CPU TF-IDF transform screen, the same dataset/configuration/seed replayed bitwise identically across fresh Python processes.”
- “A seeded orthogonal coordinate transform changed vector coordinates while preserving pairwise cosine geometry.”
- “The existing history does not yet establish that a new method improves over a correctly seeded ordinary encoder.”

Not supported:

- “Our novel algorithm makes sentence/document embeddings stable.”
- “The baseline cannot reproduce its embeddings with the same seed.”
- “Cross-seed cluster ARI proves embedding-generation repeatability.”
- “Different embedding matrices imply different semantic sphere geometry.”
- “Toy/synthetic results establish real encoder efficacy or novelty.”

---

## 9. Main files / project navigation

- Start note: `/home/user/research_journey/READ_THIS_FIRST_SEEDED_SPHERE_EMBEDDING_AIM.md`
- README: `/home/user/research_journey/README.md`
- Latest restart readout: `/home/user/research_journey/paper_work/43_RESTART_SEED_CONTROLLED_GENERATOR_RESEARCH_READOUT.md`
- Screen code/results: `/home/user/research_journey/paper_work/42_SEED_CONTROLLED_SPHERE_GENERATOR_SCREEN.py` and `42_SEED_CONTROLLED_SPHERE_GENERATOR_RESULTS.json`
- Correct experiment plan: `/home/user/research_journey/paper_work/38_CORRECT_EMBEDDING_REPEATABILITY_TEST_PLAN.md`
- Method/evidence plain-language audit: `/home/user/research_journey/paper_work/39_METHOD_STATUS_AND_EVIDENCE_PLAIN_LANGUAGE.md`
- Historical prior result carry-forward index: `/home/user/research_journey/paper_work/34_PREVIOUS_RESULTS_CARRY_FORWARD_INDEX.md`
- Prior experiment interpretation: `/home/user/research_journey/paper_work/35_EXPERIMENT_READOUT_AND_NEXT_STEPS.md`
- Incorrect fixed-vector pilot and audit: `36_SEEDX_REPEATABILITY_KAGGLE_PILOT.py`, `37_SEEDX_PILOT_PARTIAL_RESULTS_AUDIT.md`
- Previous 57-job script: `33_FINAL_KAGGLE_TAU_SPHERE_STABILITY.py`
- Existing clustering benchmark: `16_kaggle_spherical_benchmark.py`; scope in its header says fixed vectors/clustering, not encoder training.
- Manuscript, do not edit without approval: `paper_work/paper.tex`, `paper_work/paper_pre_rework_20261212.tex`.
- Consolidated historical dossier: `/home/user/research_journey/ALL_EXPERIMENTS_EVIDENCE_CODE_AND_PREVIOUS_PAPER.md` (very large; raw binary artifacts remain at source paths).

---

## 10. End-of-handoff summary

The user wants a seeded generator, not clustering. The most relevant old evidence is that an existing encoder already nearly replayed the same geometry with the same seed once. Restart screens showed that deterministic seeded transforms can meet the same-seed contract, but the screen's geometry-altering variants either lose structure or are standard operations; a Givens frame changes coordinates but preserves the exact same geometry. Therefore, the next best step is a carefully controlled fresh-process replay experiment around the actual existing encoder, with both a same-seed baseline control and independent-seed baseline runs. Do not present a novel algorithm claim unless new evidence and a prior-art review support it.
