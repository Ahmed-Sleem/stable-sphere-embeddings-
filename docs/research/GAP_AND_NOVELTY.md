# GAP AND NOVELTY

Rewritten 2026-12-19 after the deep evidence pass. Every genetic generation must read this before
proposing offspring: the ingredient space is exhausted (`LITERATURE_REVIEW.md` §5), the framing is fixed
(`PROBLEM_FRAMING.md`), and the bar is top-tier Q1 (`SOURCE_LEDGER.md` → venue tiers).

---

## 1. The gap, restated with the corrected framing

Cross-seed geometric instability is documented for **word** (S02), **node** (S03, S04, S06) and
**knowledge-graph** (S05) embeddings. Every one of those studies shares the same blind spot: **none of
them measures the same-seed replay floor**, so "instability" is never expressed relative to the noise
floor that floating-point ordering imposes anyway (S07, S08).

For **sphere-constrained text encoders** the picture is:

- **S26** (IEEE Access 2024) reports seed-to-seed **performance** std for sentence embeddings — not
  geometry; borderline venue tier.
- **S35 REZE** (ACL 2026 Long) attacks dispersion **in training** via eigenspace relation regularisation
  — top-tier, and it reports stability of performance on shifted domains, not cross-seed geometry.
- **S25 Shesha** (preprint) measures a *different* stability: within-representation, feature-split,
  deliberately basis-dependent.
- **S34** (workshop) shows seed dependence can be structured — irreproducible latents inside reproducible
  subspaces — for sparse autoencoders, not text embeddings.

**So the gap is not "nobody noticed embeddings vary".** The gap is:

> **(a)** no study expresses cross-seed dispersion relative to a measured same-seed noise floor;
> **(b)** none does it for the Gram/neighbourhood geometry of a sphere-constrained text encoder;
> **(c)** none separates the known symmetries (S31) from the residual, so coordinate noise and function
> divergence are not distinguished; and
> **(d)** no mechanism has been shown to reduce that residual at equal budget without a rank or
> retrieval cost.

## 2. argument shape: **method write-up** — fixed by the owner (2026-12-19)

Therefore:
- the project must produce a **new mechanism**, not a measurement write-up;
- the mechanism must **beat the state of the art**, not merely beat raw;
- the measurement harness (arms A–E, `R`, noise floor) is the *supporting* contribution, not the whole
  write-up.

The three-way choice in the previous version of this file is closed.

## 3. Prior-art overlap score — mandatory per offspring (updated)

Score every offspring **before** it enters the population; sum is the highest applicable row.

| Overlap | Score | Examples from the literature | Action |
|---|---|---|---|
| Identical to a published mechanism | **3** | whitening (S17), standardisation (S32), pivoted Cholesky ≡ FPS (S23), RKD-style relational loss (S11), VICReg/Barlow (S12, S13), rank regularisation (S26), eigenspace dispersion shrinkage (S35), centering | cull first |
| Published mechanism, new target or new role | **2** | e.g. whitening applied *to reduce cross-seed dispersion* rather than to fix anisotropy; rank control used as a *dispersion* tool | allowed only with the published arm as a direct comparator |
| New combination of published parts | **1** | two mechanisms with an ablation isolating each | allowed; must beat each part alone |
| New mechanism or new invariant | **0** | — | treat a claimed 0 as a red flag; expect 1–2 |

Cull rule unchanged: each generation removes the highest-overlap offspring first, even if its fitness is
best. With (S35) now in the record, "dispersion-aware training regulariser" scores **3**, and so does
"eigenspace shrinkage".

## 4. What a new mechanism has to satisfy to count (the Q1 bar)

1. **Beat a top-tier comparator at equal budget.** Minimum table: **B38 REZE (S35)** and **B30 rank
   regularisation (S26)**, plus at least one of B31–B33. Beating only B00 (raw) is not a result.
2. **Name the source it attacks** (`PROBLEM_FRAMING.md` §3): initialisation, order, negatives, dropout,
   kernel ordering, or "all of the above".
3. **Move `R`, not adjectives.** Report `S`, `W`, `R` per metric with bootstrap intervals.
4. **Pay no hidden price.** Retrieval ≤1% relative loss, effective rank unchanged, hubness unchanged,
   Jaccard not traded for PIP.
5. **Ablate every part.** A mechanism whose gain disappears when one term is removed was that term.
6. **Differentiate on the axis nobody has claimed:** cross-seed *geometry* of a *sphere-constrained*
   encoder, after quotienting symmetries, relative to the replay floor. That is the only unclaimed
   sentence in the space — everything else is taken.

## 5. Honest expectation (state it in the write-up's limitations, not in the abstract)

Given S31 (symmetry) + S33/S26 (rank) + S35 (dispersion-aware regularisation) + S07/S08 (numerical
floor), the most likely outcome is:

- the effect is real but **smaller than the field's rhetoric**, and a large part of it is rank and
  rogue-dimension movement (S32, S33);
- the best mechanism is a **narrow, well-ablated** regulariser that reduces *one* source's contribution;
- the write-up's value is that the number `R` finally exists, plus a mechanism that moves it without cost.

A negative or "small effect" result is acceptable **as long as the method write-up's mechanism is still
shown to beat the top-tier comparators on the defined quantity**. If it does not, the honest fallback is
the cost-curve/measurement write-up, and that decision is made from data, not preference.

## 6. Standing open questions (unchanged, re-prioritised)

1. Is the sphere *the* place where instability lives? (norm pinned → all movement is angular; untested)
2. Does rank/dimension control explain most of the dispersion **before** any method is applied?
   (S26, S33, S06) — test this first; it is the cheapest explanation.
3. Is dispersion concentrated in a few documents (hubs) rather than spread over anchors?
4. Does it survive a frozen backbone (head only)? Optimisation artefact vs representation artefact.
5. **New:** is the dispersion structured as subspace ambiguity (S34)? If yes, a subspace-level mechanism
   could reduce `R` while leaving point-level Jaccard untouched — a real mechanism, but one that must be
   shown not to be a definitional trick.
