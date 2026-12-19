# Landmark method genetic-search protocol (mandatory before future runs)

> Current project source of truth for the user's actual generator stability problem: `/home/user/sphere_geometry_stability_master_protocol.md`. Read it and `/home/user/landmark_algorithm_history.md` before each cycle. This older document governs genetic-loop mechanics; it does not establish generator stability. Do not interpret fixed-matrix post-processing as an encoder test.

## User's workflow (do this literally)
A. Begin with 10 method candidates.
B. Test all 10 against fixed external baselines.
C. Rank candidates, keep the top 5 (elitism), discard the other 5 from the active population.
D. Improve only those five: mutate parameters, combine compatible rules, and create offspring informed by failures/literature.
E. Add five offspring to the five survivors; test the resulting 10 again.
F. Repeat for five generations per work block. Keep a complete archive of all tested methods/results, but show the user only the active top five plus explicit baseline rows at the end of each progress response.

## Baseline policy
- Raw spherical embeddings are always evaluated as the no-op comparator.
- Random/central landmarks are always evaluated as simple selector comparators.
- Baselines are controls and do not vanish when an evolutionary candidate is dropped. Their table positions reflect measured performance; do not imply they are below a candidate unless metric evidence supports it.
- If all candidates lose to raw, put raw above them. If a candidate is better than the baseline under the pre-registered criteria, place it above that baseline.

## Fair-test protocol and safeguards
- Fixed deterministic synthetic benchmark for development: mixture, vMF-like, low-rank and uniform spherical geometries; mild, strong, anisotropic and outlier drift. Train/calibration documents and evaluation documents are disjoint. Use fixed benchmark seed set for each generation so generation comparisons are paired.
- Holdout validation is disjoint from seeds used for method search; do not select parameters on the final holdout.
- Primary geometry measures: pairwise Gram/PIP disagreement, Gram rank correlation, top-10 neighbor overlap. Guardrail measures: clean-geometry fidelity, class-neighbor precision where labels are meaningful, landmark count/compute, finite/unit norms.
- Do not let lower PIP alone win; consensus collapse and lossy rank reduction can improve agreement while destroying geometry.
- Pre-register eligibility: no material regressions in rho, neighbor overlap, clean fidelity, class-neighbor utility, or runtime/representation cost. Report all metrics and paired uncertainty. If no offspring beats its parent/baselines safely, retain the parent/no-op; don't force a “winner.”
- Exact fixed-seed replay is a separate requirement. Compare ordinary same-seed deterministic baseline too; deterministic replay alone does not establish method advantage.
- Current workspace lacks genuine encoder matrices/training code. Synthetic screens are only a proxy and must never be presented as encoder validation.

## Genetic population representation
Each candidate records: selector, count/stopping rule, Nyström form, spectral power/gate, and block/multiscale operations. Every name maps to frozen code and config/hash. Copy elite configs unchanged; generate exactly five documented offspring by changing/merging one or two genes from selected parents. Deduplicate configurations. Record parent IDs and mutation rationale.

## Reporting format
- At end of every user-facing progress response: one sorted table with the five active candidates and baseline controls positioned at their actual measured ranks. Clearly distinguish baseline rows from evolutionary slots.
- Include a separate column for same-data/same-settings repeated-run stability (e.g. exact replay hashes or metric variation), and another for independent-seed/changed-data robustness. Do not confuse deterministic replay with geometry improvement or claim a baseline is unstable without measurements.
- Before every work block, reread `/home/user/sphere_stability_master_protocol.md`, this protocol, and `landmark_algorithm_history.md`. User's methodological notes apply to new methods; continue the ordinary five-generation genetic cycles when the user asks to resume. Do not start cycles when explicitly told not to.
- Novelty is a required selection axis: research and score every candidate against prior art. At each generation cull the least unique/most overlapping method even if it performs well; archive it, and do not let a renamed parameter mix count as novelty. Only model-integrated sphere methods advance; post-processing-only proxies cannot be treated as seamless Kaggle candidates.
- Audit archived prior methods before each new search so promising excluded methods (including Round 14 and Round 19 guarded pipelines) are considered for matched inclusion. Preserve old evidence; compare ranks only under a matched protocol.
- Preserve full round-by-round candidate pool, eliminated candidates, mutations, scores, and failures in `landmark_algorithm_history.md` and this workflow log. Never rewrite old results silently.
- No “perfect” claim; state synthetic/real evidence scope.
