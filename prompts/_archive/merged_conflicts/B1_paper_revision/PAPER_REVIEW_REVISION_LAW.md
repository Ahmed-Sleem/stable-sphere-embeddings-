# write-up Review Revision Law — General Reusable Rules

> **Part I (Sections 0-21)** is the original workflow.
> **Part II (Sections 22-34)** appends field lessons from completed revisions.
> Where the two disagree, Part II wins.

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

---

# PART II — Field Lessons (Appended)

> Sections 22-34 were added after a completed Word-based medical-imaging revision in which
> reviewer-reported figure defects had to be diagnosed from published artefacts alone, the
> original code and data were gone, and the pipeline was rebuilt and rerun by the author on
> Kaggle. Everything below is generalised. Where Part I and Part II disagree, Part II wins,
> because it was written from observed failures.

---

## 22. Non-Source Manuscripts (Word, PDF, Docs)

Part I assumes LaTeX. Many revisions are `.docx`. When they are:

### 22.1 Treat the container as a zip

A `.docx`/`.pptx`/`.xlsx` is a zip. Every audit below runs without opening Word:

```bash
cp uploads/manuscript.docx.txt work/m.zip
unzip -o -q work/m.zip -d work/m/
# body text:      work/m/word/document.xml
# images:         work/m/word/media/
# image mapping:  work/m/word/_rels/document.xml.rels
```

Extract readable text with a paragraph-preserving strip, not a naive tag strip:

```python
s = re.sub(r'</w:p>', '\n', xml)
s = html.unescape(re.sub(r'<[^>]+>', '', s))
```

### 22.2 Section 14 equivalents for Word

There is no compile step. Replace it with structural assertions:

```text
[ ] python-docx opens the file without error
[ ] zipfile.testzip() returns None
[ ] paragraph count matches expectation
[ ] table count unchanged (or the change is intended and listed)
[ ] media part count matches the number of figures actually referenced
[ ] every r:embed rId resolves to an existing media part
[ ] every media part is referenced by at least one rId (no orphans)
[ ] document order of captions/sections is what you think it is
```

### 22.3 Never delete a media part without its relationship

Deleting `word/media/imageN.png` from the zip while leaving its
`<Relationship>` in `word/_rels/document.xml.rels` **corrupts the file**.
The document opens nowhere and python-docx raises `KeyError`.

Correct order:

1. remove the drawing/run from `document.xml`,
2. remove the matching `<Relationship Id=... Target="media/imageN.png"/>`,
3. only then drop the media part from the zip,
4. reopen the file and assert it is valid.

Always keep a backup before touching package internals.

---

## 23. Figures Are Evidence — Audit Their Pixels

A reviewer complaint about a figure is a **measurable claim**. Do not answer it from prose.
Extract the image and quantify it.

### 23.1 The one-axis test

For any heat map, saliency map, attention map, or overlay, fit a one-axis-only model
and report the variance explained:

```python
def axis_r2(h):
    h = np.asarray(h, float); v = h.var()
    if v < 1e-10:
        return 1.0, 1.0, True                      # constant / dead
    col = 1 - ((h - h.mean(0)[None, :]) ** 2).mean() / v
    row = 1 - ((h - h.mean(1)[:, None]) ** 2).mean() / v
    return col, row, False
```

Interpretation table — memorise this:

| x-only R² | y-only R² | meaning |
|---|---|---|
| ~1.00 | ~0.00 | vertical banding: the map varies along x only |
| ~0.00 | ~1.00 | horizontal banding |
| **~1.00** | **~1.00** | **degenerate/blank map — NOT banding** |
| < 0.6 | < 0.6 | healthy two-dimensional structure |

**Never conflate the third row with the first.** A guard that only tests one axis will
report "banding" on an all-zero image and send you chasing the wrong bug.

### 23.2 Crop borders before measuring

White margins, titles, and figure padding dilute the statistic and can hide a
defect entirely. A figure measured at `x-only R² = 0.81` looked acceptable; cropping
30 px off each edge revealed the true value of **1.000**. Always measure the interior.

