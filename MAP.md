# MAP — read this before any work block

This file is the navigation map **and** the compact rulebook: which document to read, which prompt
to use, which skill each task needs, and how to report. It summarizes the frozen protocol; when the
two disagree, `docs/protocol/sphere_geometry_stability_master_protocol.md` wins.

---

## 1. Reading ritual (mandatory, before every block)

1. `docs/protocol/sphere_geometry_stability_master_protocol.md` — the frozen protocol (source of truth).
2. `docs/history/landmark_algorithm_history.md` — what was tried, what failed, and the rolling top-5.
3. `docs/protocol/landmark_genetic_workflow.md` — only when a genetic cycle is requested.

The master protocol itself says: *"Read this entire file and `landmark_algorithm_history.md` before
every genetic-search work block … Do not run a genetic cycle unless asked to resume."*

---

## 2. Content map

| Need | Go to |
|---|---|
| The research question, baselines, metrics, first experiment sequence, report table | `docs/protocol/sphere_geometry_stability_master_protocol.md` §1–§10 |
| Current status + immediate blocker + latest local audit block | same file, §10 and the dated blocks at the end |
| Rounds 1–20, the previous GA, audits, rolling top-5 | `docs/history/landmark_algorithm_history.md` |
| Genetic loop mechanics (A–F), baseline policy, safeguards, population encoding | `docs/protocol/landmark_genetic_workflow.md` |
| Idea memo: 3 baseline arms, 9 candidate mechanisms (A–I), Kaggle plan | `docs/studies/seeded_spherical_stability_research.md` |
| Five candidate methods (SLST, UAAT, LRST, SSRT, IPRG) + controls | `docs/studies/new_spherical_methods_bakeoff.md` |
| 15-method landmark screen, plain-language method list, novelty reality check | `docs/studies/landmark_15_method_results.md` |
| Prior agent's aim statement, prior evidence, safe/unsafe claim language | `docs/handoff/SEEDED_SPHERE_EMBEDDINGS_AGENT_HANDOFF.md` |
| The five standalone addenda (literature, metric decision, GA block, execution block, history audit) | `docs/addenda/` |
| Legacy programme: LIMIT capacity, temperature, losses, clustering, prompts R1–R9 | `archive/dossier/ALL_EXPERIMENTS_EVIDENCE_CODE_AND_PREVIOUS_PAPER.md` — §"Project master plan" (plan, claims ladder, experiment queue, decision tree, prompt library §11, memo bank §12, honesty rules §14) and §"Active state" |
| Legacy results ledger | `archive/dossier/ALL_EXPERIMENT_RESULTS.md` |
| Which script produced which log/result | `code/README.md` |
| This workspace's own audits | `docs/audits/` |

---

## 3. Never mix these five conditions

| # | Arm | What it measures |
|---|---|---|
| A | Ordinary baseline, **independent run seeds**, same data/config | normal run-to-run variability (the phenomenon) |
| B | Ordinary baseline, **same seed**, deterministic settings, ≥3 fresh processes | whether a conventional encoder already replays |
| C | Ordinary, same seed, nondeterministic kernels left on (optional) | RNG seeding vs backend nondeterminism |
| D | Candidate, same seed list as A (paired) | cross-seed stability benefit |
| E | Candidate, same seed as B, fresh processes | the candidate's replay contract |

A fixed seed is a **control, not an advantage**: if B already replays, E cannot claim novelty for
doing the same thing. Keep the dataset/split seed fixed inside the primary block. Report
"not measured" rather than inventing a value.

## 4. Fixed definitions and metrics (do not redefine)

- **Generator vs post-processing:** only model-integrated mechanisms address the aim; a transform of
  an already-produced matrix is a proxy and must be labelled as one.
- **Primary geometry:** pairwise relative Frobenius / PIP error `||G_i−G_j||_F/||G_ref||_F` (↓),
  Spearman ρ of upper-triangle Gram entries (↑), top-k neighbour Jaccard/overlap at k=10 **and** k=50 (↑).
  Report every run pair, plus mean/median, SD and a run-level bootstrap interval (document pairs are
  not independent samples).
