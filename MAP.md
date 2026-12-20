# MAP — read this before any work block

Navigation map **and** compact rulebook. Two layers live here: the **project** (what is being tested,
what has been established, what is frozen) and the **general agent library** (how work is done,
reported and verified). When documents disagree, §11 says which one wins.

---

## 0. Mandatory reads (in this order)

**Project layer**

0. `docs/design/MILESTONES.md` — **the walkable plan and progress tracker. Read it first in every work
   block and update the status boxes at the end of it.** Milestones M0–M9, each with a binary gate; it
   points at the detail instead of restating it.
1. `docs/protocol/PROTOCOL.md` — **single source of truth**: question, arms, the two tests, metrics,
   baseline policy, stage gates, genetic rules, report format, do-not list.
2. `docs/research/PROBLEM_FRAMING.md` — **normative framing**: the problem, what it is *not*, the
   stability ratio `R = S/W`, the glossary. Any new claim is checked against it.
3. `docs/design/EXECUTION_PLAN.md` — the stage order and the gate to leave each stage.
4. `docs/records/AUDIT_AND_TODO.md` + `docs/records/CHANGELOG.md` — open gaps and where things stand.
5. `docs/research/LITERATURE_REVIEW.md` + `docs/research/BASELINE_CATALOGUE.md` — before proposing any
   method or comparator. Prior art is exhausted at the ingredient level; §5 of the review says what is
   already published, §3 of `GAP_AND_NOVELTY.md` scores overlap against it.
6. `docs/paper/PAPER.md` — the current method paper draft (**SPEX**), with its figures;
   `docs/paper/PLAIN_SUMMARY.md` is the one-page plain-language version (read that one first). Read it before
   proposing a new mechanism: it records what has already been measured, including the inert atoms.
7. `docs/history/PRIOR_EVIDENCE.md` — what was already tried, which families are closed, and why. Read
   it before proposing anything that "feels new".

The protocol's own rule, unchanged in force: *read the protocol and `docs/history/PRIOR_EVIDENCE.md`
before every genetic-search block … do not run a genetic cycle unless asked to resume.*

**Library layer** (user-supplied, `prompts/PROMPT_MAP.md` is its own index)

7. `prompts/00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` — the universal standard: receipt, coverage
   table, no self-grading, no claim without a fact, gate tiers.
8. `prompts/00_core/chunking mechanism.md` — the execution spine: understand → plan → chunk →
   R‑D‑C‑X → whole-work review → readiness.

Every active file in that library carries the same four-line Reliability & Chunking header, so the two
above are the originals the rest refer back to.

---

## 1. Content map

### Project