### 23.3 Isolate the overlay from the underlay

For a colour map composited on a greyscale image, the greyscale carries anatomy and
the colour carries the signal. Separate them before measuring:

```python
overlay = rgb[:, :, 0] - rgb[:, :, 2]   # R-B isolates a jet/turbo overlay well
```

Test R-G, G-B, and R-B and use whichever is most sensitive for the colormap in use.

### 23.4 Recover the native resolution

The periodicity of the artefact tells you what the underlying tensor was:

- resample the 1-D profile to N samples for a range of N, reconstruct, and take the
  N that minimises reconstruction error;
- compare that N against the architecture's natural grid
  (e.g. a 224/16 ViT gives 14x14 = 196 patch tokens);
- an exact match is proof of the reshape that was actually used.

This is how a rendering bug is proven from a published PNG with no code present.

### 23.5 Check every panel and every figure, not one

A figure block can contain more than one image. Enumerate images **in document order**
and test each. In this session three superseded images survived the first fix because
each figure block held two pictures and only the second of each pair was replaced.

```python
for i, c in enumerate(doc.element.body):
    if 'blip' in c.xml:
        ids = re.findall(r'r:embed="(rId\d+)"', c.xml)
        print(i, [rels[x] for x in ids])     # expect ONE per figure block
```

---

## 24. Rebuilding a Lost Pipeline

Reviewer asks for something the original code can no longer produce. The code, the
checkpoints, and the environment are gone. Part I says write a blocker note. That is
the fallback, not the first move.

### 24.1 Establish feasibility before choosing disclosure

Ask, in order:

1. Is the dataset public? (most benchmark datasets are)
2. Is the model standard? (a named backbone from `timm`/HuggingFace usually is)
3. **Does the manuscript itself specify the recipe?** Sections on experimental setup
   normally give optimiser, learning rate, schedule, epochs, batch size, class weights,
   augmentation, and splits.
4. Can the author execute a notebook anywhere (Kaggle, Colab, a lab machine)?

If 1-4 are yes, **you do not need the original code. You need code that does what the
write-up says was done.** Rebuilding is usually hours, not weeks, and converts the weakest
answer in the letter into the strongest.

### 24.2 Ask the author before choosing the route

This is a Section 7 confirmation gate. Offer, with a recommendation:

```text
A. Recommended: regenerate the artefact from the write-up's own described recipe.
B. Disclose the limitation honestly and change nothing.
C. Remove the affected figure/section.
```

Warn explicitly when option C guts the write-up's title or headline contribution — that is
usually a rejection route, not a revision route.

### 24.3 Reconstruct from the manuscript, and cite where each setting came from

Put the provenance in the code so the author can check it:

```python
CFG = dict(
    batch_size = 32,     # Sec 5.1
    epochs     = 30,     # Sec 5.1
    lr         = 1e-4,   # Sec 5.1, Adam
    w_minority = 2.88,   # Sec 5.1, class-weighted loss
)
```

If a needed setting is genuinely absent from the write-up, that is a finding: note it,
choose a documented default, and tell the author which knob you invented.

### 24.4 A regenerated artefact is not a new result

Regenerating a *figure* does not license changing *numbers*. Keep them separate:

- the figure is a rendering of the model's behaviour → replaceable;
- the reported metric came from the original run → **not** replaceable without an
  explicit author decision (Section 1.3, Section 7).

A rebuilt run will not reproduce the original metric exactly — different seed,
different split, different library versions. Expect a gap and decide the disclosure
policy with the author **before** writing any sentence about it.

---

## 25. Author-Run Code: Build It To Survive Kaggle

Assume the author executes on Kaggle or Colab: session limits, random restarts,
no persistent environment, and a non-expert operator. Design for that.

### 25.1 Mandatory properties of any handoff script

