# BENCHMARKS AND METRICS — how a claim would be measured

Two stages, never mixed:

| Stage | Data | Compute | Purpose | Allowed claims |
|---|---|---|---|---|
| **P** proxy | fixed synthetic challenge sets in `code/` | CPU, seconds–minutes | reject bad candidates, prove the harness is fair and calibrated | *none* about real text |
| **R** real | a pinned sphere-capable text encoder + SciFact/NFCorpus (**S27**) | GPU (Kaggle-class) | the actual measurement | everything, within the pinned environment |

Stage R is blocked by **A1** (no encoder in the repo). Stage P cannot substitute for it — this is stated
in `docs/protocol/PROTOCOL.md` §7 (blocker A1) and stays true.

---

## 1. Stage P — the proxy challenge (what exists today)

- Fixed challenge families (low-rank mixtures, clustered, drift shapes) with a **fixed** seed split:
  search seeds and holdout seeds are disjoint.
- Every arm sees the identical challenge manifest; no resampling per method.
- Harness: `code/sphere_stability_cpu_genetic.py`; replay check `code/run_local.sh`; the frozen
  15-method screen `code/landmark_15_method_screen.py` reproduces `logs/sphere_stability_proxy_audit.log`
  bit-for-bit in float terms.
- Documented limit: these are **post-processing proxies**. They contain no encoder, no training, no
  text. A method that wins here has demonstrated arithmetic, not science.

Current reference row (holdout, from `logs/landmark_genetic_holdout_baselines.log`), order
`[pip, rho, jaccard10, fidelity, class_nn]`:

```
RAW       [0.33264, 0.88730, 0.77039, 0.23346, 0.57736]
RANDOM32  [0.33792, 0.88469, 0.76752, 0.23741, 0.57730]
CENTRAL32 [0.33846, 0.88444, 0.76710, 0.23800, 0.57715]
```
Read it as: the raw sphere has the **lowest** error (PIP) and the **best** rank agreement and
neighbour overlap; both sub-sampling controls are slightly worse on every axis. So the two cheapest
"baselines" already fail to beat doing nothing, on this proxy.

---

## 2. Stage R — datasets and arms (plan sketch only; no code yet)

**Datasets (small enough for a single GPU):**

| Dataset | Corpus docs | Queries | Source | Why |
|---|---|---|---|---|
| SciFact | 5,183 | 300 test | BEIR (**S27, V**) | already used for the one prior replay datum; scientific claims, clean binary relevance |
| NFCorpus | 3,633 | 323 | BEIR (**S27, V**) | nutrition/medical; different vocabulary, tests that the effect is not corpus-specific |

**Encoder arms** (**S15** family): one pinned checkpoint (e.g. a SimCSE/MiniLM-class model), fixed
tokenizer, truncation, pooling, normalisation. Anchors: 512 documents by default (the size of the only
prior replay datum, so the numbers stay comparable).

