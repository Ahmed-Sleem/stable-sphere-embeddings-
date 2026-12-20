# write-up Review Revision Law — General Reusable Rules

This file defines a complete, reusable workflow for handling the phase after a journal/conference sends reviewer comments on a write-up. It is written for any author, developer, research assistant, or AI agent who receives:

- an original manuscript,
- reviewer/editor comments,
- experimental code or notebooks,
- updated results,
- and a requirement to produce a revised write-up plus a response-to-reviewers document.

The purpose is to reproduce a top-tier, evidence-based revision process without losing details, overclaiming, fabricating evidence, or making unsupported edits.

Do **not** store secrets, private credentials, API keys, passwords, private infrastructure details, or sensitive non-public operational data in this file.

---

## 0. The Standard

The revision must be **submission-ready, truthful, complete, and reviewer-focused**.

A revision is not complete because text was edited. It is complete only when:

1. every reviewer point has been parsed,
2. every feasible requested action has evidence,
3. every infeasible request is answered honestly,
4. the manuscript claims match the evidence exactly,
5. the response letter answers every comment point by point,
6. source files compile or have documented compile limitations,
7. all changes are traceable to files, tables, figures, or response locations.

Never submit a write-up that is merely “better.” Submit only when it is internally consistent, defensible, and aligned with the reviewer record.

---

## 1. Non-Negotiable Principles

### 1.1 Reality wins

When summaries, memory, old notes, and actual files disagree, actual files and command outputs win.

Before any claim about the manuscript, experiments, repository, LaTeX, or reviewer response, verify it directly.

### 1.2 Do not overclaim

Never claim:

- experiments were run if they were not run,
- functional improvement when only PPL/loss improved,
- cross-dataset generalization from a single dataset,
- official implementation status for a surrogate/prototype,
- leakage-free data if any leakage audit is unresolved,
- statistical significance when tests do not support it.

If something is limited, say it clearly.

### 1.3 Preserve the review record

The original reviewed manuscript and old results are part of the review record.

Do not delete, rewrite, or hide old reviewed results unless the author explicitly confirms that replacement is allowed. If the user says old results must remain, add new validation normally after them and use green/highlighted edits to show additions.

### 1.4 Confirmation before irreversible decisions

Use multiple-choice confirmation questions before deciding any major revision route:

- write-up scope/title,
- whether to add/replace/append results,
- whether to run more experiments,
- how to handle failed or zero results,
- how to handle unavailable datasets/resources,
- whether to submit with limitations,
- whether to preserve or replace old tables.

Never assume the author’s preference for these.

### 1.5 Reviewer requests first, recommendations second

Do what reviewers asked first.

Any additional recommendation must be explicitly marked as:

```text
[RECOMMENDATION — ADDED]
```

Do not expand the project with unrelated experiments or cosmetic work that reviewers did not ask for unless required for correctness, reproducibility, or journal submission.

---

## 2. Required Workspace and File Discipline

### 2.1 Think in temporary files

Before non-trivial review work, create thinking files under:

```text
_working_docs/thinking/
```

Each file must start with:

```md
# DELETE AFTER: <exact deletion condition>
```

Required thinking files:

```text
01_points_<task>.md      # atomic checklist of user/reviewer requirements
02_plan_<task>.md        # execution plan
03_mapping_<task>.md     # optional reviewer-comment mapping
```

Delete temporary thinking files only after:

- the final deliverable is created,
- validation has been run,
- permanent logs/checklists are updated.

### 2.2 Permanent working records

Maintain permanent records outside the thinking folder:

```text
_working_docs/AUDIT_AND_TODO.md
_working_docs/IMPLEMENTATION_LOG.md
_working_docs/CHANGELOG.md
```

For write-up-review projects, also create project-specific records such as:

```text
paper_versions/REVIEWER_ACTION_PLAN.md
paper_versions/EXPERIMENT_EXECUTION_PLAN_FOR_PARTNER.md
paper_versions/DEVELOPER_FIX_REQUEST.md
paper_versions/REVISION_EDIT_LOG.md
paper_versions/FINAL_STATIC_VALIDATION.md
paper_versions/RESPONSE_VALIDATION.md
```

