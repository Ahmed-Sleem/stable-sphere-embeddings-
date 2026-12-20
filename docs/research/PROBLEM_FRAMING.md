# PROBLEM FRAMING (corrected 2026-12-19)

This file supersedes the informal framing in `README.md` §2 and is the framing any new method, test or
report must use. Evidence: `INSTABILITY_EVIDENCE.md`. Sources: `SOURCE_LEDGER.md`.

---

## 1. The problem, in one sentence

> **For a sphere-constrained text encoder trained on fixed data with a fixed configuration, how much of
> the run-to-run variation in the *representation's own geometry* survives after quotienting every known
> symmetry — and can a training-time mechanism reduce that residual without changing what the
> representation is good for?**

Three words carry the weight: *survives* (symmetries removed), *residual* (not coordinates),
*without changing* (non-inferiority, not a trade we hide).

## 2. What the problem is **not** (each of these has burned this project or the field)

| Not this | Why |
|---|---|
| "The embedding matrix differs between runs" | Coordinates are convention. Rotation, reflection and hidden-unit permutation are free; Git Re-Basin shows the seed largely selects *within* a functional equivalence class (S31). |
| "Same seed gives the same vectors" | False on GPUs by construction — atomic accumulation order (S07, S08). Bitwise equality is an environment property, not a modelling achievement. |
| "Procrustes distance between runs is large" | Aligning first *removes* exactly the freedom we allow, and it is not comparable across dimensions. Diagnostic only (S03). |
| "CKA < 1, so it is unstable" | CKA = 1.000 can coexist with total internal rearrangement; rotation invariance makes it blind to what we care about (S25). |
| "Our method is more stable" | Unfalsifiable without a reference scale. Must be stated as a change in a defined dispersion relative to a measured noise floor (§4). |
| "Stability = accuracy did not drop" | The opposite is documented: accuracy is stable while per-item predictions change substantially (S03, S05). Accuracy is a guardrail, never evidence of stability. |
| "A deterministic post-processor is a stabilised generator" | Post-processing frozen vectors is a different object of study; it is in the project's do-not list. |

## 3. The four layers any claim must specify

A statement like "embeddings are unstable across seeds" is under-specified until it names all four:

1. **Source** — which randomness? initialisation · data order · negative sampling · dropout · kernel
   ordering · hardware. Each induces comparable dispersion separately (S05); a method must say which it
   addresses.
2. **Instrument** — which metric, at which k, on how many anchors, with which preprocessing. Metrics
   disagree (S02/S03 vs S32 vs S25); the instrument is part of the claim.
3. **Reference scale** — the same-seed noise floor W. Without it, "large" is an adjective, not a
   measurement.
4. **Consequence** — what happens to retrieval/semantics. Stable-but-useless is a real outcome (S33).

Our protocol already fixes all four; this file makes the requirement explicit so no future candidate can
quietly change one of them.

## 4. The corrected quantity: stability ratio **R**

```
W  = within-seed dispersion   (arm B: same seed, fresh processes, identical config)
S  = between-seed dispersion  (arm A: different seeds, identical config)
R  = S / W          on a fixed metric (PIP, Gram-ρ, Jaccard@k), on fixed anchors
```

- `R ≈ 1` → the seed adds nothing beyond numerical noise. **The phenomenon does not exist here**, and
  the honest output is a measurement/negative result.
- `R ≫ 1` (target evidence: `R ≥ 2` with a bootstrap CI excluding 1) → the premise holds at the
  function level, and a method write-up is justified.
- A method's claim: **reduce S at fixed W, subject to** retrieval non-inferiority ≤1% relative,
  effective rank unchanged, hubness unchanged, Jaccard not sacrificed for PIP.

Why this is better than "is it unstable":
it has a **null value**, it is **comparable across papers** (once W is published), and it forces the
field-standard omission — nobody in S02–S06 measured W — into the open.

## 5. Why the object is the *function's* geometry, not the weights

`G = XXᵀ` is a complete invariant of the anchor configuration modulo orthogonal transformation. Hence:

- symmetries the seed is known to explore (hidden-unit permutation, output rotation) are **invisible**
  to `G` by construction;
- any dispersion measured in `G` is therefore a difference in what the network *computes* on the
  anchors, not in how it stores it.

This is the project's strongest conceptual claim and it is cheap to defend: one line of linear algebra,
plus the observation that the two known symmetry groups act trivially on `G`. It also settles the
"you just rotated it" objection pre-emptively, which is the most common rejection reason for
reproducibility papers.

## 6. Target argument shape: **method write-up** (owner's decision, 2026-12-19)

Fixed. Therefore the project must eventually produce:

1. a **mechanism** that reduces `S` (or `R`) at equal budget, stated in terms of which source (§3.1)
   it attacks;
2. **evidence** that it is not a definitional trick: rank, hubness and retrieval unchanged;
3. a **comparison against published stability mechanisms at equal budget**, minimum: rank
   regularisation (S26), eigenspace/relation regularisation (S35 REZE, ACL 2026), relational
   distillation (S11), variance–covariance regularisation (S12/S13), standardisation/whitening (S17,
   S32);
4. an **ablation** isolating which part of the mechanism does the work;
5. the **measurement harness** (arms A–E, R, W) that made the claim checkable in the first place.

A method write-up that omits (3) will be rejected on the grounds that the mechanism is a known one; that is
the concrete risk recorded in `GAP_AND_NOVELTY.md` §3.

## 7. Terminology (mandatory glossary — the words are contested)

| Term | Use it for | Do **not** use it for |
|---|---|---|
| **cross-seed stability** | our quantity: dispersion across seeds at fixed config | feature-split consistency (S25) |
| **replay / reproducibility** | same seed, fresh process, same build (T1/T2 in `BENCHMARKS_AND_METRICS.md` §7) | cross-seed claims |
| **geometry** | the Gram / neighbourhood structure on the anchors | raw coordinates |
| **geometric stability** | **taken** — Shesha's within-representation, basis-dependent quantity (S25) | our cross-seed quantity |
| **robustness** | invariance to input perturbation (noise, paraphrase) | seed variation |
| **sensitivity** | response to hyperparameters | seed variation |
| **collapse** | rank deficiency, complete or dimensional (S33) | any decrease in dispersion |

Mixing these is how a write-up gets three reviewers and four different objections.

## 8. What would force a re-framing (keep these visible)

1. **R ≈ 1** → premise false → measurement/negative write-up.
2. **Drift dominated by arm C** (same seed, nondeterministic kernels) → the object is the *runtime*,
   not the method; the contribution becomes engineering (S07, S08).
3. **Dispersion concentrated in a handful of documents/hubs** → the right intervention is per-document
   or retrieval-side, not a global training objective.
4. **Dispersion explained by effective rank alone** → rank control is the mechanism (S33, S26), and our
   method must be positioned as a refinement of that, not as a new axis.

Each of these is a *finding*, not a failure. They are recorded here so that the project cannot drift into
building a method for a phenomenon it has not measured.