**Seeds:** 5 seeds for screening (matches the protocol's minimum), 10 for the final table; same seed
list in arms A and D, B and E. Every pairwise run comparison is reported, not just the mean.

---

## 3. The two tests (owner's decision) and the metrics they use

**Test 1 — geometry.** Fix data + config + budget; run N times varying only the seed; compare **every
pair** of runs on the same ordered anchors. Output per metric: mean/median/SD/min/max + run-level
bootstrap interval + **`R = S/W`** (between-seed spread over replay spread). `R ≈ 1` means no phenomenon.

**Test 2 — usefulness (the accuracy test).** On the same runs, measure the quality endpoint and the
**paired delta vs the raw sphere**, against a **1 % relative non-inferiority** bound. Proxy stage:
class-NN purity and clean-reference fidelity. Real stage: nDCG@10, Recall@100, MRR on SciFact and
NFCorpus. The two tests are never collapsed into one number — the literature's signature result is that
quality holds while geometry moves.

Adopted instrument protocols **P1–P3** (word / node / KG) and their mapping into these tests:
`BASELINE_CATALOGUE.md` Tier 3c and `PROTOCOL.md` §5.4.

## 3b. Metrics (definitions as implemented)

| Symbol | Name | Definition | Better | Role |
|---|---|---|---|---|
| **PIP** | relative Frobenius distance | `mean_{i<j} ‖G_i − G_j‖_F / ‖G_ref‖_F`, `G = X Xᵀ` on the anchors | lower | **headline distance** |
| **ρ** | Gram Spearman | Spearman rank correlation of the upper triangle of `G_i` vs `G_j` | higher | **headline rank agreement** |
| **J@10, J@50** | k-NN Jaccard | mean `|NN_k(i) ∩ NN_k(j)| / |NN_k(i) ∪ NN_k(j)|` over anchors | higher | **headline neighbourhood stability** (the metric reviewers trust, **S02/S03**) |
| **effective rank** | spectrum spread | entropy of normalised singular values | — | collapse detector |
| **hubness** | `S_Nk` skew of k-occurrences (**S20**) | skewness of the count of lists each point appears in | — | guardrail against cone-shrinking "stability" |
| **alignment / uniformity** (**S14**) | sphere health | as defined in S14 | — | cheap second opinion |
| **CKA / RV2** (**S09, S10**) | rotation-invariant similarity | RV2 preferred when anchors < ~200 | — | **diagnostic only**, never headline |
| **retrieval** | nDCG@10, Recall@100 | standard BEIR protocol (**S27**) | higher | **guardrail**: non-inferiority within 1% relative |
| **J@20** | k-NN Jaccard at the value used by the node-embedding protocol (P2) | as above | higher | cross-write-up comparability |
| **second-order cosine** | cosine between a run pair's similarity vectors to the union of each anchor's neighbours (P2) | higher | fine-grained local structure |
| **Space-Overlap@10** | share of anchors with an overlapping top-10 set (P3) | higher | KG-protocol comparability |
| **stable core** | share of anchors whose top-k neighbour set is *identical* across runs (P2) | higher | "how many points did not move at all" |
| **standardised variant** | PIP/ρ/J recomputed on z-scored dimensions (S32) | — | **mandatory**; primary if it disagrees with raw |
| **`R = S/W`** | between-seed spread ÷ replay spread, run-level bootstrap | — | the headline statistic |
| **fidelity** | reconstruction error of the Gram map | `‖Q − G‖_F / ‖G‖_F` | lower | proxy-only sanity |
| **class-NN purity** | label agreement of neighbours | fraction of neighbours sharing the label | higher | proxy-only semantic guardrail |
| **output_sha256** | bitwise fingerprint | hash of the saved matrix | — | **replay only**, never a stability claim (**S07/S08**) |

Why both ρ and Jaccard: ρ can stay ≈1 while a handful of neighbours swap (rank-preserving movement);
Jaccard catches swaps that ρ hides. Why both J@10 and J@50: 10 is the field's default, 50 shows whether
movement is local or global.

---

## 4. The five conditions (frozen; never pooled)

| Arm | Seeds | Processes | Question |
|---|---|---|---|
| **A** | different | fresh | the phenomenon: ordinary run-to-run geometry variation |
| **B** | same | fresh | replay: does a seed pin the sphere? |
| **C** | same | fresh, nondeterministic kernels left on | how much drift is backend order (**S07/S08**) |
| **D** | same list as A | fresh | candidate, paired by seed |
| **E** | same as B | fresh | candidate replay |

Mandatory readings:
- If **B ≈ A**, then seeds are not controlling geometry at all and every cross-seed claim needs the
  noise floor first.
- If **C ≈ A**, the drift is dominated by kernel/atomic ordering, not the RNG — which makes
  determinism-hardening (**B35**) the primary lever and reframes the write-up.
- A candidate may only be compared **D vs A** and **E vs B**. Cross-comparisons (D vs B) are invalid
  and were a real error source in earlier rounds.

---

## 5. Statistics and decision rules

1. **Unit of analysis:** a run. Report mean, std and **all pairwise values** for every metric.
2. **Uncertainty:** bootstrap over anchors (1,000 resamples) for PIP/ρ/J; report 95% intervals.
   Anchor-level bootstrap only — it does not replace seed-level replication.
3. **Paired comparisons:** arms A vs D share the seed list, so compare per-seed differences, not
   independent means.
4. **Non-inferiority:** retrieval must stay within **1% relative** of the raw baseline on nDCG@10 and
   Recall@100. Anything worse is a failure regardless of stability gain.
5. **Effect size:** require a **≥5% relative PIP reduction** (the frozen eligibility threshold), with
   ρ and Jaccard dropping by **≤0.01**, fidelity worsening **≤0.05** absolute, class-NN dropping
   **≤0.03**. Thresholds are toy-calibrated for the proxy and must be re-derived for stage R before
   any claim.
6. **Multiplicity:** the table lists every arm; no cherry-picking the best seed pair. A "win" must hold
   across all reported pairs, or be reported as "win on k of n pairs".
7. **Negative controls in every table:** collapsed embedding, global rotation, random landmarks,
   central landmarks. A metric that fails any of these is broken, not the method.

---

## 6. Frozen search constants (from `docs/protocol/PROTOCOL.md` §8)

Population **10** → survivors **5** → exactly **5 offspring per generation** → **5 generations per
block**. Search seeds disjoint from holdout seeds. The raw baseline appears in every generation's table.

---

## 7. Environment / reproducibility contract (paste into every run record)

Bitwise reproduction is only promised inside one pinned environment; this block is what makes the
record auditable (**S08**).

```
os, kernel, cpu, ram
python, numpy, scipy, torch, cuda, cudnn, gpu model, driver
cublas_workspace_config        (e.g. :4096:8)
torch.use_deterministic_algorithms, cudnn.deterministic, cudnn.benchmark
python/numpy/torch seeds, per-worker seeds, num_workers
code commit, data manifest hash, model checkpoint revision
command line, wall time, peak memory
output_sha256 of every saved matrix
noise floor: PIP/ρ/J range across B arm (same seed, fresh process)
```

Claim language tied to this block:
- **T2 (bitwise):** "identical output hash on the same build and hardware" — allowed, with the block.
- **T1 (statistical):** "geometry differences indistinguishable from the measured same-seed noise
  floor" — allowed anywhere.
- Anything cross-build, cross-GPU, or cross-CPU↔GPU: **not allowed** (**S07/S08**, and our own
  observation that sha256 differs across NumPy builds while metrics agree to ~1e-15).

---

## 8. What would falsify the project's hypothesis

The hypothesis under test: *ordinary sphere-encoder runs differ materially in geometry, and a method
can reduce that without hurting quality.* It dies if any of these hold:

1. **A ≈ B** (cross-seed spread no larger than replay spread) → there is no phenomenon to fix; the
   honest output is a measurement write-up.
2. **C ≈ A** → drift is backend ordering; a *method* cannot claim the fix, engineering can.
3. Every candidate that reduces PIP also loses >1% relative retrieval → the trade is real, and the
   contribution becomes "here is the cost curve", not "here is a win".
4. Gains vanish on holdout seeds → overfitting to the search seeds; reported as such.
5. The only effective arms are the published ones (**S26** rank regularisation, **S11** RKD,
   **S12/S13** variance-covariance) → our contribution is the *measurement harness*, and we say so.

---

## 9. Tables/figures a write-up would need (target list, no numbers yet)

1. **T1** Arm A vs B vs C: geometry metrics with intervals, per dataset — the phenomenon table.
2. **T2** Full comparator table: raw, controls, post-processing, landmarks, training-time baselines,
   our candidates — with guardrails and a "scope of evidence" column.
3. **T3** Retrieval non-inferiority: nDCG@10 / Recall@100 deltas vs raw with intervals.
4. **F1** PIP vs retrieval-delta scatter — the trade curve, with the non-inferiority band drawn.
5. **F2** Gram heat-map pairs: two seeds of the raw arm vs two runs of the same seed.
6. **F3** Spectrum / effective-rank and hubness distributions across arms (collapse + cone check).
7. **T4** Reproduction receipt: environment block, hashes, noise floor, commands.