### 2.3 Never overwrite originals

Always preserve uploaded/original files.

If a file arrives as `.tex.txt`, `.ipynb.txt`, or similar, create a renamed copy and verify it is byte-identical:

```bash
cp uploads/write-up.tex.txt paper_versions/write-up.tex
cmp -s uploads/write-up.tex.txt paper_versions/write-up.tex
```

Do not alter the uploaded original.

---

## 3. Session Start Protocol

At the start of every session or context reset:

1. Read the active project/rules file.
2. Read active audit/todo.
3. Read implementation log.
4. Read recent changelog.
5. Read roadmap/project status if present.
6. Check repository state:
   ```bash
   git status --short --branch
   git branch -a
   git log --oneline -n 10
   ```
7. List relevant uploads and generated files.
8. If a task depends on live/repo behavior, verify the repo directly.
9. If files and summaries disagree, trust files.

---

## 4. Phase 1 — Intake and Version Control

### 4.1 Collect all materials

Required inputs:

- original submitted manuscript source,
- current/latest manuscript source,
- reviewer/editor letter,
- experimental notebooks/scripts/results,
- repository URL or source archive,
- journal formatting instructions,
- author constraints.

### 4.2 Identify newest manuscript version

If multiple manuscripts exist:

1. Convert `.tex.txt` to `.tex` copies.
2. Compare file sizes, timestamps, line counts, hashes.
3. Run a unified diff.
4. Identify template differences (e.g., IEEE vs Elsevier CAS).
5. State which version is latest/current and why.
6. Save a comparison report.

Deliverables:

```text
paper_versions/PAPER_VERSION_COMPARISON.md
paper_versions/<old_vs_new>.diff
```

### 4.3 Do not trust filename alone

A file called `new version` may not be the latest scientific or journal-template version. Use content and metadata.

---

## 5. Phase 2 — Read and Understand the write-up

Before responding to reviewers, understand the write-up completely.

Checklist:

- title and claimed scope,
- abstract claims,
- contributions,
- methodology,
- assumptions,
- dataset,
- baselines,
- metrics,
- ablations,
- statistics,
- efficiency claims,
- limitations,
- code/reproducibility claims,
- bibliography,
- journal template.

Create a write-up summary with:

```text
Core idea:
Claimed novelty:
Supported evidence:
Potential overclaims:
Weak points:
Reviewer-sensitive claims:
```

---

## 6. Phase 3 — Parse Reviewer Comments

### 6.1 Make a reviewer-comment inventory

Parse every reviewer/editor comment into atomic items.

For each item record:

```text
ID:
Reviewer:
Original comment:
Category:
Severity:
Requires new experiment? yes/no
Requires code/repo fix? yes/no
Requires manuscript rewrite? yes/no
Requires response-only explanation? yes/no
Evidence needed to close:
Status:
```

Categories:

- external baselines,
- new experiments,
- ablation/statistics,
- dataset/data construction,
- functional evaluation,
- efficiency/runtime,
- reproducibility/code package,
- implementation clarification,
- related work,
- abstract/introduction/presentation,
- figures/tables,
- limitations/future work,
- journal/editorial submission items.

### 6.2 Summarize overall reviewer opinion

Produce a concise overall assessment:

```text
Positive consensus:
Main blockers:
Likely revision type:
Risk if not addressed:
```

### 6.3 Separate action types

Create separate lists:

1. **Experiments/evidence needed.**
2. **Code/repository fixes needed.**
3. **Manuscript clarifications needed.**
4. **Response-letter explanations needed.**
5. **Formatting/submission package items.**

---

## 7. Phase 4 — Confirmation Gate Before Work

Before running experiments or editing the write-up, ask the author MCQs.

Minimum MCQs:

1. **Scope/title**
   - keep original broad claim,
   - narrow to supported claim,
   - hybrid.
2. **Results handling**
   - replace old tables,
   - append new tables after old results,
   - wait for more validation.
3. **Failed/zero results**
   - main table,
   - limitation/appendix,
   - response only.
