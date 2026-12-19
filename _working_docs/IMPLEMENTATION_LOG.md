# IMPLEMENTATION LOG

Chronological, evidence-only. Every entry names the command run and the observed result, per the
failure-avoidance playbook's receipt standard. Append; never rewrite an earlier entry.

---

## 2026-12-19 · session 1 — archive intake, first organisation, replay re-check

Branch `arena/5cfdf11e-stable-sphere-embeddings` from `86ae986`.

**Commands and results**

| Command | Observed result |
|---|---|
| `unzip -l Archive.zip` | 3 real files + `__MACOSX/`; total 26,287,461 B |
| `unzip -l ALL_EXPERIMENTS_EVIDENCE_CODE_AND_PREVIOUS_PAPER.md.zip` | nested archive; 1 payload of 52,492,400 B |
| `unzip` both, `rm -rf __MACOSX`, `rm Archive.zip` + nested zip | 2 zips deleted as instructed; payloads kept |
| `git mv project_files/* …` | 77 files into `docs/`, `code/`, `logs/`, `results/`; `project_files/` removed |
| `python3 landmark_15_method_screen.py` | exit 0; output **identical** to `logs/sphere_stability_proxy_audit.log` (raw baseline PIP `1.6215926835684429`) |
| `python3 sphere_stability_cpu_genetic.py` | exit 0; all metrics within 1e-15 of the archived JSON, same ranking and G5 survivors; **6/10 `output_sha256` values differ** (NumPy 2.4.6 vs 2.3.5) |
| `bash code/run_local.sh landmark_15_method_screen` | exit 0; symlink shim works |

**Files created:** `README.md`, `MAP.md`, `code/README.md`, `code/run_local.sh`, `.gitignore`,
`docs/audits/2026-12-19_repo_reorg_and_replay_audit.md`; one dated block appended to
`docs/protocol/sphere_geometry_stability_master_protocol.md`.

**Files modified:** none of the archived docs/logs/results.

**Commit:** `4c314ff`, pushed to the session branch.

---

## 2026-12-19 · session 2 — new uploads studied and integrated

**Inputs added upstream by the user:** commit `151bd41` on `main` (97 files, the general agent /
research prompt library) plus two files attached in chat
(`iterative_candidate_search_playbook.md`, an old bundle `README.md`).

**Commands and results**

| Command | Observed result |
|---|---|
| `git fetch` / `git log origin/main` | new commit `151bd41 "Add files via upload"` |
| `git merge --no-edit origin/main` | clean merge, no conflicts (upstream only added `prompts/`) |
| `grep -rl "user_supplied_prompts" prompts/` | no internal references → safe to flatten the double nesting |
| `mv prompts/user_supplied_prompts/prompts/* prompts/` | library now at `prompts/{00_core…08_personal, PROMPT_MAP.md, _archive}` |
| `wc -l` over the library | 37,302 lines; largest: OTA playbook 1,946; legacy research law 3,191 |
| `cp` of the two chat attachments | `docs/playbooks/ITERATIVE_CANDIDATE_SEARCH_PLAYBOOK.md`, `docs/handoff/README_previous_bundle.md` |

**Read in full:** `prompts/PROMPT_MAP.md`; `00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md`;
`00_core/chunking mechanism.md`; `03_research/EXPERIMENT_CODE_MASTER_RULES.md`;
`docs/playbooks/ITERATIVE_CANDIDATE_SEARCH_PLAYBOOK.md`; `docs/handoff/README_previous_bundle.md`;
`08_personal/AHMED_PREFERENCES.md`; `00_core/PROMPT_CREATOR_PROMPT.md`;
`AGENT_RULES_SANITIZED.md` §0/§0.0; `RESEARCH_DISCOVERY_VALIDATION_AND_PUBLICATION_LAW.md`
§0.3/§1/§5/§7.

**Read only as structure (headings + opening sections):** `PLAN_CREATION_PLAYBOOK.md`,
`MINIMAL_CODE_AND_REUSE_PLAYBOOK.md`, `RESEARCH_PAPER_OPERATING_LAW.md`,
`paper_build_playbook_chapters/*`, `PEER_REVIEW_PROMPT.md`, `FIGURE_MASTER_RULES.md`,
`04_skills/academic-humanizer-q1.md`, `01_engineering/*`, `02_design/*`, `05_business_and_study/*`,
`06_references/*`, `_archive/*` — none of these governs the current task; they are routed in `MAP.md`
for when they do.