| Need | Go to |
|---|---|
| **Research question, arms, the two tests, metric suite, baseline policy, stage gates, genetic rules, report table** | `docs/protocol/PROTOCOL.md` (§1–§11) |
| **Milestones M0–M9, gates, current position — the tracker** | `docs/design/MILESTONES.md` |
| Stage order, per-stage tasks, gates, risk register (detail) | `docs/design/EXECUTION_PLAN.md` |
| Rounds 1–20, the two genetic blocks, closed families, what was learned | `docs/history/PRIOR_EVIDENCE.md` (originals archived) |
| Reproducibility audit: what replays and what does not | `docs/records/REPLAY_AUDIT.md` |
| **General method-creation procedure** (cycle grounding, unified test, validity, offspring mix, stopping rules) | `docs/playbooks/ITERATIVE_CANDIDATE_SEARCH_PLAYBOOK.md` |
| Archive of the superseded programme (history, studies, addenda, old protocols, handoff) + why each left | `archive/MANIFEST.md` → `archive/legacy/` (git-ignored) |
| Legacy programme (LIMIT capacity, temperature, losses, clustering) | **not part of this checkout**: two consolidated dossiers (~64 MB) used to live in `archive/dossier/` and were Git-ignored. Background only; never a source of current rules. |
| Which script produced which log/result | `code/README.md` |
| **What is already published** — themes, what each source does not show, claims we may/may not make | `docs/research/LITERATURE_REVIEW.md` |
| **How instability is proven** — study designs, exact metric definitions, omissions, threats to validity | `docs/research/INSTABILITY_EVIDENCE.md` |
| **The normative problem framing** — one-sentence problem, what it is not, the four layers, stability ratio R, glossary | `docs/research/PROBLEM_FRAMING.md` |
| **Every source** with URL/DOI, maturity tag (primary/secondary/unverified), exact use | `docs/research/SOURCE_LEDGER.md` |
| **Baseline menu** (tiers, controls, cutting-edge comparators, CPU-now vs needs-encoder, prior-art risk) | `docs/research/BASELINE_CATALOGUE.md` |
| Datasets, metric definitions, five conditions, statistics, env contract, falsification tests | `docs/research/BENCHMARKS_AND_METRICS.md` |
| The gap, the three honest paper shapes, prior-art overlap scoring for offspring | `docs/research/GAP_AND_NOVELTY.md` |
| Open gaps, risks, conflicts and their owners | `docs/records/AUDIT_AND_TODO.md` |
| **The real-encoder run (2026-12-19) — what it measured and why SPEX lost** | `docs/records/KAGGLE_ENCODER_RESULTS.md`; runner in `kaggle/README.md` |
| **The calibrated CPU test (local verdict = GPU verdict) and why the old proxy said the opposite** | `docs/records/CALIBRATION_RESULTS.md`; `code/realtext_lab.py`, `code/calib_ladder.py` |
| **The genetic search on the calibrated test, the drift law, and what an admissible method must now do** | `docs/records/RT_CAMPAIGN_RESULTS.md`; `code/rt_campaign.py`, `rt_drift.py`, `rt_frontier.py` |
| **The ten-cycle hunt, the geometry surface, the compute claim, the full-catalogue leaderboard, and the source decomposition that produced the method of record** | `docs/records/RT_HUNT_RESULTS.md`, `docs/records/RT_SOURCES_RESULTS.md`; `code/rt_hunt.py`, `rt_anneal.py`, `rt_confound.py`, `rt_residual.py`, `rt_isocompute.py`, `rt_leaderboard.py`, `rt_refine.py`, `rt_sources.py` |
| **Every sentence the paper may say, with its number, artefact, status — and the agent's opinion** | `docs/paper/CLAIMS_AND_EVIDENCE.md` |
| **The GPU runner for the method of record** (two T4s, five arms, replay floor, resume) | `kaggle/spex_v2_kaggle.py`, `kaggle/README.md` |
| **Small GPU probes A–D and what the real encoder actually does** (drift confound, quality cliff) | `kaggle/spex_probe.py`, `docs/records/GPU_PROBES_A_D.md` |

### Library (`prompts/`, 37k lines — never load it all; route)

| Need | Go to |
|---|---|
| Index of the whole library | `prompts/PROMPT_MAP.md` |
| Reliability, evidence, receipts, risk gates (every task) | `prompts/00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` |
| Chunked execution, whole-work review (every task) | `prompts/00_core/chunking mechanism.md` |
| General engineering rules, quick task loop §0.0, git/handoff §13/§21 | `prompts/00_core/AGENT_RULES_SANITIZED.md` |
| Planning a multi-phase build, phase cards | `prompts/00_core/PLAN_CREATION_PLAYBOOK.md` |
| Minimal code, reuse before writing | `prompts/00_core/MINIMAL_CODE_AND_REUSE_PLAYBOOK.md` |
| Ideation before planning | `prompts/00_core/AGENT_GENERAL_TASK_BRAINSTORMING.md` |
| Rewriting a draft into a strong prompt | `prompts/00_core/PROMPT_CREATOR_PROMPT.md` |
| **Kaggle experiment code** (one cell, stdout-only, resume cache, 3–5 seeds) | `prompts/03_research/EXPERIMENT_CODE_MASTER_RULES.md` |
| Research records, claims ladder, fair baselines, stop/go gates | `prompts/03_research/RESEARCH_DISCOVERY_VALIDATION_AND_PUBLICATION_LAW.md` |
| Paper lifecycle orchestrator, phases 1–15 | `prompts/03_research/RESEARCH_PAPER_OPERATING_LAW.md` |
| LaTeX build, figures, peer review, revision, Q1 humanizer | `prompts/03_research/PAPER_BUILD_PLAYBOOK.md`, `prompts/03_research/FIGURE_MASTER_RULES.md`, `prompts/03_research/PEER_REVIEW_PROMPT.md`, `prompts/03_research/PAPER_REVISION_PLAYBOOK.md`, `prompts/04_skills/academic-humanizer-q1.md` |
| GitHub publishing law | `prompts/01_engineering/GITHUB_PROJECT_UPLOAD_LAW.md` |
| Personal defaults (only when explicitly asked) | `prompts/08_personal/AHMED_PREFERENCES.md` |

