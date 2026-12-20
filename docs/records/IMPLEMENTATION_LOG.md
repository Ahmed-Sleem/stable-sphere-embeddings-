# IMPLEMENTATION LOG

> **Path note (2026-12-19 cleanup):** entries dated before this line use the *old* layout. The records now
> live in `docs/records/`; old protocol/history/study files are in `archive/legacy/docs/` (see
> `archive/MANIFEST.md`). The text of past entries is not rewritten.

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
- `docs/research/GAP_AND_NOVELTY.md` — the gap, three honest argument shapes, prior-art overlap score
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

## 2026-12-19 — session 4: deeper evidence, corrected framing, Q1 comparators

**What was asked:** (1) go deeper on how cross-seed instability is *proven* and how it is measured, and
correct the project's framing accordingly; (2) search for **top-tier Q1** comparators instead of relying
on the IEEE Access write-up; (3) acknowledge that every known mechanism is published, so a *new* mechanism is
required; (4) target a **method write-up**; (5) owner picks: add the **most recent Q1** baseline to the menu.

**Searches / reads this session**
- `web_search` ×4: Git Re-Basin (ICLR 2023); rogue dimensions (EMNLP 2021); dimensional collapse (ICLR
  2022); Q1/recent stability work; ACL 2025 isotropy; cross-seed terminology.
- `fetch_page` ×2 on `ar5iv` for S03 (Schumacher) — read §2 (metrics) and §3 (experimental framework).
- Verified details now in the record: **S03** uses 30 embeddings per algorithm/dataset, d=128, **k=20**,
  orthogonal-Procrustes aligned cosine, k-NN Jaccard, second-order cosine, and a **stable core** for
  downstream stability (10-fold CV × 10 reps, 75/25 split, micro-F1). **S02** uses nearest-neighbour
  overlap over 2,521 words × 7 domains × 3 algorithms, 5 randomisations each, and a ridge regression over
  27,794,025 instances. **S32** rogue dimensions (1–5 dims, >99% of expected cosine in XLNet 10–11).
  **S33** dimensional collapse (~30/128 singular values at zero). **S31** seed selects within a
  permutation-equivalence class.

**Files created**
- `docs/research/INSTABILITY_EVIDENCE.md` — study-by-study designs and metric formulas; §2 the
  linear-algebra argument for Gram-based metrics as the correct quotient; §3 what "proven" means in this
  literature and the seven uniform omissions (no same-seed arm, no intervals, no metric-agreement, no
  standardisation control, no collapse check, no sphere case, no protocol); §4 the stability ratio
  **R = S / W**; §5 ten threats to validity.
- `docs/research/PROBLEM_FRAMING.md` — normative framing: one-sentence problem, seven "not this" rows,
  the four layers every claim must specify, R with its null value, why the object is the function's
  geometry not the weights, the method-write-up requirements, a mandatory terminology glossary, and the four
  conditions that would force a re-framing.

**Files modified**
- `docs/research/SOURCE_LEDGER.md` — 9 new rows (S31–S39) incl. **S35 REZE (ACL 2026 Long)**, plus a
  **venue-tier table** answering the Q1 standard.
- `docs/research/BASELINE_CATALOGUE.md` — the Q1 bar, **B38 REZE = the owner's pick**, B39
  standardisation, B46 permutation-alignment diagnostic, updated slate F and a "decisions already taken"
  block.
- `docs/research/LITERATURE_REVIEW.md` — §2 now routes to the dossier, novelty map gains REZE and
  Git Re-Basin, gap statement corrected, four more forbidden claims, expanded open-search list.
- `docs/research/GAP_AND_NOVELTY.md` — rewritten: gap restated with the replay-floor blind spot, method
  write-up fixed, overlap scoring updated (dispersion-aware regularisers now score 3), the five
  requirements a new mechanism must satisfy, honest expectation.
