# LITERATURE REVIEW — what is known about the geometry we are studying

Scope: the literature relevant to *same-model, cross-seed geometric stability of a sphere-constrained
text/document encoder*, plus the comparators any method in this space has to beat.
Evidence tags: **P** primary, **S** secondary, **V** verified number, **U** unverified. Every ID
resolves in `SOURCE_LEDGER.md`. Full texts were **not** read in this pass — see the maturity column.

---

## 1. Training text embeddings on the sphere is standard practice

**JoSE — Spherical Text Embedding (S01, P, NeurIPS 2019).**
Learns word *and* paragraph vectors of unit norm by Riemannian SGD (gradient followed by a retraction
back onto the sphere), with a max-margin / negative-sampling objective, and reports better clustering
and k-NN classification than Word2Vec, GloVe, fastText, SIF and Doc2Vec at d=100.

Consequences for us:
- "We keep embeddings on the unit sphere" is **not** a contribution. It is the default setting of a
  whole line of work and must be stated as the setting, not the idea.
- Post-hoc normalisation vs trained-on-sphere is an old distinction; both are legitimate but must be
  described accurately.
- **What it does not do:** no cross-seed comparison, no Gram/neighbour stability statistic, no
  replay test. The sphere is used for quality, never audited for reproducibility.

**SimCSE (S15, P, EMNLP 2021).** Contrastive fine-tuning with dropout as the only augmentation, on
normalised embeddings. Two facts we will reuse: (i) removing dropout collapses the representation —
so *collapse is a real, easily-triggered failure mode of any contrastive sphere*; (ii) alignment /
uniformity is the natural language for describing sphere health. Our collapse guardrail is therefore
not paranoia, it is the documented failure of the exact objective family we will train under.

**Alignment & uniformity (S14, P, ICML 2020).** Formalises the two properties and shows they can be
optimised directly. Provides the two cheapest sphere-quality numbers we can log every run.

**Anisotropy / whitening / flow (S17, S18, P).** Sentence embeddings occupy a narrow cone; whitening
(mean 0, covariance I, optional rank cut) or a normalising flow repairs it. Two implications:
(i) a whitening-style candidate is **prior art**, and (ii) any measured coordinate-space difference
may be partly a cone/anisotropy artefact rather than a semantic one — which is exactly why our
headline metric must be neighbourhood-based, not coordinate-based.

---

## 2. Embeddings are geometrically unstable, and aggregate metrics hide it

> **Full methodological breakdown in `INSTABILITY_EVIDENCE.md`** — per-study design (runs, k, dims),
> exact metric formulas, what "proven" means there, the seven things every study omits, and the
> corrected statistical object (the stability ratio **R**). The corrected problem statement itself is in
> `PROBLEM_FRAMING.md`. Read those two before reusing anything in this section.

This is the thread our question lives in.

| Source | What it establishes | What it does not |
|---|---|---|
| **S02** Wendlandt et al., NAACL 2018 (P, V) | Nearest-neighbour overlap is *the* stability statistic; even 100–200-occurrence words are often unstable; domain and POS dominate; instability reaches downstream tasks | Word embeddings only; no sphere constraint; no replay test; no modern transformer encoder |
| **S03** Schumacher et al., 2021 (P, V) | Two standard comparators: aligned cosine similarity + k-NN Jaccard; **accuracy stays stable while individual predictions change**; algorithm choice dominates | Graph node embeddings, not text; no probability-of-same-seed question |
| **S04** Wang et al., TKDE 2022 (P–) | Defines stability as nearest-neighbour invariance, studies downstream effect | Same domain limitation |
| **S05** KG-embedding instability, 2026 preprint (P, V) | Isolates **five** independent stochastic sources (init, triple order, negative sampling, dropout, hardware) and finds each of comparable magnitude; introduces `Space-Overlap@K`; reports aggregate MRR stable while top-10 neighbourhoods diverge (e.g. ~4.3/10 shared for RotatE on FB15k-237) | Knowledge graphs; not a proof for text encoders; preprint |
| **S06** Dimensionality vs stability, 2026 preprint (P, V) | Stability is non-monotonic in dimension and **does not** track downstream quality; 30 runs per cell | Node embeddings; preprint |