```text
[ ] single file, paste-and-run, no repo checkout required
[ ] no CLI arguments; a CONFIG dict at the top
[ ] auto-discovers the dataset path instead of hardcoding it
[ ] saves a checkpoint whenever the tracked metric improves
[ ] a separate RESUME script that loads the checkpoint and skips training
[ ] a quick_test flag that runs 1-2 epochs for a pipeline smoke test
[ ] prints progress every epoch so a stalled run is visible
[ ] writes all outputs to one directory
[ ] emits a machine-readable report, not just pictures
[ ] self-checks its own output and fails loudly on a bad artefact
```

### 25.2 Always ship the resume path

The expensive phase must run once. Deliver two scripts:

```text
train_and_generate.py   # trains, checkpoints, produces artefacts
resume_from_checkpoint.py  # loads checkpoint, regenerates artefacts only
```

Every follow-up fix then costs minutes instead of an hour, and a crash late in the
pipeline does not destroy the training run. In this session the first artefact crash
happened *after* training; without a resume path it would have cost a full rerun.

### 25.3 Auto-discover inputs

```python
ROOTS = glob.glob("/kaggle/input/**/<expected_dir>", recursive=True)
assert ROOTS, "Dataset not attached. Add Data -> search '<name>' -> Add."
ROOT = sorted(ROOTS, key=len)[0]
```

Assertion messages are the author's error handling. Write them as instructions.

### 25.4 Write the operator instructions as a separate file

Include: accelerator setting, internet toggle, exactly which dataset to attach and by
which uploader, expected console output for the first minute, expected runtime,
which files to download, and a troubleshooting table for the three or four errors
that are actually likely (`module not found`, OOM, dataset missing, wrong accelerator).

### 25.5 Never let a companion artefact abort the primary one

Guard the deliverable strictly and the optional extras leniently:

```python
check(primary_artifact, strict=True)     # must be correct, or stop
check(optional_artifact, strict=False)   # warn, save anyway, keep going
```

A blocking assertion on a secondary output cost a full run in this session.

---

## 26. Framework Traps Worth Pre-empting

Generic lessons that recur across rebuilds:

- **Fused attention hides attention weights.** Modern implementations may use fused
  kernels and return nothing inspectable. Hook the projection and recompute the
  weights yourself rather than depending on a `return_attention` flag.
- **Per-sample selection with advanced indexing is a silent bug.**
  `out[:, out.argmax(1)]` builds a `B×B` block and mixes samples. Use
  `out.gather(1, idx)`. Verify on a 3x2 toy tensor before trusting it.
- **A CNN recipe may not transfer to a transformer.** Grad-CAM's `ReLU` assumes
  non-negative feature maps; transformer block outputs are signed, so `ReLU` can zero
  the entire map. Use magnitude, or detect the dead case and fall back.
- **Grayscale adaptation of a pretrained RGB stem**: sum the input-channel weights,
  do not slice one channel, or you discard two thirds of the pretrained filter.
- **Any 1-D→2-D reshape is a suspect.** `reshape(1, -1)` where `reshape(g, g)` was meant
  is invisible in the tensor shapes downstream and only shows up in the rendered output.

Add a unit assertion for each of these in the handoff script rather than trusting them.

---

## 27. Verify Prose Against Reality, Claim by Claim

Generated response prose fabricates verification steps. This happened twice in one
session, in text that had already passed structural review.

### 27.1 The two failure shapes

1. **Invented method** — "we verified this directly against our data-loading and
   training code" when no code existed.
2. **Invented change** — "nine previously uncited references resolved throughout
   Sections 2.1-2.3" when exactly one paragraph had been added and the scope lock
   forbade the rest.

### 27.2 Structural audits do not catch this

Word counts, stub detection, placeholder scans, and politeness checks all pass on a
confident lie. Only a claim-by-claim comparison catches it.

### 27.3 Mandatory truth check before delivery

Enumerate every factual assertion in the response letter and test each against the
manuscript or the artefact:

```text
CLAIM: "<verbatim sentence from the letter>"
TYPE:  did-X | changed-Y | value-Z
TEST:  <grep, table read, image measurement, file diff>
RESULT: TRUE / FALSE
```

Two categories deserve special suspicion:

- every sentence containing **"we verified / we confirmed / we checked / we ran"** —
  did that action actually execute in this session?
- every **"Change in manuscript"** line — does that change exist at that location?

### 27.4 Check each answer for internal contradiction

A single answer contradicted itself across paragraphs: it asserted the training
configuration was affected, then stated the relevant section was unchanged. Read each
comment's full answer as a unit, separately from the document-wide consistency scan.

---

## 28. Editing Generated Deliverables Safely

When a build script regenerates the deliverable, patches to that script are the real
edit surface, and they fail quietly.

### 28.1 Guard every replacement

```python
assert old in s, f"pattern not found: {old[:60]}"
s = s.replace(old, new)
```

An unguarded `str.replace` whose pattern does not match returns the string unchanged,
the script re-runs successfully, and the defect survives a "passing" build. This
happened with a pattern split across two source lines containing an en-dash.

### 28.2 Locate the true text first

`grep -n` the actual source before writing a pattern. Do not reconstruct it from
memory or from rendered output — line breaks, en-dashes, non-breaking spaces, and
smart quotes will not match.

### 28.3 Re-verify the rendered output, not the script

After every regeneration, re-open the produced file and re-run the checks. The script
being correct is not evidence that the artefact is correct.

### 28.4 Keep the build idempotent and backed up

Re-running must be safe. Copy the deliverable to `_backup_before_<change>.docx`
before each structural edit, and say the backup path out loud to the author.

---

## 29. Automated Term Scans Produce False Positives

Forbidden-term scans are valuable and noisy. Every hit must be printed with context
before it is believed.

Real false positives from this session:

| pattern | matched inside |
|---|---|
| `code` | Uni**code** |
| `script` | manu**script**, de**script**ion |
| `retrain` | p**retrain**ed |
| `confine` | **confine**d to the per-class breakdown |
| `\b\d{2,4}\b` | "2,312" → "312" |

Rules:

- print ±80 characters of context for every hit;
- prefer word boundaries and full literal phrases over short substrings;
- mask known-safe containers before scanning (`text.replace("manuscript","")`);
- **scan tables too** — `python-docx` `paragraphs` does not include table cells, and a
  summary row was nearly missed because of it.

---

## 30. Disclosure Policy Is the Author's Decision

How much internal detail reaches the reviewer is **not** a technical judgement.
It is the author's call, and it must be asked, not assumed.

### 30.1 Default to minimal

A response letter is not a confession. The reviewer needs:

1. acknowledgement of the point,
2. what was wrong, stated plainly and briefly,
3. what was changed,
4. where to find it.

They do not need: which tools were used, what infrastructure was available, who ran
what, what could not be accessed, how long it took, or what else was discovered.

### 30.2 Things to keep out unless the author asks otherwise

```text
tool and platform names
statements about code, data, or checkpoint availability
statements that something could not be re-run or re-verified
new metric values from a rebuild that the write-up does not report
offers to withdraw, remove, or narrow a contribution
speculation about causes that were not confirmed
apologies beyond one, and self-criticism beyond the facts
```

### 30.3 Do not volunteer a menu of retreat options

Offering the editor a choice such as "remove the analysis, or confine the contribution"
invites the more damaging option. State the correction; offer to follow further
guidance; stop.

### 30.4 Honesty and minimalism are compatible

Say nothing false. Say nothing unnecessary. "We identified an error in the rendering
of the attention maps ... the rendering step has been corrected ... the figures have
been regenerated" is entirely true and discloses no operational detail.

### 30.5 Purge disclosure everywhere, not just where it was written

Hedging language propagates. After a disclosure policy change, sweep the **whole**
manuscript: caveat sentences had also been placed in the results section and the
limitations section, and both survived the first pass. Grep the forbidden vocabulary
across both documents and read every hit.

---

## 31. Response Letter — Additional Content Rules

Extends Section 13.

### 31.1 Quote the comment verbatim

Reproduce each comment in full before answering it. It proves nothing was
paraphrased away, and it lets the reviewer read the letter without their own file.