- **Replay diagnostics:** array hash, max abs vector/Gram difference, row order, finite and unit norm.
  Coordinates/hash test *replay only*; Procrustes error is diagnostic only.
- **Guardrails:** held-out retrieval (nDCG@10 / Recall@k) with a pre-registered non-inferiority margin
  (suggest 1% relative), clean-geometry fidelity, class/label-neighbour purity where meaningful,
  effective rank / variance spectrum, collapse and hubness checks, runtime and memory.
- **Collapse trap:** eight collapsed representations score PIP 0, ρ 1, Jaccard 1 with effective rank
  ≈1. Stability-only fitness is invalid — collapse is an explicit negative control every cycle.

## 5. Non-negotiable honesty rules

- No number without a log; no novelty claim without a URL; no post-hoc rule changes; no silent
  dropping of failed/partial runs; report negative results in the file itself.
- Preserve every failure, partial result and old status; do not rewrite history to look consistent.
- Do not edit the manuscript, the legacy results, or any archived log.
- Synthetic proxy results are never "encoder validation", never "Kaggle-ready" without being
  re-implemented inside training and re-tested.
- If the evidence says stop, say stop. If no candidate beats the baseline, say that and keep the
  baseline as the recommendation.

## 6. Required report table (every progress response)

| Rank | Method (baseline/candidate) | Simple steps | Same-data/same-settings repeatability | Independent-seed / changed-data robustness | Quality guardrails | Evidence scope |
|---:|---|---|---|---|---|---|