**Files created:** `_working_docs/AUDIT_AND_TODO.md`, `_working_docs/IMPLEMENTATION_LOG.md`,
`_working_docs/CHANGELOG.md`; `docs/playbooks/ITERATIVE_CANDIDATE_SEARCH_PLAYBOOK.md`;
`docs/handoff/README_previous_bundle.md`.

**Files modified:** `MAP.md` (new §0 mandatory reads, §8 routing of the prompt library, §11
precedence/conflict table, §7 playbook integration), `README.md` (layout + new sources).

**Not done / not checked:** the engineering, design, business and archive branches of the library were
not read line-by-line — they are outside this project's scope and are flagged in
`_working_docs/AUDIT_AND_TODO.md` §E. No experiment was run in this session (none was requested).

## 2026-12-19 — session 3: literature and baseline collection

**What was asked:** study the topic, collect the information, and *save it in the repo* (files are the
deliverable, not chat text). No experiment, no genetic cycle, no Kaggle code.

**Searches run (web_search, depth 2 unless noted):** spherical text embedding (JoSE); randomness and
node-embedding stability; knowledge-graph embedding seed instability; word-embedding instability;
dimensionality vs stability; relational knowledge distillation; CKA / RV2; floating-point
non-associativity and reproducibility; PyTorch reproducibility notes; whitening / BERT-flow /
anisotropy; pivoted Cholesky vs farthest-point sampling; hubness and high-dimensional concentration;
SimCSE; BEIR / SciFact / NFCorpus; sentence-embedding rank analysis; Shesha geometric stability;
VICReg + Barlow Twins (depth 1); alignment/uniformity (depth 1). **18 queries.**

**Files created**
- `docs/research/README.md` — purpose, evidence-maturity legend, rules for the folder.
- `docs/research/SOURCE_LEDGER.md` — 30 sources, access date 2026-12-19, URL/DOI, type, maturity
  (P/P–/S/V/U), exact use; explicit list of secondary sites **not** used as evidence.
- `docs/research/LITERATURE_REVIEW.md` — five themes, per-source "what it does not show", the
  measurement-tool invariant table, the novelty map, the gap statement (Q1–Q3), allowed/forbidden
  claims table.
- `docs/research/BASELINE_CATALOGUE.md` — 5 tiers, ~40 candidate baselines/controls/comparators, each
  with cost, CPU-now vs needs-encoder, prior-art risk, what winning would require; two recommended
  slates (L, F) and four questions for the owner.
- `docs/research/BENCHMARKS_AND_METRICS.md` — proxy vs real stage, datasets with sizes, metric table
  with roles, five conditions, statistics/decision rules, frozen genetic constants, environment
  contract, falsification tests, target table/figure list.
- `docs/research/GAP_AND_NOVELTY.md` — the gap, three honest paper shapes, prior-art overlap score
  0–3 with the cull rule, four standing open questions.

**Files modified:** `MAP.md` (§0 new mandatory read #5, §1 five new map rows, §7 prior-art scoring
hook, library numbering 5,6 → 6,7), `README.md` (layout + "where to start" #6),
`_working_docs/AUDIT_AND_TODO.md` (§D ledger item closed, new §D2 with three sharpened gaps).

**Checks run**
- `grep -rn "0.33264\|0.88730\|0.77039"` → numbers traced to `logs/landmark_genetic_holdout_baselines.log`;
  the five values are `[pip, rho, jaccard10, fidelity, class_nn]` per `code/sphere_stability_cpu_genetic.py:33`.
  Only verified numbers were quoted in `BENCHMARKS_AND_METRICS.md` §1.
- Every S-ID used in the review/catalogue resolves in the ledger (manual pass over the file).
- Quoted figures traced to a primary row: S26 (80.90→84.19, std 1.40→0.33), S05 (~4.3/10 shared
  neighbours), S27 (5,183/300 and 3,633/323), S23 (Cholesky ≡ FPS), S07 (1,000 runs / 1,000 weight sets).
- Nothing in `logs/`, `results/`, `docs/protocol/`, `docs/history/` or the manuscript was edited.

**Not done (recorded as gaps, not hidden):** no full texts were downloaded or read (abstract +
key-results level only); the citation graph of S26 (Jung et al. 2024) was not enumerated; three ledger
rows remain **U** (S19, S21, S28) and must not be cited until verified; MTEB and arXiv:2508.21038
(LIMIT/SPHERECAP) were not searched this pass.

**Next step:** owner chooses a baseline slate from `BASELINE_CATALOGUE.md` §"My recommendation", and —
still first in the fixed order — the local CPU tests are frozen with the B06 noise calibration added.