Not applicable to this project (kept because the library was supplied whole): `01_engineering/`
(extensions, PWA, Tauri, passkeys, SEO), `02_design/`, `05_business_and_study/`, `07_scripts/`.

---

## 2. Arms — never mix these five conditions

Full definitions and reading rules: `docs/protocol/PROTOCOL.md` §3.

| # | Arm | What it measures |
|---|---|---|
| A | Ordinary baseline, **independent run seeds**, same data/config | normal run-to-run variability (the phenomenon) |
| B | Ordinary baseline, **same seed**, deterministic settings, ≥3 fresh processes | whether a conventional encoder already replays |
| C | Ordinary, same seed, nondeterministic kernels left on (optional) | RNG seeding vs backend nondeterminism |
| D | Candidate, same seed list as A (paired) | cross-seed stability benefit |
| E | Candidate, same seed as B, fresh processes | the candidate's replay contract |

A fixed seed is a **control, not an advantage**. Arm B is not optional: it supplies `W`, the noise
floor, without which "unstable" is an adjective. Keep the dataset/split seed fixed inside the primary
block. Report "not measured" rather than inventing a value.

## 3. Fixed definitions and metrics

- **Generator vs post-processing:** only model-integrated mechanisms address the aim; transforms of an
  already-produced matrix are proxies and must be labelled as such.
- **Primary geometry:** pairwise relative Frobenius/PIP `||G_i−G_j||_F/||G_ref||_F` (↓), Spearman ρ of
  upper-triangle Gram entries (↑), top-k neighbour Jaccard at k=10 **and** k=50 (↑). Report every run
  pair plus mean/median, SD and run-level bootstrap interval (document pairs are not independent).
- **Replay diagnostics:** array hash, max abs vector/Gram difference, row order, finite and unit norm.
  Coordinates/hashes test *replay only*; Procrustes error is diagnostic only.
- **Guardrails:** held-out retrieval (nDCG@10 / Recall@k) with a pre-registered non-inferiority margin
  (suggest 1% relative), clean-geometry fidelity, label-neighbour purity where meaningful, effective
  rank/spectrum, collapse and hubness checks, runtime and memory.
- **Standardised variant is mandatory:** recompute PIP/ρ/J on z-scored dimensions (rogue dimensions can
  dominate cosine — S32). If raw and standardised disagree, standardised is reported as primary.
- **`R = S / W`** — between-seed dispersion over replay dispersion, with a run-level bootstrap interval.
  `R ≈ 1` means there is no phenomenon to fix. This is the project's headline statistic.
- **Collapse trap:** collapsed representations score PIP 0, ρ 1, Jaccard 1 with effective rank ≈1 —
  collapse is an explicit negative control every cycle.
- **Two tests, always both:** Test 1 geometry (§ above) and Test 2 usefulness (quality delta with a 1 %
  relative non-inferiority bound). A single stability number hides the documented split between the two.

## 4. Non-negotiable honesty rules

Project layer: no number without a log; no novelty claim without a URL; no post-hoc rule changes; no
silent dropping of failed/partial runs; preserve every failure and old status; never edit the
manuscript, archived logs or results; a proxy is never "encoder validation" and never "Kaggle-ready"
without being re-implemented inside training; if the evidence says stop, say stop. **The encoder leg is
no longer a proxy** (`KAGGLE_ENCODER_RESULTS.md`, 2026-12-19) — and on it the CPU-phase method loses, so
"SPEX wins" may only be written with the words *on the synthetic proxy* attached.

Library layer (the same rules, made mechanical): an agent's final message is *testimony*, not a
record — every claim carries a receipt; a check that was never observed failing is not a check; never
weaken a check to green; never claim a file was read when it was skipped; separate duties (the
producer does not grade its own work); name what was **not** checked.

## 5. Report shape (every progress response)

Two things, both mandatory:

