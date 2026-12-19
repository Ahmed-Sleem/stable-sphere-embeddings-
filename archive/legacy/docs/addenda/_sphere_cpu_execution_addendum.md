

## Fresh local raw baseline + method audit + GA cycle block (2026-12-19)
This was executed locally on CPU, per user request, with no actual neural encoder. Runner `/home/user/sphere_stability_cpu_genetic.py`; complete stdout `/home/user/sphere_stability_cpu_genetic.log`; machine-readable records `/home/user/sphere_stability_cpu_genetic_results.json`.

### Fixed challenge
Re-used the small fixed challenge in `landmark_15_method_screen.py`: 144 synthetic points, 20-D input, 12-D mock embeddings, 4 synthetic classes, 8 independent random-map/noise mock runs; fixed data-generation RNG seed 31 and per-run RNG seeds 100–107. All methods were evaluated on the same point identities, input data, mock runs, metrics, and reference. Metrics: cross-run pairwise Gram PIP, Gram Spearman rho, top-10 neighbor Jaccard, fidelity to known synthetic input Gram, class-neighbor precision. This directly tests an intentionally stochastic toy embedding generator; it is not a neural encoder and cannot verify the real raw generator.

Raw baseline over independent mock-run seeds: PIP 1.62159, rho .28943, Jaccard@10 .17098, clean-reference error 1.16586, class NN .31016. Reconstructing raw seed 100 on the same X/config/seed gave exact array equality (max abs diff 0; SHA-256 `098ac91487e7457529bac6f4451b3af410964ca4db69dcd3bdfbf88a01dc05ab`). This means this toy raw is unstable across deliberately different seeds yet exactly reproducible under a fixed seed. That is the distinction the real baseline must test.

### Re-screen of all 15 implemented historical fixed-matrix ideas
All 15 methods in `/home/user/landmark_15_method_screen.py` were freshly run on this same fixed challenge in the unified runner. All metrics are in JSON/log. For screening, eligibility used preregistered *toy-only* thresholds: ≥5% PIP improvement, rho and Jaccard drops no more than .01, clean fidelity worsening no more than .05, class NN drop no more than .03. The provisional top 5 by multi-metric utility were:
1. L9 leave-block-out anchor ensemble: PIP .34903; rho .95934; J@10 .77093; ref err .76837; class NN .34748.
2. L5 perturbation-uncertain landmarks: .33759; .96794; .77443; .91806; .33993.
3. L3 farthest-coverage landmarks: .33747; .96917; .78085; .93339; .35269.
4. L4 perturbation-stable landmarks: .33819; .96829; .77986; .96220; .34288.
5. L2 seeded-random landmarks: .33820; .96904; .78259; .98063; .34297.
Raw values above. The ranking prioritizes stability with quality guardrails; these are selected only from this one toy challenge. Note uncertainty-selected landmarks were not uniquely good; top-five margins are not inferential.

Excluded from the top five: L1 fixed-uniform landmarks (very close to L2, lower class precision); L6 multiscale (lower PIP but worse neighborhoods); L7 uncertainty-adaptive (worse PIP and class NN); L8 pair-reliability weighting, L10 capped trust region, N1 local rank skeleton, N2 shared PCA, N3 full-Gram tether, N4 perturbation ensemble, N5 Procrustes. Full exact metrics are stored in results. Procrustes correctly did not change Gram metrics. Old all-run consensus was not eligible as a single-run method; it collapses run outputs by construction.

### Five genetic generations
Used initial 10 configurations: the screen top five, each at alpha=.55 and alpha=.85. Retained top five and generated five offspring per generation, only by recombining/mutating genes of surviving families; no eliminated method family re-entered. Each generation evaluated 10 candidates against the same fixed mock runs and raw baseline. Complete parent configurations/scores are preserved in result JSON.
Final generation top-five configs and metrics (same order as above metrics):
1. Farthest coverage + perturbation-stable landmark blend, alpha=.99: PIP .39518, rho .95096, J@10 .73844, reference error .80240, class NN .36102.
2. Leave-block-out + uncertainty-landmark blend, alpha=.98: .41407, .94433, .72083, .75889, .35625.
3. Same L9+L5 pair, alpha=.97: .42926, .94007, .71019, .75847, .35694.
4. Farthest + perturbation-stable, alpha=.95: .45608, .93415, .70337, .79905, .35981.
5. L9+L5, alpha=.94: .47629, .92595, .68150, .75795, .35477.
All pass the toy eligibility thresholds; none should be considered a real model winner. G5 offspring tended toward high alpha, showing increasing tether strength reduces toy run variability. That may reflect the planted common reference, and must be checked on held-out synthetic conditions and actual training.

### Historical audit limitation
This common challenge covers the 15 method functions implemented in the landmark stability screen. It does **not** truthfully retest every old item in rounds 1–20, all round 14/19 pipelines, the previous genetic config family, or training-time methods (reference-geometry loss, anchor-neighborhood loss, two-view consistency, spectrum regularization, EMA, etc.) because those are distinct training implementations and no encoder is present. Their statuses and reasons are recorded in the main protocol/history; do not claim a universal all-history bake-off. To add the training-time candidates later, local CPU code needs a small trainable toy encoder implementing each loss under the same fixed benchmark, then the finalists move to Kaggle.

### Correct interpretation
The local experiment **does** demonstrate a toy target analogous to the user's concern: raw output geometry varies across independent random seeds on the same synthetic data, while the same seed reproduces exactly. It does not establish that the user's normal sphere encoder has the same level/type of instability. The result's broad improvements are synthetic and partly depend on a fixed reference derived from the challenge, so they are optimistically biased. Do not apply the toy ranking directly to production or call the candidates stable without qualification.
