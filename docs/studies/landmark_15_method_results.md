# Landmark-focused spherical stability: 15-method CPU screen

**Date:** 2026-12-19. **Status:** exploratory synthetic proxy test only. None is novelty-cleared; no neural encoder was trained.

## What you asked for

I made **10 landmark-based variations** plus **5 other methods**, screened all 15 on the same synthetic data and eight independent mock embedding runs, then selected a balanced top five. The screen measured cross-run geometry error (PIP; lower is better), Gram correlation and neighbor overlap (higher is better), closeness to the shared toy reference (lower is better), and same-class top-10 neighbor precision (higher is better).

## Best five (balanced for repeatability and retaining useful geometry)

| Rank | Method | Simple explanation | PIP error ↓ | Gram ρ ↑ | Neighbor overlap@10 ↑ | Same-class NN precision ↑ | Complexity for a future training implementation |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | **Farthest-Coverage Landmark Tether (FCLT)** | Select a small, spread-out, fixed anchor set; train each run to preserve its similarities to those anchors. | **0.338** | **0.969** | **0.781** | 0.353 | Per batch roughly `O(B·m·d)`; one-time greedy anchor selection about `O(N·m·d)`; store `O(Nm)` anchor relations. |
| 2 | **Leave-Block-Out Landmark Ensemble (LBLE)** | Make several small anchor sets, leave each block out once, and average the resulting reference maps. This reduces dependence on one lucky anchor choice. | 0.349 | 0.959 | 0.771 | 0.348 | `S` anchor sets: about `O(S·B·m·d)` if all computed per step; precompute references to keep training overhead lower; storage `O(S·m²)` for anchor kernels. |
| 3 | **Multi-Scale Landmark Tether (MSLT)** | Use small, medium, and larger anchor sets together so both local and broad geometry matter. | 0.500 | 0.914 | 0.672 | **0.356** | Per batch `O(B·(m₁+m₂+m₃)·d)`; reference build has several small kernel inversions. |
| 4 | **Perturbation-Ensemble Reference (PER)** | Build the shared target by averaging reference geometry across small training-only input perturbations, then tether runs to that robust target. | 0.661 | 0.837 | 0.569 | **0.366** | Reference setup `O(J·N·d)` plus training tether; `J` perturbations are a one-time precompute, not repeated per optimizer step. |
| 5 | **Uncertainty-Adaptive Landmark Tether (UALT)** | Use stronger tether only for documents whose current neighbor distribution is uncertain. | 0.442 | **0.951** | 0.758 | 0.331 | Base `O(B·m·d)` plus per-row uncertainty calculation `O(B·m)`; low-to-moderate overhead. |

**Why this ranking?** FCLT and LBLE were the strongest stable/controlled landmark variants; MSLT retained the best class-neighbor score among those; PER had the strongest class-neighbor score overall but weaker stabilization; UALT offered strong stability but lost some neighborhood quality. The toy’s source-reference class-neighbor precision was 0.364, so no candidate should be called a quality improvement based on these values.

## All 15 screened methods

| ID | Method | Family | PIP error ↓ | Gram ρ ↑ | Overlap@10 ↑ | Ref error ↓ | Class NN precision ↑ |
|---|---|---|---:|---:|---:|---:|---:|
| L1 | Fixed uniform landmarks | Landmark | 0.338 | 0.968 | 0.783 | 0.997 | 0.336 |
| L2 | Seeded random landmarks | Landmark | 0.338 | 0.969 | 0.783 | 0.981 | 0.343 |
| L3 | Farthest-coverage landmarks | Landmark | **0.338** | **0.969** | 0.781 | 0.933 | 0.353 |
| L4 | Perturbation-stable landmark selection | Landmark | 0.338 | 0.968 | 0.780 | 0.962 | 0.343 |
| L5 | Perturbation-uncertain landmark selection (stress control) | Landmark | 0.338 | 0.968 | 0.774 | **0.918** | 0.340 |
| L6 | Multi-scale landmark tether | Landmark | 0.500 | 0.914 | 0.672 | 0.679 | 0.356 |
| L7 | Uncertainty-adaptive landmark tether | Landmark | 0.442 | 0.951 | 0.758 | 1.094 | 0.331 |
| L8 | Pair-reliability weighted tether | Landmark-inspired | 1.234 | 0.513 | 0.295 | 0.883 | 0.345 |
| L9 | Leave-block-out landmark ensemble | Landmark | 0.349 | 0.959 | 0.771 | 0.768 | 0.348 |
| L10 | Capped anchor trust region | Landmark | 1.633 | 0.286 | 0.172 | 1.170 | 0.312 |
| N1 | Local rank-skeleton tether | Non-landmark | 0.877 | 0.634 | 0.532 | 0.956 | 0.363 |
| N2 | Shared PCA subspace + run residual | Non-landmark | 1.197 | 0.575 | 0.340 | 0.905 | 0.350 |
| N3 | Full-Gram reference tether (old control) | Non-landmark | 1.185 | 0.543 | 0.318 | 0.851 | 0.346 |
| N4 | Perturbation-ensemble reference | Non-landmark | 0.661 | 0.837 | 0.569 | 0.597 | **0.366** |
| N5 | Procrustes coordinate gauge | Non-landmark | 1.622 | 0.289 | 0.171 | 1.166 | 0.310 |