**5.1 The results table** (project format, baselines at their real rank):

| Rank | Method (baseline/candidate) | Simple steps | Test 1: cross-seed geometry (`R`, PIP, ρ, J@10) | Replay (arm B) | Test 2: quality delta | Guardrails (rank, hubness, cost) | Evidence scope |
|---:|---|---|---|---|---|---|---|

The raw sphere (**no method, no edit**) is a *method baseline* and sits at its measured rank, rank 1
when it wins. Show only the active top five plus the named baselines; eliminated candidates stay in
`docs/history/PRIOR_EVIDENCE.md`.

**5.0 Milestone status** (first line of every report): current milestone, its gate, `✅ / [~] / [!]`,
and what would close it. The tracker is `docs/design/MILESTONES.md`; update it in the same block.

**5.2 The receipt** (library format — missing lines mean the work is not done):

```
Milestone              : M? — gate observed / not observed (which milestone closes here)
Requested scope        : files / requirements in scope (from the brief)
Files opened           : exact list
Files skipped/unchecked: exact list + reason (nothing silent)
Commands run           : exact commands + key output tail
Tests/checks run       : which, pass/fail, what was NOT run
Diff scope             : files added / modified / deleted
Checks broken/verified : which checks were observed failing and restored, and why
Assumptions            : assumed, not verified
Gaps / not done        : named gaps — never "none" unless truly none
```

For a search cycle, the report also carries the playbook's eleven sections: cycle ID · grounding ·
protocol · results table · validity notes · what succeeded and why · what failed and what was learned ·
trade-offs · selection decision · next-cycle plan · archive record. If no candidate beat the baseline,
write plainly: **"No tested candidate beat the baseline under the defined decision rule."**

---

## 6. Skills this project needs

| Skill | Used for | Reference |
|---|---|---|
| Numerical Python (Gram/PIP, Spearman, Nyström, pivoted Cholesky, FPS, eigensolvers) | every proxy script in `code/` | `code/README.md` |
| Careful definition writing (what counts as "same output", gap, margin) | protocol, metrics, any new claim | protocol §4 |
| PyTorch determinism (seed every stream, deterministic kernels, samplers, dropout) | the missing real-encoder experiment | `prompts/03_research/EXPERIMENT_CODE_MASTER_RULES.md` + protocol §2 |
| Kaggle job engineering (one cell, job queue, atomic resume, hard budget, stdout-only) | porting any finalist | `prompts/03_research/EXPERIMENT_CODE_MASTER_RULES.md` |
| Pre-registration and audit (frozen rules, controls, kill rules) | every cycle | `docs/playbooks/ITERATIVE_CANDIDATE_SEARCH_PLAYBOOK.md` |
| Prior-art search with URLs (relational distillation, anchors, rank regularisation, geometric stability) | before any novelty wording | protocol "Novelty risk assessment" |
| Honest reporting: results table + receipt | every response | §5 above |

## 7. Candidate search / genetic loop

**Precondition (new, 2026-12-19):** no genetic cycle starts before stage 3 of
`docs/design/EXECUTION_PLAN.md` is closed — the two tests must be frozen, the plain baselines measured,
and the owner's comparator slate written into `PROTOCOL.md` §6. Reasoning: the previous search converged
to no-ops because the target was never measured first (`docs/history/PRIOR_EVIDENCE.md` §1).

**Binding numbers (project):** start 10 → test all against fixed baselines → keep top 5 → form exactly
5 documented offspring from survivors → test 10 again → five generations per block. Fixed paired
benchmark seeds per generation; holdout seeds disjoint from search seeds; pre-registered eligibility
(≥5% PIP gain, ρ and Jaccard drop ≤ .01, fidelity worsening ≤ .05, class-NN drop ≤ .03). Baselines
(raw; random/central landmarks) always evaluated and ranked honestly. Novelty is a selection axis:
cull and archive the least-unique method each generation even if it scores well — score it with
`docs/research/GAP_AND_NOVELTY.md` §3 (0–3 overlap; 3 = already published, cull first). Omitted
historical pipelines (Round 14, Round 19) must be considered for matched inclusion.

**Binding discipline (general playbook, `docs/playbooks/ITERATIVE_CANDIDATE_SEARCH_PLAYBOOK.md`):**