4. **Unavailable reviewer requests**
   - state scope limitation,
   - future work,
   - attempt more experiments.
5. **Change marking**
   - green edits,
   - tracked changes style,
   - no color.
6. **Proceed now or wait**
   - edit now with caveats,
   - wait for cleanup,
   - plan only.

Use clear recommendations in each option.

Example:

```text
Recommended: Narrow scope to code language modelling.
Reason: Current evidence supports PPL/next-token modelling, not functional generation.
```

Do not continue past this gate without confirmation.

---

## 8. Phase 5 — Experiment and Evidence Planning

If reviewers request experiments, create a partner-facing execution file before coding.

Required deliverable:

```text
EXPERIMENT_EXECUTION_PLAN_FOR_PARTNER.md
```

It must include:

- exact experiment IDs,
- why each experiment exists,
- required models/baselines,
- datasets/splits,
- seeds,
- metrics,
- commands,
- output CSV/JSON/log file names,
- statistical tests,
- hardware/environment reporting,
- expected return package,
- done criteria.

### 8.1 Experiment evidence rules

Every experiment must return:

```text
raw logs
configs
seeds
hardware info
exact data splits
CSV summaries
JSON per-run records
figures/tables
failure notes
```

### 8.2 No screenshots as evidence

Screenshots are not sufficient. Require machine-readable artifacts.

### 8.3 If an experiment cannot be run

Require a blocker note:

```md
# <Experiment> blocker

Status: Not run
Reason:
Attempted command:
Observed error:
Why infeasible now:
How manuscript claims were changed:
Future work:
```

---

## 9. Phase 6 — Repository and Code Fixes First

When experiments/code are involved, fix the repository before editing the write-up.

### 9.1 Required repository structure

Prefer a reusable structure:

```text
configs/
data/
models/
training/ or train.py
evaluate.py
ablate.py
scripts/verify.sh
tests/
requirements.txt or environment.yml
README.md
results/
```

### 9.2 Central verification command

Create or require:

```bash
bash scripts/verify.sh
```

It should run:

- Python syntax checks,
- tests,
- import checks,
- config parsing,
- small smoke tests,
- result-file presence checks.

### 9.3 Metrics must be fair

If comparing models, ensure:

- same dataset/split,
- same tokenizer where possible,
- same evaluation metric,
- same training budget or documented reason,
- same unsmoothed/unregularized reported metric if reporting PPL,
- same seed list where feasible.

Do not compare label-smoothed PPL for one model to unsmoothed PPL for another.

### 9.4 Validate code-result consistency

The scripts in the repo must be able to regenerate the reported result tables. If the notebook has newer logic than the repo, port the logic to the repo or state the notebook is the source of truth.

---

## 10. Phase 7 — Review Updated Results

When new results arrive:

1. Rename uploaded files by removing `.txt` extensions.
2. Verify byte identity with uploaded originals.
3. Parse notebooks/scripts/results.
4. Clone/fetch repo and inspect commit.
5. Compare uploaded notebooks to repo notebooks by hash.
6. Inspect CSVs/JSON/logs.
7. Check whether results match the experiment plan.
8. Identify missing, partial, invalid, or contradictory evidence.
9. Produce a results-review report.

Required deliverable:

```text
UPDATED_RESULTS_REVIEW.md
```

It must classify each reviewer requirement:

```text
Satisfied / Partial / Missing / Invalid
Evidence file:
Risk:
What to do next:
```

### 10.1 Look for contradictions

Examples:

- README says 5 seeds but CSV has 3.
- CSV says 50 tasks, LaTeX says 100.
- Repository commit differs from result commit.
- Code says label-smoothed loss but table says unsmoothed PPL.
- Functional table says nonzero syntax rate but generation JSONL shows zero.

Contradictions must be fixed or disclosed before manuscript editing.

---

## 11. Phase 8 — Developer Fix Request

If updated results are not clean, create a direct developer handoff file:

```text
DEVELOPER_FIX_REQUEST.md
```

It must be straightforward and action-oriented.

Include:

- priorities P0/P1/P2,
- exact bug locations,
- exact commands to pass,
- required reruns or no-rerun constraints,
- output files to return,
- acceptance criteria,
- what not to claim.

### 11.1 Separate cleanup from new experiments

If the author says no new experiments, request only:

- metadata consistency,
- table consistency,
- script/source consistency,
- tests/verification,
- LaTeX/layout fixes,
- missing examples for disclosed issues.

Do not request new datasets or reruns after a no-new-experiments confirmation unless there is a correctness blocker.

---

## 12. Phase 9 — Manuscript Revision Rules

### 12.1 Edit surgically

Do not rewrite the whole write-up unless necessary.

Preferred edit types:

- scope correction,
- added paragraph,
- added table,
- added subsection,
- clarified limitation,
- corrected implementation wording,
- added citation,
- added response-driven validation.

### 12.2 Preserve original results if required

If the author says not to remove or replace old results:

- keep old result tables,
- add new result tables after old results,
- do not insert internal notes like “reviewer-requested” if the write-up should read naturally,
- use color/highlight to distinguish new content for author review.

### 12.3 Use edit coloring when requested

Define robust highlight commands:

```tex
\DeclareRobustCommand{\rev}[1]{\textcolor{green!50!black}{#1}}
\newenvironment{revblock}{\begingroup\color{green!50!black}}{\endgroup}
```

If the title contains `\rev`, protect PDF metadata:

```tex
\texorpdfstring{\rev{Changed Title Text}}{Changed Title Text}
```

### 12.4 Claims must match evidence

If pass@k is zero:

- remove code-generation quality claims,
- state that functional generation is not supported at this scale,
- frame the write-up around supported metrics.

If no larger dataset exists:

- do not claim generalization,
- state the controlled dataset scope,
- move larger-corpus validation to limitations/future work.

If implementation is a surrogate:

- say surrogate/prototype/Mamba-style,
- do not imply official kernel/implementation.

### 12.5 Add new results as normal write-up content

Avoid phrases like:

```text
reviewer-requested table
for the reviewer
as requested by reviewer
```

In the manuscript, write as normal scientific prose:

```text
To further validate the mechanism, we report...
```

Keep reviewer language for the response document, not the write-up.

---

## 13. Phase 10 — Response-to-Reviewers Document

### 13.1 Format

Use a point-by-point structure:

```text
Reviewer comment:
Response:
Manuscript change:
```

Every reviewer point gets its own response. Do not combine separate points unless they truly ask the same thing.

### 13.2 Tone

The response must be:

- polite,
- non-defensive,
- concise but complete,
- evidence-backed,
- clear about what changed,
- honest about what could not be done.

### 13.3 Response content rules

For each comment:

1. Acknowledge the point.
2. State whether you agree.
3. State what changed.
4. Cite exact section/table/figure location.
5. Provide key numbers when relevant.
6. If not done, explain why and how claims were narrowed.

### 13.4 Never say only “fixed”

Bad:

```text
Fixed.
```

Good:

```text
We agree. We added a five-seed validation table with LSTM, GRU, Transformer, Mamba2, and RWKV baselines. The revised results appear in Section H, Table X.
```

### 13.5 Make it easy to read

For a LaTeX response document, use minimal styling:

```tex
\definecolor{ReviewerBlue}{RGB}{0,80,150}
\definecolor{ResponseGreen}{RGB}{0,110,60}
\definecolor{ChangeGray}{RGB}{80,80,80}
```

Use safe title formatting:

```tex
\begin{center}
{\Large\bfseries Response to Reviewers\par}
\vspace{0.45em}
{\bfseries Manuscript ID: <ID>\par}
\vspace{0.25em}
\begin{minipage}{0.92\textwidth}
\centering\bfseries\color{ReviewerBlue}<Title>
\end{minipage}\par
\vspace{0.25em}
{<Journal>}
\end{center}
```

Never use `\[0.25em]` for line breaks in text mode. That enters display math mode.

---

## 14. Phase 11 — LaTeX and Formatting Validation

### 14.1 Always compile if possible

Run one of:

```bash
latexmk -pdf manuscript.tex
pdflatex manuscript.tex
tectonic manuscript.tex
```

If no compiler is available, explicitly state that full compile was not run and perform static checks.

### 14.2 Static checks when compile unavailable

Check:

- environment balance,
- brace balance,
- missing citations,
- duplicate labels,
- missing references,
- problematic strings,
- old title/scope remnants,
- undefined placeholders,
- literal `\n` commands,
- table width risks,
- response macro counts.

Example checks:

```text
\begin{document} == \end{document}
\begin{table} == \end{table}
\begin{table*} == \end{table*}
\begin{revblock} == \end{revblock}
missing citations: none
duplicate labels: none
missing refs: none
brace balance: OK
```

### 14.3 Fix LaTeX warnings surgically

Only fix the source of the warning. Do not change scientific content.

Common fixes:

- Long table too wide:
  ```tex
  \resizebox{\linewidth}{!}{%
  \begin{tabular}...
  \end{tabular}%
  }
  ```
- Long title overfull:
  split title lines safely or use `minipage`.
- Response title math errors:
  use `\vspace`, not `\[0.25em]`.
- Caption overfull:
  use `\small\sloppy\raggedright` or a ragged-right parbox.
- `hyperref` moving argument warnings:
  use `\DeclareRobustCommand` and `\pdfstringdefDisableCommands`.
- Font substitution warnings:
  add explicit fallback only after understanding the font family.

### 14.4 Keep a validation report

Create:

```text
FINAL_STATIC_VALIDATION.md
RESPONSE_VALIDATION.md
RESPONSE_FORMAT_FIX_VALIDATION.md
```

Each must include:

- files checked,
- checks run,
- issues found,
- fixes applied,
- what was not changed,
- compile status.

---

## 15. Phase 12 — Final Submission Package

Prepare exactly what the journal asked for.

Common package:

```text
revised manuscript PDF
revised manuscript source TeX/Word
separate figure files if required
response-to-reviewers / revision notes
supplementary files if any
code/reproducibility link
author biographies and photos if required
```

Before submission:

1. Compile manuscript PDF.
2. Compile response PDF if required.
3. Confirm author names and affiliations.
4. Confirm no unauthorized authorship changes.
5. Confirm no secrets/private data in source files.
6. Confirm all green edits are acceptable to submit or convert to tracked-clean version if journal requires.
7. Confirm figures/tables fit columns/pages.
8. Confirm bibliography compiles.
9. Confirm all files requested by journal are uploaded.

---

## 16. MCQ Confirmation Templates

### 16.1 Scope decision

```text
What scope should the revised write-up take?
A. Recommended: narrow to the supported claim.
B. Keep original broad claim.
C. Hybrid wording.
```

### 16.2 Results handling

```text
How should new results be added?
A. Recommended: replace old tables if allowed.
B. Append new tables after old results.
C. Wait for cleanup before editing.
```

### 16.3 Functional metrics

```text
How should zero/failed functional metrics be handled?
A. Recommended: limitation/appendix and response letter.
B. Main table.
C. Response letter only.
```

### 16.4 Larger dataset request

```text
No larger dataset is available. How should we answer?
A. Recommended: explicit scope limitation + future work.
B. Future work only.
C. Avoid discussion.
```

### 16.5 Leakage or data-audit warning

```text
A leakage audit found near-overlaps. What do we do?
A. Recommended: list examples and disclose/correct wording.
B. Ignore.
C. Rerun split/results.
```

### 16.6 Edit marking

```text
How should changes be marked?
A. Recommended: all substantive changes in green.
B. Prose only in green.
C. No colors.
```

---

## 17. Required Checklists

### 17.1 Reviewer inventory checklist

```text
[ ] Editor summary parsed
[ ] Reviewer #1 all major points parsed
[ ] Reviewer #1 all minor points parsed
[ ] Reviewer #2 all bullets parsed separately
[ ] Reviewer #3 all points parsed
[ ] Every point categorized
[ ] Every point assigned an action type
[ ] Evidence needed to close each point written
```