**The lesson set, which I adopt as the framing of the whole project:**

1. Geometry moves far more than accuracy does. Reporting only nDCG/accuracy is therefore not
   evidence of stability, and reporting only geometry is not evidence of usefulness. Both are needed.
2. Neighbourhood statistics (Jaccard at fixed k, overlap@K, hubness) are the community-standard
   instrument, not coordinate deltas — coordinates are only defined up to rotation.
3. Instability has *several* independent causes. A method that only fixes one (e.g. init) will look
   like a success in one arm and fail in another. Our five-condition design already encodes this;
   §3 of `BENCHMARKS_AND_METRICS.md` restates it as a measurement contract.
4. Dimension and rank are stability levers, so they must be *controlled*, not tuned per arm.

---

## 3. "Same seed ⇒ same bits" is false on GPUs — and the literature says so explicitly

**S07 / S16 (P–, numbers via S) — floating-point non-associativity.** CUDA kernels accumulate with
atomics whose completion order depends on thread scheduling. Reported consequence: with every seed
pinned, ~1,000 repeated training runs produced ~1,000 distinct weight sets, while losses agreed to
~1e-6 level drift. **This is the single most important constraint on our claims.**

**S08 — PyTorch's own contract (P, V).** Reproducibility is guaranteed only for the same code, same
build, same hardware, same run twice. Deterministic flags (`use_deterministic_algorithms(True)`,
`cudnn.deterministic=True`, `cudnn.benchmark=False`, `CUBLAS_WORKSPACE_CONFIG=:4096:8`) buy
run-to-run equality on one machine and *refuse* to run some ops for which no deterministic kernel
exists.

Consequences, now fixed as project rules:
- **Never** claim bitwise cross-seed or cross-machine equality.
- Promote "same seed ⇒ same sphere" to a **two-tier** target: (T1) *statistical* replay — distribution
  of geometry metrics indistinguishable from the run-to-run noise floor of the same build; (T2)
  *bitwise* replay — only inside one pinned environment, and only reported with the environment block.
- Any method that claims exact replay must first measure the machine's own noise floor with a no-op
  arm. Our local proxy already showed this empirically: metrics repeat to ~1e-15 while `output_sha256`
  differs across NumPy builds (internal record, S29).

---

## 4. How to compare two geometries without lying to yourself

| Tool | Invariant to | Blind to | Verdict for us |
|---|---|---|---|
| Pairwise relative Frobenius / PIP on Gram matrices (**our headline**, S29) | rotation, permutation? — **no**: Gram is rotation-*equivariant*, so PIP is rotation-invariant by construction; permutation of points **is** detected | which points moved; scale-free interpretation | headline *distance* metric, cheap, dimensionless |
| Gram **Spearman ρ** (our second metric, S29) | monotone rescaling of the whole Gram | anything rank-preserving | headline *rank* metric |
| **k-NN Jaccard @10 and @50** (S02, S03) | rotation; scale-invariant | magnitude of movement | headline *semantic* metric — the one reviewers will believe |
| **CKA (S09, P, V)** | orthogonal rotation, permutation, isotropic scaling | arbitrary linear maps; small-n bias | diagnostic only (as previously ruled) |
| **RV2 (S10, P, V)** | same as CKA, better small-n behaviour | same | preferred variant of CKA when anchors < ~200 |
| **Shesha (S25, P, pre-print)** | **nothing** — deliberately basis-dependent: split-half RDM correlation within one representation | cross-run differences by design; it measures internal redundancy of coordinates | interesting, **but not ours to claim**; optional third diagnostic |
| **Procrustes alignment** | rotation+scale, after optimal fit | the rotation freedom we explicitly *allow* | control only, never a headline (already ruled in `MAP.md` §11) |
| **Hubness skew `S_Nk` (S20, P, V)** | rotation, scale | — | guardrail: a collapse or a cone artefact can pass PIP/ρ/Jaccard while hubness explodes |

Two documented traps to state in the methods section:
- **S25** shows linear CKA can be 1.000 between two representations whose *internal* geometric
  stability differs completely (rotation into eigenbasis). So "CKA = 1" is not evidence of a stable
  sphere.