1. Re-ground before each cycle: problem brief, protocol, baseline, candidate history, latest report,
   prior art → write a short cycle grounding note + drift check.
2. Define the evaluation **before** generating candidates: unified test, metrics with direction,
   guardrails, cost metrics, decision rule. Never change the scoring rule after seeing results.
3. Population: diverse mechanisms, not renamed variants. Record per candidate: ID, name, definition,
   rationale, evidence basis, distinction, risks, **integration status**, test plan.
4. Candidate sources: refinements, complementary merges (state what each part contributes and how it
   will be ablated), exploratory alternatives, failure-informed candidates, controls.
5. Classify every failure before reacting: invalid implementation · conflict with constraint ·
   ineffective mechanism · below noise · guardrail violation · overfit to the test · bad
   instrumentation · hypothesis not isolated. Never rerun a failed idea unchanged.
6. Report validity notes separately from results; invalid/incomplete runs are not candidate failures.
7. Selection: primary metric vs baseline, guardrails, consistency/uncertainty, distinctiveness,
   evidence quality, cost, learning value. Archive rather than erase — including invalid and
   superseded candidates, with the condition under which they could be revived.
8. Stop when: the brief is contradictory, the baseline is unreliable, the test is invalid, nothing
   improves after the planned budget, improvement is below the meaningful threshold, benefits are
   outweighed by guardrail failures, or the next cycle would repeat known hypotheses.

## 8. Prompt library — which prompt to use when

| Task | Prompt / file |
|---|---|
| Author a new experiment code cell | `prompts/03_research/EXPERIMENT_CODE_MASTER_RULES.md` §10 checklist + the project's frozen protocol; never improvise numbers |
| Audit returned code / a notebook | 7-section audit report (below) + `prompts/00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` §2.3 "tests that can't fail" |
| Novelty / prior-art search | memo prompt (§8.1) — URLs mandatory, `UNVERIFIED` when not verifiable |
| Plan a multi-phase build | `prompts/00_core/PLAN_CREATION_PLAYBOOK.md` (contract → phase cards → red-team questions) |
| Brainstorm before planning | `prompts/00_core/AGENT_GENERAL_TASK_BRAINSTORMING.md` |
| Write/rewrite prose or a paper section | `prompts/03_research/PAPER_BUILD_PLAYBOOK.md` + `prompts/04_skills/academic-humanizer-q1.md` (never mixed with the general humanizer) |
| Peer-review a draft | `prompts/03_research/PEER_REVIEW_PROMPT.md` (`MODE: QUICK` or `FULL`) |
| Revise a LaTeX paper after review | `prompts/03_research/PAPER_REVISION_PLAYBOOK.md` (append-only old results) |
| Publish the repo | `prompts/01_engineering/GITHUB_PROJECT_UPLOAD_LAW.md` |

**8.1 Memo / novelty prompt**

```
You are a research librarian with web search. Return a TABLE:
id | title | authors | date | URL | one-sentence relevance | overlap risk (HIGH/MED/LOW).
No claim without a URL; quotes ≤ 12 words; write UNVERIFIED when you cannot verify.
[TASKS]. End with YES/PARTLY/NO on: "does any of this already contain the claim: <our claim>?"
```

**8.2 Code-agent prompt skeleton (project-specific, obeys the library rules)**

```
ROLE: careful research engineer. Follow literally; change no number, ladder, rule or threshold.
If something is ambiguous, STOP and print the problem instead of improvising.

DELIVERY: one paste-and-run cell, config block on top, no magics, self-installing imports,
job queue of small jobs, atomic JSON resume cache, hard wall-clock budget that stops cleanly.
PRINT: every job's RESULT_JSON, the whole cache, per-phase aggregate tables, then RUN STATUS.
No plots, no result files (cache only), no meta-commentary.

FIXED CHALLENGE: <dataset + version + ordered IDs + checksums>; <encoder checkout, tokenizer,
preprocessing, pooling, normalization, dimension>; <loss, batch construction, optimizer,
scheduler, steps, dropout, precision, init policy>; <code commit, dependency versions, hardware,
deterministic flags>.
ARMS: (A) ordinary, 3 independent run seeds · (B) ordinary, one seed, 3 fresh processes ·
(C) candidate, matched seeds · (D) candidate, same seed, 3 fresh processes.
PER RUN: ordered matrix, document IDs, data/config/code/model hashes, every seed, runtime,
device, output SHA-256. Fail loudly if deterministic mode is requested but unsupported.
VERIFY BEFORE HANDOFF: compile · controls pass/fail as expected · smoke run · budget-stop test ·
resume test · output inspection. A control that cannot fail is not a control.
```