- `docs/research/README.md`, `MAP.md` (§0 read #5, §1 three new rows), `README.md` (layout).

**Checks**
- Source IDs cross-checked: Shesha remains **S25** everywhere (three collisions fixed in the new files);
  S34 is the SAE write-up, S35 is REZE.
- Every S-ID cited in the new files resolves in the ledger (manual pass).
- No file in `logs/`, `results/`, `docs/protocol/`, `docs/history/` or the manuscript was touched.

**Not done (recorded as gaps):** REZE read at P– level only; S38/S39 unverified; venue tiers not checked
against current JCR lists; R is proposed but not yet added to the frozen protocol (needs the owner).

**Next step:** freeze the local CPU tests with the standardised (z-scored) metric variant and the R
measurement; then the plain/random baselines; then the owner's chosen slate.

## 2026-12-19 — session 5: repository cleanup and re-pointing to the new direction

**What was asked:** before any test work, do a full cleanup — keep `prompts/`, remove/merge everything
irrelevant, wrong or unrelated, merge similar files, organise, and update the whole repository (README
included) to the new direction. Plus three content additions: the raw sphere as a **method** baseline;
the confirmation that the instability test is "same data/config, N seeds, compare every pair"; and a
**second test for accuracy**. The owner also adopted the word (NAACL 2018), node (2021) and KG (2026)
studies into our measurement suite.

**Moves (all `git mv`, nothing deleted).** 67 paths touched; the archive is `archive/legacy/`
(git-ignored) with a tracked `archive/MANIFEST.md`.
- 18 round/consensus/GA scripts → `archive/legacy/code/`
- 28 logs → `archive/legacy/logs/` (including the duplicate pairs and the invalid `spherical_round4.log`)
- 3 results files → `archive/legacy/results/` (`results/tables/` removed)
- 3 superseded protocol files, 5 addenda, 2 handoff docs, 3 study memos, 1 audit → `archive/legacy/docs/`
- `_working_docs/` → `docs/records/` (3 files, tracked, history preserved)

**Files created**
- `docs/protocol/PROTOCOL.md` — the single source of truth: question + `R`, claims, freeze rules, arms
  A–E, **the two tests** (geometry §4.1, usefulness §4.2), metric suite incl. **P1–P3 adopted
  protocols** and the mandatory standardised variant, baseline policy (**raw sphere = method
  baseline**), stage order with gates, genetic rules (10→5, 5 offspring, 5 generations, eligibility,
  novelty cull), report format, status/known data, do-not list. Merged from the three old protocol files.
- `docs/design/EXECUTION_PLAN.md` — stages 0–5 with task checklists, gates, risk register, and what is
  deliberately not planned (no Kaggle code yet).
- `docs/history/PRIOR_EVIDENCE.md` — condensed rounds 1–20, the 15-method screen, both genetic blocks,
  the holdout table, the closed families, the seven lessons carried forward.
- `docs/records/REPLAY_AUDIT.md` — consolidated reproducibility audit (metrics ≤1e-15, 6/10 hashes differ).
- `archive/MANIFEST.md` — every moved file, why it left, how to recover it.

**Files rewritten / patched**
- `README.md` — rewritten: question in three lines, what makes the measurement defensible, new layout,
  where the project stands, what is not here, honest one-paragraph version.
- `code/README.md` — rewritten: live scripts only, what each produces, why four frozen legacy scripts are
  kept, rules for new code (standardised variant, `R`, controls, disjoint seeds).
- `MAP.md` — §0 reads re-pointed; §1 content map rebuilt; §2 arms + noise-floor note; §3 adds
  standardised variant, `R` and "two tests, always both"; §5 table gains Test 1/Test 2/`R` columns and
  states raw sphere is a method baseline; §7 adds the precondition that no genetic cycle starts before
  stage 3; §10 and §11 re-pointed with the new precedence (framing → protocol → library → playbook).
- `docs/research/BASELINE_CATALOGUE.md` — B00 reframed as **B+C** method baseline; new Tier 3c with
  **P1–P3**; decisions block updated.
- `docs/research/BENCHMARKS_AND_METRICS.md` — new §3 "the two tests"; §3b gains J@20, second-order
  cosine, Space-Overlap@10, stable core, standardised variant, `R`.
- Old path references re-pointed in `research/*`, `records/AUDIT_AND_TODO.md`; a dated "path note" added
  to the three record files so old entries are not silently rewritten.

**Checks run**
- `python3 code/landmark_15_method_screen.py` after the moves → reproduces the archived audit values
  (raw PIP 1.6215926835684429, ρ 0.2894328536836247, J@10 0.1709821428571429).
- `python3 -m py_compile` on all surviving scripts → clean.
- Link check over every backticked repo path in `README.md`, `MAP.md`, `docs/**` → no broken links
  (historical path mentions in dated log entries are excluded and flagged by the path note).
- `grep` for removed directories (`docs/studies`, `docs/handoff`, `docs/addenda`, `docs/audits`,
  `_working_docs`) in live files → only historical log text and the intentional supersedes list.
- `git status` → 67 paths touched, none deleted from disk.

**Not done:** no test code was written (stage 1 is next, and the owner said not to start); no Kaggle
code; `archive/legacy/` was not committed by design (git-ignored, same policy as `archive/dossier/`).


## 2026-12-19 — session 6: the milestone plan

**What was asked:** a walkable plan, **bullet milestones only**, saved as a file, to be re-read every
time we need it; agreement recorded on the corrected framing (quotient argument + `R = S/W`) and on the
Q1 pick (B38 REZE, ACL 2026). Owner states the project is ready to start creating and testing methods.

**Created**
- `docs/design/MILESTONES.md` — M0–M9, bullet-only, one binary gate per milestone, status legend,
  current position line, standing rules. Detail is pointed at, never restated, so there is one source per
  fact. Order keeps the discipline the framing demands: tests frozen (M1) → baselines measured (M2) →
  comparators priced (M3) → method specs on write-up (M4) → genetic loop (M5) → ablation (M6) → training
  integration (M7) → real encoder (M8) → write-up package (M9).

**Modified**
- `MAP.md` — MILESTONES is now item **0** of the mandatory reads ("read first in every block, update at
  the end"); content-map row added; §5 report shape opens with a **milestone status** line and the receipt
  template gains a `Milestone` field.
- `docs/protocol/PROTOCOL.md` — §9: line 1 of every report is the milestone status.
- `docs/design/EXECUTION_PLAN.md` — header points to MILESTONES as the tracker.
- `README.md` — starting list and the status table now show the tracker and the current position.

**Checks:** link check over every backticked repo path (no unexpected breaks); `MILESTONES.md` contains
no restated thresholds — each points at `PROTOCOL.md`; `prompts/` untouched.

**Not done:** no test code yet (M1 is the next block and the owner asked for the plan first).

## 2026-12-19 — session 6b: the archive did not survive (found by the link check)

**What happened.** The link check run at the end of session 6 reported missing paths under
`archive/legacy/`. Cause: session 5 had moved 64 files there and removed them from Git (`.gitignore`),
copying the policy used for the 64 MB dossier. An untracked directory is not part of the repository, so
the workspace recreated for this session did not contain it. `archive/legacy/` was empty on disk while
`archive/MANIFEST.md` still promised recovery instructions for 64 files.

**Repair (verified, not asserted).**
- `git fetch origin 4d59e7c774a71b399c7bdc1911957204e475bf01` → the pre-cleanup commit is available.
- Restored every file from that commit into the manifest's paths: **64 files, 1.2 MB**, spot-checked
  (`landmark_algorithm_history.md` header, `spherical_round4.log` first line, 18 archived code files,
  5 addenda).
- `.gitignore` no longer excludes `archive/legacy/`; the dossier stays excluded (size is the only reason
  to exclude, and 64 MB ≠ 1.2 MB).
- `archive/MANIFEST.md` now records the incident, the two lessons, and the corrected recovery commands;
  the wrong claim ("git-ignored, still on disk") is replaced rather than quietly deleted.
- `README.md` and `code/README.md` corrected to say "tracked".

**Two rules that come out of it (now in the manifest):**
1. Archive **inside** Git when it is small; size is the only reason to keep anything out.
2. A recovery instruction is a **claim** and must be tested (fresh clone → every manifest path exists),
   not written and trusted.

**Checks:** link check now resolves every `archive/legacy/...` path; `git status` shows the 64 restored
files as additions; nothing in the live tree changed.

## 2026-12-19 — session 7: M1 and M2 executed (CPU proxy)

**Started by** re-reading `docs/design/MILESTONES.md` (mandatory read 0); position was M1 ← next.
**Ended by** updating the same file: M1 ✅, M2 ✅, M3 ← next.

### What was built

`code/m1_two_tests.py`, one file, no network, ~12 s on CPU. Frozen in the header: N=144, d_in=20,
d_out=12, 4 classes, data seed 31; k ∈ {5,10,20,50}; **search seeds 100–107**; **holdout 900–907
reserved and untouched**; replay seed 100 × 5; path arm fp64 / fp32 / fp32-chunked; landmark m = 6;
`eps = 0.25` with noise `= 0.2·eps`; bootstrap 2000 reps seed 7. Three families: `G1_mixture`,
`G2_lowrank`, `G3_drift_outliers`.

Test 1 = PIP, Gram-ρ, Jaccard@{5,10,20,50}, overlap@{5,10,20,50}, per-anchor overlap histogram,
second-order cosine, stable core, standardised variant, Space-Overlap@10, over **all pairs** of runs.
Test 2 = class-NN purity, relative-Frobenius fidelity to the clean reference Gram, effective rank,
hubness skew; retrieval slot stubbed for the GPU stage. `R = D/F` against two floors, with a run-level
bootstrap on both parts.

### Gate results (observed, not assumed)

| gate | observation |
|---|---|
| archived regression reproduces ≤ 1e-12 | PIP 1.6215926835684429 · ρ 0.2894328536836247 · J@10 0.1709821428571429 — **zero delta** |
| collapse must be ineligible | effective rank 1.0000000000, class-NN 0.25, `eligible = false` |
| controls must not win | duplicate PIP 0 / ρ 1 · rotation ≤ 4.3e-16, Gram ≤ 7.8e-16 · noise dose monotone |
| `R` and standardised variant printed | yes, both, floors in the same row |
| reproducible | two separate processes → byte-identical JSON (`3d3d6a52…`) |

### Numbers that matter

`eps = 0.25`, arm A: G1 PIP 0.4845 / ρ 0.8757 / J@10 0.4570 · G2 0.1519 / 0.9164 / 0.2502 ·
G3 0.5299 / 0.8669 / 0.4530. Floor: `W_exact = 0` exactly, `W_across_paths` 3.3–9.5e-8 → `R` 4.6e6–5.6e6
(log10 6.66–6.75) **or undefined**. Calibration at `eps = 0` → S = 0 in all three families.

`R` magnitude is floor-driven and must never be quoted alone — see `M1_M2_RESULTS.md` §4.1.

### Defects found while freezing (all fixed)

1. `G2_lowrank` latent was label-independent → class-NN 0.24 (chance). Now a class-dependent 3-D latent → 0.83.
2. `LANDMARK_M = 24 > d_out = 12` made every landmark projection the identity → all "baselines" equalled raw. Now m = 6, and `m` is capped at `d − 1` in code.
3. The "different kernels" arm repeated one path → bit-identical → `W = 0` and an infinite `R`. Now fp64 vs fp32 vs fp32-chunked.
4. The log file was JSON, not a log. Now a stdout tee writes `logs/m1_two_tests.log`.
5. Dropout noise was seed-bound and did not scale with `eps`, so `eps = 0` still gave PIP 0.35 — the "null world" was not null. Now `noise = 0.2·eps`.
6. An agreement score divided by its floor printed R < 1 for an unstable family (reads as "no phenomenon"). Now `D/F` uses gap scores for ρ/overlap/Jaccard, with the kind recorded.
7. A constant Gram left `spearmanr` undefined and warned. Now `rho = NaN` + `rho_degenerate = 1` for the collapse control; summaries use `nanmean`.

### Files written

`logs/m1_two_tests.log` (90 lines) · `logs/m1_gate_receipts.log` · `logs/m1_regression_landmark_15_screen.log` ·
`results/raw/m1_two_tests.json` · `results/tables/m1_{pairwise,baselines,stability_ratio,quality,eps_sweep}.csv` ·
`docs/records/M1_M2_RESULTS.md`.

### Not done / open

No encoder (A1). No GPU, so the physical floor is unmeasured (new gap A6). Retrieval metrics empty by
design. M3 (comparator slate) is the next block and needs the owner's confirmed slate.

## 2026-12-19 — session 8: baselines, genetic campaign, ablation, final five

**Started by** re-reading `docs/design/MILESTONES.md` (position was M3 ← next) and the protocol's
§8 loop rules and eligibility thresholds. **Ended by** updating the same file: M3 ✅ M4 ✅ M5 ✅ M6 ✅,
M7 ← next.

### What was built

| file | what it is |
|---|---|
| `code/stability_lab.py` | the campaign world: a linear sphere encoder trained by minibatch SGD on a data-determined similarity target, with three seed-dependent sources inside the loop (init, minibatch order, dropout) and one outside anyone's control (each run's own noisy draw of the data). Metrics are the M1 rulers; `B00_m1_anchor` ties the two worlds together. |
| `code/m3_baselines.py` | the 20-row baseline slate, one frozen budget, saved to CSV/JSON/log. |
| `code/m4_campaign.py` | 10 atomic methods, 10 generations, 5 survivors, 5 documented offspring (merge/crossover/fix/mutate/inject), full lineage archive, holdout at the end. |
| `code/m4_ablation.py` | reads the winner's genome from the campaign JSON, asserts it reproduces to 1e-9, then add-one-in and leave-one-out. |
| `code/m4_refine.py` | generation 11: the steps↔heads exchange rate at constant work, then the final five on the holdout. |

### World design, and two wrong turns before it worked

1. First version had no minibatch noise, so a PCA init solved the whole problem (PIP 0.018) — the world
   was rigged by construction.
2. Second version added the per-run data draw but at `eta = 0.18`, which made every mechanism equally
   useless (everything between 0.21 and 0.29) — no headroom for a mechanism to earn.
3. Final version: `eta = 0.03`, minibatch 64, budget 6 gradient passes, lr 0.55. Raw 0.2529, prior-art
   combination 0.0780, "every source removed" floor 0.0711. Enough headroom, and the floor is physical.

Sanity properties confirmed before the campaign: the gauge controls (Procrustes, neuron sort) reproduce
raw to four decimals; training 6× longer makes stability *worse*; the training target's optima form a
manifold (loss falls to 0.057 from two seeds while the pairwise Gram distance stays ~14).

### Results (full tables in `docs/records/M3_M4_RESULTS.md`)

Baselines, search seeds: raw 0.2529 · 2× steps 0.2404 · 6× steps 0.2448 · data-frame init 0.1032 ·
+EMA (prior-art combo) 0.0780 · every source removed 0.0711 · standardise 0.2795 · whiten 0.2931 ·
random landmarks 0.3846 · central landmarks 0.4769 · Procrustes and neuron-sort exactly equal to raw.

Campaign: generation 0 best 0.0780 → generation 2 0.0758 → **plateau for eight generations** →
generation 10 0.0757. Culling and breeding worked; the operators just ran out of useful moves.

Ablation: data-frame init +0.1488 if removed, EMA +0.0270, two-view consistency +0.0023, frame denoise
0.0000 (inert). **Probe: 2 heads × 3 steps at the same work = 0.0660, better than the winner.**

Mechanism curve at constant work 6 (search / holdout): 1 head × 6 steps 0.0758 / 0.0707 · 2 × 3
0.0660 / 0.0654 · 3 × 2 0.0642 / 0.0628 · **6 × 1 0.0627 / 0.0603**. The last row is 8 % below the
"all randomness removed" floor: averaging six short runs cancels variance that the deterministic single
run carries as bias.

### Defects found and fixed in this block

1. `bagged_frame` averaged PCA frames without aligning their column signs → the "average" was noise
   (PIP 0.3885 instead of 0.193). Fixed with a polar alignment to the first frame.
2. `frame_targets(bagged_frame(X))` mixed a 20×20 frame with a 144×144 target → broadcast error.
3. Eligibility compared a *per-family minimum* rank with a *cross-family mean* threshold, so every
   method was ineligible. Now every guardrail is checked family by family against that family's raw.
4. **Heads were not charged to the work budget.** The first winner (0.0683) was over budget at work 12.
   After charging them the campaign's winner changed to 0.0757 — and the fair version of the heads gain
   only appeared when the refinement pass traded steps for heads.
5. The breeding operators mutated knobs out of range (`ema` → 1.28, which diverges) and produced
   near-copies. Partly fixed with an `enforce_budget` and a uniqueness nudge; the remaining weakness is
   recorded as an open TODO rather than papered over.
6. The campaign JSON crashed at write time (`KeyError: 'summary'`) after a 70 s run — the final rows were
   already flat dicts. Fixed and re-run.

### Files written

`logs/{m3_baselines,m4_campaign,m4_ablation,m4_refine}.log` ·
`results/raw/{m3_baselines,m4_campaign,m4_ablation,m4_refined,m4_mechanism_curve}.json` ·
`results/tables/{m3_baselines,m4_generations,m4_final_holdout,m4_ablation,m4_refined_final5,m4_mechanism_curve}.csv` ·
`docs/records/M3_M4_RESULTS.md`.

### Not done / open

No real encoder (A1). B38 REZE still unread in full (M3 partially open). Retrieval metrics still stubbed.
The Q1 question — is the exchange-rate finding enough of a contribution — is now the owner's call (A7).

## 2026-12-19 — session 9: cycle 2 — ten more generations on the geometry

**Started by** re-reading `docs/design/MILESTONES.md`; position was M7 ← next, with M5 cycle 1 closed.
**Ended by** recording cycle 2 as closed in the same file and opening gaps A9/A10.

### New atoms (all post-training arithmetic on the Gram, which is the invariant)

`head_agg` (mean/sign/procrustes/gram_mean/median/trimmed/agree) · `gram_clip` (keep top-r eigen) ·
`gram_power` (eigenvalue sharpening) · `row_scale` (unit/softmax) · `head_init` (shared/independent).
Bounded mutation clamps every numeric knob to its valid range, which fixed cycle 1's worst defect.

### Runs

`m5_campaign2.py` — 10 generations, population 10, survivors 5, five documented offspring each
(~117 s, reproducible byte-for-byte). `m5_ablation2.py` — leave-one-out + clip sweep (~37 s).
`m5_master_table.py` — the deliverable table on both seed sets (~23 s).

### Results (holdout, guardrails checked family-by-family)

raw 0.2424 · data-frame init 0.1015 · prior-art combo 0.0702 · **1 head × 6 steps + eigen-clip 11
0.0625 (all guardrails pass)** · 6 heads + clip 11 **0.0519 but rank guardrail fails by 1.2 %** ·
6 heads + clip 10 0.0496 (rank fails) · every seed source removed 0.0657.

Ablation: eigen-clip +0.0067 if removed (carries), 6 heads +0.0138 (carries), EMA inert at 1 step,
two-view consistency inert (+0.0003), frame denoise inert, gram-mean aggregation identical to plain mean,
sharpening p=1.2 helps (0.0546) but is dominated by the clip.

### Defects found and fixed in this block

1. Head genomes all shared one initialisation, so aggregation arithmetic was untestable (every mode gave
   the same number). Added `head_init`; with a data-frame init the heads still share the init, so the
   finding became "the heads are too similar for the gauge to matter" — recorded, not hidden.
2. The ablation rebuilt the winner's genome without `steps`/`lr`, so it silently ran at work 36 against a
   budget of 6 and reported the wrong numbers. Genome serialisation now includes steps and lr, and `build`
   asserts `work <= budget`.
3. `clamp` turned `batch` into a float and numpy rejected it. Integer knobs are cast explicitly.
4. The first eligibility re-check used search seeds for candidates and holdout seeds for raw — a
   mismatch. Fixed; that check is what exposed gap A10.

### Not done / open

A9 (is a 25 % rank allowance the right rule?) and A10 (every eligibility claim must be checked on both
seed sets) are the owner's/agent's next actions. Still no encoder; B38 REZE still unread in full.

## 2026-12-19 — session 10: cycles 3–4, SPEX, and the write-up

Read `MILESTONES.md` (position: cycles 2 done, M7 next) before starting; ended by rewriting that position
line and opening gaps A11/A12.

### What was built

- `stability_lab.py`: `spectrum_mode` (native/frame/blend/tail/flat/raise), `spectrum_param`,
  `spectrum_avg`, `spectrum_tail`, `clip_rule` (fixed/frame/probe), `clip_pad`, `eig_soft`, plus
  `_frame_lambda` and `_rescale_to`. `Scorer` grew `rank_frac` and a second, seed-independent guardrail
  (`rank_vs_data`, against the data frame's own effective rank).
- `m6_campaign3.py`, `m6_campaign4.py`: two more ten-generation cycles (≈200 evaluations).
- `m6_ablation.py`: leave-one-out, clip sweep, spectrum-mix sweep, and the rotation-vs-spectrum
  decomposition that motivated the method.
- `m6_maturity.py`: five stress tests (data draws, budget, size, matched rank, scale invariance).
- `m6_figures.py`: four figures into `results/figures/`.
- `docs/write-up.md`: full draft.

### Results

SPEX (6 heads × 1 step, clip 10, frame spectrum) — holdout: **0.0512** vs prior-art combo 0.0702 (−27.1 %)
and raw 0.2424 (−78.9 %); ρ 0.9974, J@10 0.8357, class-NN 0.9515, fidelity 0.098, effective rank 5.43,
rank_min 2.14 (threshold 2.02) — every guardrail passes on both seed sets. Truncation alone 0.0496 (rank
fails), exchange alone 0.0625, ensemble alone 0.0603 (rank fails).

### Dead ends recorded

Head-disagreement probe clipping (class-NN and rank collapse), rank-derived clip rule, spectrum averaging
over augmented copies (flattens the profile, 0.067), `spectrum_mode="raise"` (no better than frame),
soft thresholding, independent head seeds (bit-identical result).

### Bugs found

1. `m5_ablation2` rebuilt genomes without `steps`/`lr` and ran at work 36 against a budget of 6. Fixed with
   an assertion in the rebuild helper.
2. The first eligibility re-check mixed seeds (search for candidates, holdout for the reference). Fixed;
   it is what exposed the guardrail drift now documented in the write-up's Appendix B.
3. Figure 1 initially plotted NaN because `holdout_pip` was not written to the sweep rows of the CSV.

## 2026-12-19 — session 11: is the method good enough? (replication)

The open question was whether 5 data draws with one loss was enough to claim a method. Ran
`m7_replication.py`: twelve draws, method frozen, search seeds.

SPEX 11/12 better than the prior-art combination; mean paired gain 20.2 %, median 20.8 %, worst −3.3 %,
best +30.2 %. The loss at draw 71 is identical for r = 9/10/11, so it is a property of the draw.

Tried one more fix for it before giving up: Gram shrinkage toward the data's geometry
(`G <- (1-a) Gbar + a G_frame`), the standard estimator-mixing move. Worse at every a (0.083 / 0.097 /
0.114 at a = 0.3/0.5/0.7 vs 0.087 baseline). Killed. The atom remains in the engine, labelled as a
measured dead end.

Also quantified the guardrail's own noise: over the same twelve draws the baseline trips the 0.75-of-raw
rank rule twice. That is now in the write-up (§8) and in A12 — the rule needs a non-random reference before
any encoder work.

write-up updated in the abstract, §5, §7, §8, §9, plus `results/figures/replication.png`.

## 2026-12-19 — session 12: controls, and a plain-language summary

Ran `m7_controls.py`: four placebo versions of SPEX, three fresh evaluation-seed sets plus a 16-seed set,
the head-count sweep, and a paired bootstrap.

Placebos are the strongest evidence in the write-up so far: a random 10-dimensional subspace scores 1.31, the
ten least-supported directions score a perfect 0.0000 with class-NN 0.25, a reversed spectrum 0.567 and a
uniform one 0.192, against 0.0545 for SPEX. The mechanism is the ordering and the data's spectral shape,
not dimensionality.

Fresh seeds: 28.8–30.4 % on three new seed sets, so the result is not seed-set luck. Heads saturate
(6.6 % → 30.2 % from 1 to 6). Bootstrap: 20.2 % mean gain, CI [15.1, 24.0], P(>0) = 100 %.

New engine atoms for the controls only: `clip_rule ∈ {random, bottom}` and `placebo ∈ {reversed, uniform}`.
They are labelled as placebos in `arithmetic_cost` so they can never be mistaken for a method.

Also wrote `docs/PLAIN_SUMMARY.md` — the one-page explanation, and opened A13 (a perfect PIP is
reachable by destroying the representation, so the primary metric must never travel alone).

## 2026-12-19 — session 13: final exam and polish

Added two worlds (`G4_heavy_tail` with Student-t noise, `G5_nested`) and made `_embed_gram` read `D_OUT` at
call time so the output dimension can be swept. Ran `m8_final_exam.py`.

Findings that changed the write-up: (i) the advantage shrinks monotonically with draw noise and vanishes at
η = 0.08 — the ensemble shares one data draw, so it can only average away dropout/init; this is now the
mechanism statement in §8(a) and the explanation for the failing data draw; (ii) G4 is an outright loss
(−8.8 %) for every variant of the family; (iii) G5 is a +66.5 % win that the frozen rank rule flags, which
settled the rank-rule question with evidence (§8.5) rather than argument.

Fixes: the new-world table stored the SPEX gain on every row, so the first figure showed four identical
bars. Now per-method. Also renumbered the write-up sections after inserting §8 and fixed every cross-reference.

Polish: `code/run_all.sh` + `docs/REPRODUCE.md` with the expected value of every headline number and
an explicit statement of what determinism does and does not cover.
