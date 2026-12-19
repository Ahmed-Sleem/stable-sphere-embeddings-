# Sphere Embedding Stability — Complete Working Bundle

This archive gathers the user-provided research inputs and prompts, project scripts and files created/updated during the work, genetic-search artifacts, benchmark/test outputs, method history, and literature/protocol notes.

## Contents
- `original_inputs/`: user-supplied source archives and handoff/results files, preserved as provided.
- `prompts/user_supplied_prompts/`: extracted full prompt collection from the supplied prompts archive.
- `project_files/`: project code, logs, result JSON/CSV, protocols, method histories, and research addenda from the workspace.

## Research state / important interpretation
- The question is specifically sphere-embedding stability. Literature review did not verify published same-seed geometric instability for an actual sphere-trained text/document model.
- Local synthetic/CPU results are indications and logic checks, not evidence about the actual sphere model.
- The five initial methods are preserved as the starting population; methods in local screens are currently post-processing proxies, not model-integrated solutions or guaranteed Kaggle transfers.
- No new genetic-search round was started after the literature/reasoning review.
- Future genetic rounds must score prior-art overlap and archive/cull the least-unique method each generation regardless of performance. Keep method integration status explicit.
- The actual next validation is repeated training of the real sphere generator on fixed data/settings, varying training seeds; separately replay identical seed/settings. Compare Gram geometry, neighborhood overlap, task quality, and embedding quality.

## Principal files
- `project_files/sphere_stability_master_protocol.md`
- `project_files/sphere_stability_cpu_genetic.py` and matching `.log` / `_results.json`
- `project_files/landmark_genetic_workflow.md`
- `project_files/landmark_algorithm_history.md`
- `project_files/_sphere_specific_literature_addendum.md`
- `project_files/seeded_spherical_stability_research.md`
- `project_files/landmark_genetic_search.py` and matching results/log

Original input archives are retained rather than silently replacing them with edited derivatives.