**8.3 Notebook / code audit report (7 sections)**

```
1 CODE AUDIT — verbatim max_steps, patience, lr, schedule, eval_every, seeds, grid, loss, eval,
  stop rules, device print; does the pass rule equal the prompt?
2 RESULTS — tables verbatim · 3 FLAGS — caps, patience stops, skipped jobs, reused seeds, artifacts
4 VERBATIM CODE — loss, eval, solve, search, pass-rule block
5 OBJECTIONS — opinion, labelled · 6 NEXT STEP — one of: code prompt / memo prompt / ASK OWNER
7 OWNER STATUS — 3 lines: where we are, distance to a paper /10, the idea in one sentence.
```

**8.4 Audit checklist** — stop-at-first-success · patience stops before convergence · metadata lying
about GPUs · different scoring for target vs competitor · train/test mixing · reused seeds called
replication · loss–metric mismatch (set loss vs strict criterion) · harness that cannot reproduce a
known number · controls that cannot fail · results not saved/printed · "scaled lr" that actually
shrinks the disadvantaged arm's budget.

## 9. Gates and risk tiers (library)

T0 observe (read, draft) · T1 reversible (branch edits, records) · T2 significant (**merge to main**,
external send, bulk reads) · T3 irreversible/privileged (delete data, deploy, permissions).

Rules: silence is not consent; approvals are bound to the exact action and expire; the approver is not
the requester for T3; make actions reversible where possible. **Standing instruction from the owner
(2026-12-19): merges to `main` for this project's own branches are pre-approved — do them directly,
without asking.** Everything else keeps its gate.

## 10. Do-not list

- Do not reinterpret the aim as clustering, as post-processing of frozen vectors, or as the *legacy*
  meaning of "cross-seed robustness" (robustness of clustering quality across seeds).
- Do not re-open dead lines: CAT, whitening/spectral tempering as a *method*, PR/Γ capacity predictors,
  cones/free norms, consensus/shrinkage, or the landmark/Nyström families closed in
  `docs/history/PRIOR_EVIDENCE.md` §6.
- Do not run genetic cycles, Kaggle jobs or new experiments unless asked.
- Do not claim Kaggle portability for a post-processing proxy.
- Do not treat the toy reference geometry as a real teacher.
- Do not let a renamed parameter, a new acronym, or a GA-found coefficient count as novelty.
- Do not edit archived logs, results, the manuscript, or an old claim to make a story tidy.

---

## 11. Precedence when documents conflict

1. **The owner's latest explicit instruction.**
2. **`docs/research/PROBLEM_FRAMING.md`** — the normative framing (what the problem is and is not, the
   `R` statistic, the glossary). A claim that contradicts it is not made.
3. **Project protocol** (`docs/protocol/PROTOCOL.md`) — scientific scope, definitions, metrics, frozen
   numbers, stage gates, report table.
4. **Library process rules** — `prompts/00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` +
   `prompts/00_core/chunking mechanism.md` for how work is done/verified;
   `prompts/03_research/EXPERIMENT_CODE_MASTER_RULES.md` for code delivery format;
   `prompts/03_research/RESEARCH_DISCOVERY_VALIDATION_AND_PUBLICATION_LAW.md` for records and claims.
5. **`docs/playbooks/ITERATIVE_CANDIDATE_SEARCH_PLAYBOOK.md`** — general search discipline; the
   project's frozen numbers override its "flexible" population size.
6. **Legacy dossier** (`archive/dossier/`) and `archive/legacy/` — background only; never a source of
   current rules.

Known conflicts and how they are settled: `docs/records/AUDIT_AND_TODO.md` §C. The important one:
the library forbids saving result files (stdout is the record, files only for resume cache), while the
archived runs did save `*.log`/`*.json`/`*.csv`. Archived artifacts stay untouched as the record of
past runs; **new** Kaggle code follows the library rule.