### 31.2 Always give the location, with specificity

Every answer ends with where to look. Section number, table number, figure number,
or "Abstract, first sentence". A "Change in manuscript" line with no location is not
an answer. If a change spans several places, list them all.

### 31.3 Name the defect concretely, in one or two sentences

"An error in the visualisation" is not an answer. "The values were written as a single
row and stretched across the image width instead of being arranged on the NxN grid"
is. Concreteness demonstrates a real diagnosis without exposing operations.

### 31.4 State plainly which reported values did not change

When correcting anything numerical or graphical, say explicitly what was **not**
affected. It closes the reviewer's natural follow-up question before it is asked.

### 31.5 Arithmetic beats assertion

Where a reviewer found a numerical inconsistency, prove the resolution with arithmetic
they can check themselves — an impossible subset, a partition that reproduces the
published totals exactly, a public dataset's known distribution. This needs no
internal access and is verifiable from the write-up alone.

### 31.6 Offering more than was asked is good, if it is cheap and relevant

Adding extra examples of a corrected figure demonstrates the fix generalises beyond
the cases the reviewer saw. Announce it in one sentence in the relevant answer and in
the change line. Do not let it grow into unrequested scope.

### 31.7 Keep answers short

Two to four short paragraphs per comment. If an answer exceeds that, it is usually
carrying internal reasoning that belongs in the working notes.

---

## 32. Scope Lock

When the author says "only what the reviewers asked", that is a hard constraint on
the manuscript, and it is easy to violate accidentally.

### 32.1 Record author-found defects, do not fix them

An independent audit will find real problems no reviewer raised — impossible metric
values, mislabelled related-work rows, unit errors, missing captions, duplicated
captions, internally inconsistent figures. Under a scope lock these stay **in the
manuscript** and go **in the working notes**.

Keep the list explicit and re-assert its absence in the final audit:

```text
[ ] none of the author-found defects were silently corrected
```

### 32.2 Distinguish a measurement from a transcription

Measurements are untouchable. A demonstrable transcription error — a subset larger
than its parent set — may be corrected, because it is a typo about data rather than a
change to data. Get this distinction confirmed by the author once, then apply it
consistently.

### 32.3 State residual risk honestly to the author

If a scope lock leaves part of a reviewer's request unaddressed, tell the author which
comment is likely to come back, and why. That is the author's decision to accept.

---

## 33. Incomplete Reviewer Records

Reviewer numbering reveals what is missing. If a letter contains comments #3, #4, #12,
#13, then #1, #2, #5-#11 exist and were not supplied.

- Count and state coverage explicitly: "N of approximately M comments are answerable
  from the material provided."
- Ask the author for the missing round; do not silently answer only what you can see.
- If it cannot be produced, include one courteous sentence noting those points were
  addressed in the previous revision and inviting the reviewer to flag anything
  outstanding.
- If a previous round's letter was never sent at all, apologise once, briefly, in the
  opening — and never again.

---

## 34. Session-End Additions

Extends Section 20. Before declaring a Word/figure-based revision complete:

```text
[ ] every reviewer comment quoted verbatim and answered
[ ] every answer carries an explicit manuscript location
[ ] every "we did X" sentence in the letter verified against what ran
[ ] every "Change in manuscript" line verified against the manuscript
[ ] every replaced figure re-measured INSIDE the final container
[ ] no superseded figure survives anywhere in the document
[ ] media parts and relationships consistent; no orphans; file opens
[ ] tables byte-identical to the original unless a change was requested
[ ] every reported value in the original still present and unchanged
[ ] forbidden-term scan run over BOTH documents, every hit read in context
[ ] author-found, out-of-scope defects still present and still logged
[ ] backups exist for every structural edit, and their paths were stated
[ ] outstanding author-side items listed explicitly
    (author names, affiliations, highlight/track-changes decision,
     supplementary files, journal upload checklist)
```

Close by telling the author, in plain language: what changed, what the letter says,
which files to submit, and what remains for them to do. Not a file dump — a summary
they can act on.
