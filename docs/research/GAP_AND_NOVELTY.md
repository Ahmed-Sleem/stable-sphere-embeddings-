# GAP AND NOVELTY

This is the file every genetic generation must read before proposing offspring, because the
ingredient space is exhausted (`LITERATURE_REVIEW.md` §5). The only thing we can still own is the
question and the discipline of answering it.

---

## 1. The gap in one paragraph

Cross-seed geometric instability is documented for **word** embeddings (**S02**), **node/graph**
embeddings (**S03**, **S04**, **S06**) and **knowledge-graph** embeddings (**S05**), and the
floating-point reason same-seed runs also differ is documented in **S07/S08**. For **sphere-constrained
text/document encoders** the closest published work reports only the *seed-to-seed standard deviation
of a downstream score* (**S26**: avg STS 80.90→84.19, std 1.40→0.33 — a rank-regularisation result,
not a geometry audit). In the sources searched, **no study reports Gram-based, neighbour-overlap-based
geometry for repeated seeds of a sphere-constrained text encoder, nor separates that spread from the
same-seed replay noise floor of the same pinned environment.** That separation is the gap.

## 2. Three honest paper shapes (decided by data, not by preference)

| If the data says… | The paper is… | Contribution claim |
|---|---|---|
| A ≫ B and a candidate reduces it without quality loss | **method paper** | a mechanism + a harness + a comparator table that includes S26 |
| A ≫ B and no candidate survives the guardrails | **cost-curve paper** | "stability is purchasable only at this price"; negative result, honest |
| A ≈ B or C ≈ A | **measurement/engineering paper** | the field's framing does not transfer to sphere text encoders / the drift is backend order |

All three are publishable. Only the first is a "method". Deciding this early is how we avoid inventing a
method for a problem that is not there.

## 3. Prior-art overlap score — mandatory per offspring

Score every offspring **before** it enters the population. Sum the highest row that applies.

| Overlap | Score | Meaning |
|---|---|---|
| Identical to a published mechanism (whitening, pivoting, FPS, RKD, VICReg, Barlow, rank reg., centering) | **3** | cull unless combined in a genuinely new *role* (e.g. used as a same-seed replay control) |
| A published mechanism applied to a new target (e.g. whitening used for cross-seed stability) | **2** | allowed only with the published arm as a direct comparator |
| A new combination whose parts are all published | **1** | allowed; must show the combination beats each part |
| A new mechanism, or a new invariant/measurement | **0** | allowed; almost certainly not achievable here — treat a claimed 0 as a red flag |

Cull rule (matches the playbook's "score prior-art overlap and cull the least-unique method"): each
generation, the highest-overlap offspring is removed **first**, even if its fitness is good. This keeps
the population from converging on re-implementations of **S01/S11/S12/S13/S17/S23/S26**.

## 4. What a defensible contribution must contain

1. **The measurement** — the A/B separation with intervals, on ≥2 datasets, in a pinned environment,
   with the noise floor printed next to it.
2. **The comparators** — every row of `BASELINE_CATALOGUE.md` that survives the owner's choice,
   including **S26** at equal budget.
3. **The guardrails** — retrieval non-inferiority, hubness, effective rank, collapse control.
4. **The receipt** — environment block, hashes, commands, what was skipped.
5. **The honesty statement** — which claims are T1 (statistical) and which are T2 (bitwise), and that
   no cross-build claim is made.

Anything less is a workshop note, not a result.

## 5. Standing open questions (do not re-derive from scratch)

1. Is the sphere *the* place where instability lives? The norm is pinned, so all movement is angular —
   a structural reason to expect different behaviour from Euclidean embeddings. Untested.
2. Does dimension/rank control (**S06**, **S26**) explain most of the cross-seed spread *before* any
   method is applied? Test this first; it is the cheapest explanation.
3. Is the drift concentrated in a few documents (hubs) rather than spread over anchors? If so the
   honest fix is per-document, not global.
4. Does the drift survive a frozen backbone (linear head only)? If yes, it is an optimisation artefact;
   if no, it is a representation-learning artefact. Very different papers.