Rank by measured evidence with the baselines at their **actual** rank (raw may be #1). Show only the
active top five plus the named baselines; keep the eliminated candidates in the history file.

---

## 7. Genetic loop (only when explicitly asked to resume)

A. Start with 10 candidates → B. test all 10 against fixed external baselines (raw; random/central
landmarks) → C. keep the top 5, archive the rest → D. form exactly 5 documented offspring from
survivors (mutate/merge one or two genes, deduplicate) → E. test 10 again → F. five generations per
block. Every candidate stores its config, hash, parent IDs and mutation rationale. Fixed paired
benchmark seeds per generation; holdout seeds disjoint from search seeds; pre-register eligibility
(≥5% PIP gain, ρ and Jaccard drop ≤ .01, fidelity worsening ≤ .05, class-NN drop ≤ .03 — toy
thresholds, already frozen). Novelty is a **selection axis**: cull and archive the least-unique
method each generation even if it scores well; a renamed parameter is not novelty. Guarded/omitted
historical pipelines (Round 14, Round 19) must be considered for matched inclusion.

---

## 8. Prompt library — pick by task

### 8.1 Establish-the-phenomenon pilot (first real-encoder job)
```
ROLE: careful research engineer. Follow literally; change no number, seed, rule or threshold.
If something is ambiguous, STOP and print the problem instead of improvising.

TASK: build one self-contained script that runs the frozen challenge and prints results only.
Fixed challenge: <dataset + version + ordered IDs + checksums>; <encoder checkpoint/revision,
tokenizer, preprocessing, pooling, normalization, dimension>; <loss, batch construction, optimizer,
scheduler, steps, dropout, precision, init policy>; <code commit, dependency versions, hardware,
deterministic-kernel flags>.
Arms: (A) ordinary, 3 independent run seeds; (B) ordinary, one seed, 3 fresh processes;
(C) candidate, matched seeds; (D) candidate, same seed, 3 fresh processes.
Per run save: ordered matrix, document IDs, data/config/code/model hashes, every RNG seed,
runtime, device, output SHA-256. Fail loudly if deterministic mode is requested but unsupported.
Smoke test first (tiny steps), then budget-stop test, then resume test.
PRINT: per-run hashes/norms; every pairwise PIP, Gram ρ, top-10 and top-50 overlap; retrieval
metrics; effective rank; collapse check; runtime. Table only, no interpretation.
```

### 8.2 Kaggle one-cell code-agent prompt (legacy rules R1–R9, still binding)
```
ROLE: careful research engineer; implement exactly, do not change any number, ladder, rule or
threshold; if unclear, STOP and print the problem. Return ONE complete paste-and-run cell.
R1 one scoring function with an assert · R2 ≥2 encoders/arms where relevant, print dims and first
numbers · R3 ≥3 seeds, new seeds for new claims · R4 positive control must pass and negative
control must fail or the script STOPs · R5 save atomically after every job · R6 pass rule stated in
the prompt, never edited afterwards · R7 print tables only, no interpretation · R8 cache expensive
artifacts · R9 verify devices in code (print torch.cuda.device_count(); "NO GPU: STOP"), one whole
job per GPU, two workers + shared queue, explicit device per job, hard wall-clock cap that stops
cleanly, lists skipped jobs and resumes on rerun.
```

### 8.3 Memo / novelty search prompt (internet librarian)
```
You are a research librarian with web search. Return a TABLE:
id | title | authors | date | URL | one-sentence relevance | overlap risk (HIGH/MED/LOW).
No claim without a URL; quotes ≤ 12 words; write UNVERIFIED when you cannot verify.
[TASKS]. End with YES/PARTLY/NO on: "does any of this already contain the claim: <our claim>?"
```

### 8.4 Notebook / code audit report (7 sections)
```
1 CODE AUDIT — verbatim max_steps, patience, lr, schedule, eval_every, seeds, grid, loss, eval,
  stop rules, device print; does the pass rule equal the prompt?
2 RESULTS — tables verbatim · 3 FLAGS — caps, patience stops, skipped jobs, reused seeds, artifacts
4 VERBATIM CODE — loss, eval, solve, search, pass-rule block
5 OBJECTIONS — opinion, labelled · 6 NEXT STEP — one of: code prompt / memo prompt / ASK OWNER
7 OWNER STATUS — 3 lines: where we are, distance to a paper /10, the idea in one sentence.
Reports ≤ 500 words + tables. No giant audit documents, no "[PENDING]" templates.
```

### 8.5 Audit checklist (run on every returned artifact)
stop-at-first-success · patience stops before convergence · metadata lying about GPUs · different
scoring for target vs competitor · train/test mixing · reused seeds called replication · loss–metric
mismatch (set loss vs per-positive criterion) · harness that cannot reproduce a known number ·
controls that do not stop the script · results not saved · "scaled lr" that actually reduces the
disadvantaged arm's budget.

---

## 9. Skills this project needs (and where each is used)

| Skill | Used for |
|---|---|
| Numerical Python (NumPy/SciPy): Gram/PIP, Spearman, Nyström, pivoted Cholesky, FPS, eigensolvers | every proxy script in `code/` |
| Careful mathematical definition writing (what is a "same output", what is a margin/gap) | protocol, metrics, any new claim |
| PyTorch training determinism (seeding every stream, deterministic kernels, samplers, dropout) | the missing real-encoder experiment |
| Kaggle/T4 job engineering (two workers, one job per GPU, atomic resume, hard cap) | porting any finalist |
| Experiment pre-registration and audit (frozen rules, controls, kill rules) | every cycle |
| Literature/prior-art search with URLs (relational distillation, anchors, rank regularisation, geometric stability) | before any novelty wording |
| Honest, plain-language reporting (short, tables, explicit scope) | every response |

## 10. Do-not list

- Do not reinterpret the aim as clustering, cross-seed robustness, or post-processing of frozen vectors.
- Do not re-open dead lines: CAT (concentration-adaptive temperature), whitening/spectral tempering,
  PR/Γ capacity predictors, cones/free norms, consensus/shrinkage as a "method".
- Do not run genetic cycles, Kaggle jobs, or new experiments when not asked.
- Do not claim Kaggle portability for a post-processing proxy.
- Do not treat the toy reference geometry as a real teacher; it is available by construction and
  makes tether methods look better than they are.