- **S20/S22** show consistency rises with intrinsic dimension and can be manufactured by pushing all
  points toward the mean (hubs). A method that shrinks everything toward a centre will score well on
  Jaccard and badly on hubness and retrieval — hence the mandatory hubness + retrieval guardrails.

---

## 5. What already exists as a *method* (novelty map — read this before brainstorming offspring)

| Family | Representative | Status |
|---|---|---|
| Sphere-trained embedding | **S01 JoSE** | standard |
| Contrastive sphere + dropout noise | **S15 SimCSE** | standard |
| Anisotropy repair by whitening / flow | **S17, S18** | standard |
| Rank / spectrum regularisation during training | **S26 Jung et al. 2024 (P, V)**: rank-reduction regulariser; SimCSE avg STS 80.90 → 84.19, seed std 1.40 → 0.33 | **published, peer-reviewed, reports seed variance — but IEEE Access is borderline Q1/JCR-Q2, not top-tier** |
| **Eigenspace / dispersion-aware representation regularisation** | **S35 REZE (ACL 2026 Long, P–)**: decomposes anchor–positive relations in an eigenspace, measures task-wise dispersion per eigencomponent, adaptive soft shrinkage; beats pre-finetuning variants and isotropy post-hoc methods | **the most recent top-tier method of this type — the bar for a "new mechanism" claim** |
| Symmetry accounting as the measurement frame | **S31 Git Re-Basin (ICLR 2023, P, V)**: seed picks the element of a permutation-equivalence class; after quotienting, solutions nearly coincide | establishes why Gram-based metrics are the correct quotient — and why the residual we measure is a *function-level* difference |
| Relational distillation (match pairwise/angular relations to a reference) | **S11 RKD, CVPR 2019** | standard; our "geometry tether" is this family |
| Variance + covariance / decorrelation regularisers | **S12 VICReg, S13 Barlow Twins** | standard; our "spectrum stabiliser" is this family |
| Landmark/Nyström subsampling; FPS; pivoted Cholesky | **S23, S24** — and **S23 proves pivoted Cholesky ≡ greedy FPS in the RKHS** | standard; "hybridising FPS with pivoting" is **not** new, it is the same rule |
| Hubness / concentration correction at query time | **S20, S21 (U)**, **S22** | standard |
| Geometry diagnostics for audits | **S09 CKA, S10 RV2, S25 Shesha** | crowded; diagnostics, not contributions |

**Honest conclusion.** At the ingredient level this project has **no** novel component available. Every
mechanism we could propose — whitening, pivoting, FPS, spectral power, rank regularisation, relational
distillation, variance/covariance terms, checkpoint averaging — is published. The only defensible
differentiator is the **question and the measurement discipline**, not the ingredient.

---

## 6. The gap (what this pass adds to the previous literature check)

The internal addendum (S30) recorded that no peer-reviewed study was found verifying same-seed
*sphere* geometry instability. This pass searched six additional angles and reinforces that, with
sharper edges:

1. **Cross-seed instability is documented for word (S02), node (S03, S04, S06) and knowledge-graph
   (S05) embeddings.** For *sentence/document encoders* the closest published work is **S26**, which
   reports **seed-to-seed standard deviation of STS performance** as a stability proxy. Performance std
   is not geometry: S03 and S05 both show performance can hold while geometry moves. A second, newer
   line attacks dispersion directly in training — **S35 REZE (ACL 2026)** — but also reports
   *performance* stability, not the geometry of the representation. Neither reports the same-seed noise
   floor. **Nothing found
   reports Gram-based or neighbour-overlap-based geometry across seeds of a sentence encoder.**
2. **Replay (same seed twice) is treated as a debugging nuisance, not a research object.** S07/S08
   document the mechanism and the ceiling; no study we found measures the *distribution* of
   same-seed geometry drift for a text encoder against a pinned environment, nor separates it from
   cross-seed drift. That separation is the cleanest open measurement in this area.