### 17.2 Experiment/code checklist

```text
[ ] Repo cloned/fetched
[ ] Git commit recorded
[ ] `git status` saved
[ ] Dependencies documented
[ ] Dataset/splits saved
[ ] Seeds saved
[ ] Metrics defined consistently
[ ] Baselines fair or caveated
[ ] Tests/verify script exist
[ ] Results machine-readable
[ ] Logs saved
[ ] Blockers documented
```

### 17.3 Manuscript checklist

```text
[ ] Title matches evidence
[ ] Abstract matches evidence
[ ] Contributions match evidence
[ ] Method clarifies implementation status
[ ] Dataset details complete
[ ] Baselines complete or caveated
[ ] Ablations complete or caveated
[ ] Statistics added if requested
[ ] Efficiency added if requested
[ ] Limitations honest
[ ] Future work realistic
[ ] No unsupported claims remain
[ ] All edits highlighted if requested
```

### 17.4 Response checklist

```text
[ ] Editor response included
[ ] Reviewer #1 point-by-point response complete
[ ] Reviewer #2 point-by-point response complete
[ ] Reviewer #3 point-by-point response complete
[ ] Every response has manuscript-change location
[ ] Infeasible requests answered honestly
[ ] Tone polite and non-defensive
[ ] No “fixed only” responses
[ ] No invented evidence
```

### 17.5 LaTeX validation checklist

```text
[ ] Manuscript compiles, or compile unavailable is documented
[ ] Response document compiles, or compile unavailable is documented
[ ] No fatal LaTeX errors
[ ] Overfull boxes fixed if material
[ ] Wide tables constrained
[ ] Title fits page/column
[ ] Figures/tables do not collide
[ ] Citations resolve
[ ] References resolve
[ ] Labels unique
[ ] Bibliography complete
```

### 17.6 Final submission checklist

```text
[ ] Revised PDF ready
[ ] Revised source ready
[ ] Response/revision notes ready
[ ] Figures ready
[ ] Supplementary files ready
[ ] Code/repository link works
[ ] Author info checked
[ ] Journal upload requirements checked
[ ] Final claims match final evidence
```

---

## 18. Standard Deliverables

A complete revision workflow should produce:

```text
PAPER_VERSION_COMPARISON.md
REVIEWER_ACTION_PLAN.md
EXPERIMENT_EXECUTION_PLAN_FOR_PARTNER.md
DEVELOPER_FIX_REQUEST.md
UPDATED_RESULTS_REVIEW.md
revised_manuscript.tex
revised_manuscript.diff
REVISION_EDIT_LOG.md
FINAL_STATIC_VALIDATION.md
response_to_reviewers.tex
RESPONSE_VALIDATION.md
RESPONSE_FORMAT_FIX_VALIDATION.md
submission_package_manifest.md
```

If a deliverable is not needed, state why.

---

## 19. Forbidden Behaviours

Never:

- fabricate experiments,
- fabricate p-values,
- silently drop reviewer comments,
- hide failed results,
- claim unavailable datasets were used,
- claim code generation from PPL alone,
- claim official implementation when using a surrogate,
- replace old reviewed results against author instruction,
- edit numerical results manually to look better,
- submit without compiling or documenting why compile was unavailable,
- leave internal notes in the manuscript,
- use vague response-letter answers like “done” or “fixed.”

---

## 20. Session End Protocol

Before ending any write-up-review session:

1. Re-read the user request.
2. Re-read the temporary checklist.
3. Confirm every item is satisfied or tracked as a gap.
4. Save final deliverables.
5. Run validation.
6. Update changelog.
7. Update audit/todo if gaps remain.
8. Delete temporary thinking files.
9. Present the main deliverable file.
10. State clearly what was verified and what was not verified.

---

## 21. Final Principle

A reviewer response is not a debate transcript. It is a proof package.

The revised write-up proves the scientific claim.  
The response letter proves that every reviewer concern was understood and handled.  
The repository/results package proves that the evidence is reproducible.  
The validation files prove that nothing was silently broken during revision.

If any of those four proofs are missing, the revision is not finished.
