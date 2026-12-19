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