Controls: ordinary independent runs scored PIP error 1.622, Gram ρ 0.289, overlap 0.171, and same-class neighbor precision 0.310. The old all-runs Gram consensus achieved zero disagreement by construction because every run was replaced by the same ensemble output; it is not a single-run method and costs multiple trainings.

**Screen warning:** L1–L5 look almost tied because this toy uses only 8 landmarks in a 20-D input geometry and a shared reference. That is a property of this chosen synthetic design, not evidence that all landmark-selection schemes are equivalent. The next test must vary dataset seed, anchor budget, geometry, and noise.

## The 10 landmark variations in plain language

1. Fixed evenly spaced document IDs: simplest deterministic anchor baseline.
2. Random but fixed anchor sample: tests if a fixed RNG sample is enough.
3. Farthest-point coverage: spreads anchors across the sphere.
4. Select anchors whose relations stay stable under tiny training-only perturbations.
5. Select unstable anchors instead: stress test to see whether reliability selection matters.
6. Multiple anchor scales: local plus global structure.
7. Per-document uncertainty controls tether strength.
8. Pairwise reliability weights relations by perturbation consistency.
9. Leave-block-out ensemble reduces reliance on a single anchor subset.
10. Trust-region cap limits movement toward the target; it failed in this toy, likely because its cap was too restrictive, so do not advance without redesign.

The five other methods were: (N1) local neighbor-rank skeleton; (N2) shared PCA subspace with run-specific residual; (N3) full Gram tether; (N4) perturbed-reference ensemble; and (N5) Procrustes coordinate alignment. Procrustes is a critical control: it changes coordinates, not the intrinsic Gram geometry, so it should not solve genuine geometry instability.

## Novelty reality check

“Use landmarks” is **not novel by itself**. Relative/anchor representations already express examples by similarity to shared anchors [1], and anchor choice/coverage methods are established. Nyström landmark approximation and farthest-point coverage are also prior methods; landmark selection can affect approximation quality and numerical stability [2]. Learned-anchor relative representations are also an active direction [3].

Therefore, FCLT/LBLE/MSLT/UALT are **newly formulated candidates for this project**, not claims of first-ever methods. A credible contribution would need to be the specific training rule plus evidence that it improves geometry replay/stability over ordinary fixed-seed, independent-seed, standard relational-distillation, and simpler anchor baselines while preserving retrieval quality. A focused literature review and citation-chain check are still required before any novelty wording.

## Which old experiments can go into the eventual paper?

| Old project item | Use | Why / limit |
|---|---|---|
| One SciFact same-seed replay, 512 anchors (handoff-reported Gram correlation ≈0.99999934; max absolute error ≈0.000245) | **Direct preliminary baseline/motivation** | One pair, one configuration/runtime. Keep its limitation next to the number. |
| Historical 57-job DA/cluster comparison | **Related context only** | Cross-seed clustering outcomes, not fresh encoder geometry replay. |
| Frozen-vector seedx pilot and earlier DA/spherical k-means | **Possible downstream control** | These cluster already-generated vectors; not evidence that an encoder-generated globe is stable. The uploaded pilot was partial. |
| K1–K6, TREP-1, G12/G3, Part 17, other capacity/retrieval lines | **Background only, usually separate** | Different questions, objectives, data or endpoints. Do not pool them as stability evidence. |

On the supplied record, **one old result** directly fits the new claim. Related old runs can strengthen context and help choose baselines, but they do not replace the new matched experiment.

## CPU test receipt and limitations

- Script: `/home/user/landmark_15_method_screen.py`
- Command: `python landmark_15_method_screen.py` — exit code 0.
- Environment: NumPy/SciPy CPU; PyTorch is not installed here.
- Data: 144 synthetic points, 20 input dimensions, 12-D output, four generated groups, eight independently randomized linear-map outputs.
- All 15 methods were run; output is printed by the script. No paper/results were edited.
- Critical limitation: these are output-space transforms/proxies; **no neural model was trained**. The common synthetic reference is available by construction, so tether results overstate what a noisy or biased real reference might achieve.

## Recommended next test before Kaggle code

Run a stronger CPU screen over at least 10 independently generated toy datasets: change data seed, cluster overlap/imbalance, dimensions, anchor budgets (4/8/16/32), and perturbation/noise. Use one frozen reference per synthetic dataset. Select methods on half the toy conditions, evaluate on untouched toy conditions, and report both geometry stability and semantic-neighbor quality. Then carry no more than two finalists—FCLT and LBLE, with MSLT as the simple fallback—into the real encoder pilot. Use the same compact encoder/data/settings and paired seeds; schedule one independent training job per T4, balanced across both GPUs. Do not claim novelty or effectiveness from this proxy screen.

For final code, follow the supplied one-cell Kaggle research rules: verify current Kaggle runtime/quotas first; config at top; deterministic mode that fails loudly if unsupported; complete RNG/manifest control; two balanced GPU workers; job-level atomic resume cache; stdout full results; smoke, time-budget, and resume checks. Benchmark one paired job before scaling.
