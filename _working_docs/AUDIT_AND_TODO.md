# AUDIT AND TODO — open gaps, risks and blockers

**Rule:** a gap is not closed without proof. Nothing is silently dropped. Last updated 2026-12-19
(session 2). Owner column = who can close it.

## A. Scientific blockers (the important ones)

| ID | Gap | Evidence of the gap | Owner | Next action |
|---|---|---|---|---|
| A1 | **No real sphere encoder exists in this repository.** Every result here is a synthetic CPU proxy. | `docs/protocol/sphere_geometry_stability_master_protocol.md` §2 "Blocked prerequisite" and §10; no training code under `code/` | User | Supply the generator code + pinned data/checkpoint (old `research_journey/paper_work/33_…py` and associated artifacts), or an equivalent runnable setup |
| A2 | The user's premise — "ordinary runs give different globes" — is **unverified** for a real encoder | Only one historical same-seed replay pair (SciFact, 512 anchors, ρ 0.9999993) exists; no independent-seed encoder repeats exist | Code + gatherer | Run the phenomenon-verification pilot (arms A/B/C) once A1 is closed |
| A3 | No candidate method has beaten raw under a fair guardrailed comparison | `results/json/landmark_genetic_search_results.json` holdout: raw `.33264/.88730/.77039` best; all evolved candidates slightly worse | Agent | Do not claim a method; redesign the selection rule only with user approval |
| A4 | Novelty is unestablished and probably low at ingredient level | `docs/protocol/sphere_geometry_stability_master_protocol.md` §"Novelty risk assessment"; `docs/addenda/_sphere_specific_literature_addendum.md` | Agent + user | Prior-art review with URLs before any novelty wording; no moat claimed from names |
| A5 | Kaggle portability of every current candidate is **unproven** — all five are post-processing proxies | protocol §"Literature and portability addendum" | Agent | Reformulate finalists as training-time mechanisms; validate on a small differentiable CPU sphere encoder first |

## B. Repository / evidence-hygiene gaps

| ID | Gap | Detail | Owner | Next action |
|---|---|---|---|---|
| B1 | `spherical_landmark_round8.py` is missing | Only `logs/spherical_round8.log` survives | User (if it exists) | Recover the script or mark round 8 as log-only evidence |
| B2 | `logs/spherical_round4.log` is invalid | Wrong metric (Gram matrices treated as feature vectors); only `spherical_round4_v2.log` is valid | — | Never cite the invalid log; noted in `code/README.md` |
| B3 | Round 18 produced no log | Its two identical JSONs (`results/json/replay_a.json`, `replay_b.json`) are the record | — | Keep as is |
| B4 | The 64 MB dossiers are Git-ignored | `archive/dossier/` is workspace-only; SHA-256 recorded in `docs/audits/2026-12-19_repo_reorg_and_replay_audit.md` | User | Say if they should be committed instead (repo would grow from ~15 MB to ~80 MB) |
| B5 | Bitwise replay is environment-pinned | Fresh rerun matched all metrics to 1e-15 but 6/10 output hashes differ across NumPy builds | — | Any bitwise claim must pin the exact wheel/LAPACK build |

## C. Rule-conflict items that needed a decision (recorded, not hidden)

| ID | Conflict | Resolution taken | Where recorded |
|---|---|---|---|
| C1 | `prompts/03_research/EXPERIMENT_CODE_MASTER_RULES.md` §5.1 says *do not* save result files (stdout is the record, files only for resume cache), while the archived project practice saved `*.log`, `*.json`, `*.csv` | Historical artifacts stay untouched (they are the record of past runs). **New** Kaggle experiment code follows the library rule: print everything, keep only a resume cache | `MAP.md` §11 (precedence), this file |
| C2 | `docs/protocol/landmark_genetic_workflow.md` fixes 10 candidates / top-5 / 5 generations; `docs/playbooks/ITERATIVE_CANDIDATE_SEARCH_PLAYBOOK.md` leaves population size and *k* open | Project file governs the numbers; the generic playbook governs validity, reporting sections, offspring mix and stopping rules | `MAP.md` §7 |
| C3 | Legacy dossier framing (trained capacity / temperature / clustering) vs current stability aim | Legacy = background only; one replay pair is the only directly relevant datum | `README.md` §1, `MAP.md` §2 |

## D. Records the research law asks for and this repo does not yet have

Mandatory three are now created (`_working_docs/AUDIT_AND_TODO.md`, `IMPLEMENTATION_LOG.md`,
`CHANGELOG.md`). Still recommended, still missing — each is a real gap, not a formality:

- [ ] `PROJECT_BRIEF.md` — one-page problem brief (scope, users, success criteria).
- [ ] `RESEARCH_QUESTION_AND_CLAIM_LEDGER.md` — every claim with status, artifact, limit, upgrade path.
- [ ] `RELATED_WORK_SOURCE_LEDGER.md` — source ID, DOI/URL, access date, exact use (the literature notes currently live inside the protocol and addenda).
- [ ] `DATASET_AND_SPLIT_MANIFEST.md` — blocked on A1 (no dataset/checkpoint pinned yet).
- [ ] `EXPERIMENT_REGISTRY.md` — can be seeded from `code/README.md` + `results/` once runs are real.
- [ ] `REPRODUCIBILITY_MANIFEST.md` — environment pinning for the future encoder runs.

## E. Scope notes (deliberately out of scope here)

- `prompts/01_engineering/`, `02_design/`, `05_business_and_study/`, and the Cyrkil `DESIGN_SYSTEM.md`
  are unrelated to this research project. They are kept because the user supplied the library as a
  whole, and are not applied unless a task needs them.
- `prompts/08_personal/` (Ahmed's profile, Q1 paper prompt) applies only when explicitly requested.