3. **The sphere constraint is never audited.** S01 and S15 both normalise, neither asks whether the
   sphere is where the *instability* lives (the norm is pinned, so all movement is angular). This is a
   structural reason to expect sphere geometry to behave differently from Euclidean embeddings — and it
   is untested.
4. **Metrics are borrowed, not adapted.** Every source uses either coordinate alignment (S02 old
   practice; criticised) or neighbour overlap. Nobody, in the sources searched, combines
   PIP/Gram-ρ with Jaccard **and** hubness **and** retrieval non-inferiority in one preregistered table
   with a collapse control.

Stated as a falsifiable question (the thing our tests exist to answer):

> **Q1.** For a fixed data set, fixed configuration and fixed seed, is the *distribution* of sphere
> geometry drift across repeated runs materially smaller than the drift across seeds — or is the
> within-seed noise floor of the same order as the between-seed spread?
>
> **Q2.** If between-seed spread dominates, does any training-time mechanism reduce it **without**
> moving retrieval quality beyond a 1% relative non-inferiority bound?
>
> **Q3.** If between-seed spread does *not* dominate, then the field's framing is wrong for sphere
> text encoders, and the honest write-up is a negative/measurement result.

Search terms used (record, so the "not found" claim is bounded): *spherical text embedding*; *seed
instability embeddings*; *stability node embeddings randomness*; *knowledge graph embedding seeds
instability*; *relational knowledge distillation*; *CKA representation similarity*; *float
non-associativity reproducibility deep learning*; *whitening sentence embeddings anisotropy*;
*pivoted Cholesky farthest point sampling*; *hubness nearest neighbour high dimension*; *SimCSE*;
*BEIR SciFact NFCorpus*; *sentence embedding rank analysis fine-tuning*; *geometric stability Shesha*;
*VICReg Barlow Twins*; *alignment uniformity hypersphere*; *word embedding instability Wendlandt*.

Not searched this pass (open): MTEB leaderboard details; the SPHERECAP/LIMIT line (arXiv:2508.21038);
Chinese/Japanese-language literature; the **citation graph of S26 and S35** (the highest-value remaining
search — a 2026 write-up reporting cross-seed *geometry* for sentence encoders would pre-empt our question);
whether kernel-whitening (S38) or Zipfian whitening (S39) has already been evaluated for stability.
Search terms added this pass: *Git Re-Basin*, *rogue dimensions*, *dimensional collapse*, *REZE*,
*seed dependence sparse autoencoders*, *TMLR reproducibility study dense retrieval*,
*ACL 2025 isotropy intrinsic dimension*.

---

## 7. Claims we may and may not make

| Claim | Allowed? | Why |
|---|---|---|
| "Sphere-constrained text embeddings are geometrically unstable across seeds" | Only with our own measurement, stated for our model/data/seeds | documented for other domains (S02–S06); not yet for this one |
| "Same seed reproduces the same sphere bit-for-bit" | **No** | S07, S08; our own replay shows differing sha256 across builds |
| "Same seed reproduces the same geometry within the machine's noise floor" | Yes, if we report the measured floor and the pinned environment | this is exactly T1 in §3 |
| "Our method is more stable than the baseline" | Only with paired arms, held-out seeds, and the guardrail table | eligibility rules already frozen (`docs/protocol/…`, `MAP.md` §11) |
| "Our method stabilises sentence embeddings" (general) | **No** | S26 and S35 already occupy that claim family; ours needs *geometry* plus a win at equal budget |
| "A dispersion-aware training regulariser is new" | **No** | S35 (ACL 2026) does exactly that, in an eigenspace decomposition |
| "Our embeddings are more stable" (no reference scale) | **No** | must be a change in a defined dispersion relative to the measured noise floor (`PROBLEM_FRAMING.md` §4) |
| "Small Gram changes mean the model changed" | Only after quotienting symmetries | S31; see the linear-algebra argument in `INSTABILITY_EVIDENCE.md` §2 |
| "Pivoted Cholesky × FPS hybrid is novel" | **No** | S23 proves they are the same greedy rule |
| "Whitening/pivoting/relational loss is our method" | **No** | S11–S13, S17, S18, S23, S24 |
| "CKA/RV/Shesha shows stability" | Only as a diagnostic | S09, S10, S25 |
