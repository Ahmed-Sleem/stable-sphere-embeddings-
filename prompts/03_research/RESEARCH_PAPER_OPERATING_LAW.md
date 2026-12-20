# Research write-up Operating Law — Modular Master Orchestrator (v2)

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

> **Modularized (v2):** The 180 KB monolithic original is archived safely at `../_archive/merged_conflicts/C2_research_law_and_legacy/RESEARCH_PAPER_OPERATING_LAW.md`. To prevent version drift and keep AI context windows small, **this file holds the master sequence, governance rules, workspace schema, and record templates, and delegates each phase to the current authoritative standalone playbook below.**
>
> **Broad non-write-up research** (reports, theses, general discovery): start with `RESEARCH_DISCOVERY_VALIDATION_AND_PUBLICATION_LAW.md`.

## Phase-to-Playbook Routing Table (Single Source of Truth)

| Phase | Name | Authoritative File to Open |
|---:|---|---|
| 1 | Idea Generation | `IDEA_GENERATION_PROMPT.md` |
| 2 | Idea Improvement | `IDEA_IMPROVEMENT_PROMPT.md` |
| 3 | Background Research | `BACKGROUND_RESEARCH_PROMPT.md` *(Optional Strict Q1/Q2 mode)* |
| 4 | Organize Background Research | `ORGANIZE_BACKGROUND_RESEARCH_PROMPT.md` |
| 5 | Dataset Search & Selection | `DATASET_SEARCH_PROMPT.md` |
| 6 | Proof of Concept (POC) & GO/NO-GO | Appendix D below *(superseded `.txt` archived)* |
| 7 | Research Plan | Use `../00_core/PLAN_CREATION_PLAYBOOK.md` *(superseded `.txt` archived)* |
| 8 | Formal Research Proposal (if needed) | `RESEARCH_PROPOSAL_GUIDE.md` |
| 9 | Experiment Code Generation | `EXPERIMENT_CODE_MASTER_RULES.md` *(v2: single-cell Kaggle, 3–5 seeds, stdout-only)* |
| 10 | Run Experiments & Review Results | `EXPERIMENT_CODE_MASTER_RULES.md` §9 + Appendix F below |
| 11 | write-up Building, Writing & Visuals | `PAPER_BUILD_PLAYBOOK.md` *(or chapters in `paper_build_playbook_chapters/`)* + `FIGURE_MASTER_RULES.md` |
| 11b | Academic Polishing (optional) | `../04_skills/academic-humanizer-q1.md` *(never mix with casual `../04_skills/humanizer.md`)* |
| 12 | Project Naming | `PROJECT_NAMING_PROMPT.md` |
| 13 | Self-Review (Peer Review Simulation) | `PEER_REVIEW_PROMPT.md` *(`QUICK` 6-line or `FULL` report)* |
| 14 | write-up Revision from Reviewer Comments | `PAPER_REVISION_PLAYBOOK.md` *(LaTeX only, append-only old results, minimal disclosure)* |
| 15 | GitHub Project Upload | `../01_engineering/GITHUB_PROJECT_UPLOAD_LAW.md` *(generic; personal prefs only if requested)* |

---

## 0. The Governing Standard

### 0.1 Take the time required; do not ship a plausible-looking shortcut

**Time pressure is never a reason to omit reasoning, evidence, validation, or disclosure.** The target is rigorous, complete, traceable work — not merely a fluent explanation, a green test, an attractive chart, or a working demo.

"Complete" in research does **not** mean claiming certainty where uncertainty remains. It means applying the strongest available process:

1. identify every material requirement and assumption;
2. investigate relevant prior work and counter-evidence;
3. preserve raw evidence and provenance;
4. design a falsifiable question and a fair comparison;
5. test the claimed mechanism and the intended real outcome separately;
6. document failures, limits, and unresolved gaps honestly; and
7. refuse to call work complete until every requirement is proved or explicitly tracked as incomplete.

A research deliverable is complete only when it is **truthful, internally consistent, reproducible to the stated level, and matched to the user's actual request**.

### 0.2 Reality wins

When a chat summary, memory, filename, screenshot, README, result table, notebook output, source code, artifact hash, or actual command output disagree, use this precedence:

```text
immutable/raw artifact + directly observed command output
    > versioned code/config/data manifest
    > machine-readable derived result
    > signed/dated human report
    > user-provided console transcript
    > documentation/README
    > summary/memory/inference
```

Never rely only on memory or previous summaries. Verify directly before claiming.

### 0.3 No overclaiming

Never claim any of the following without direct evidence:

- an experiment was run, reproduced, or passed;
- a result generalizes beyond the evaluated data, split, task, hardware, or model;
- statistical significance, causality, robustness, safety, privacy, security, novelty, patentability, or production readiness;
- that a prototype/surrogate is an official implementation;
- that data are leakage-free, licensed, private, or deleted when the required audit is incomplete;
- that a model's loss/perplexity/latency proxy proves functional task quality;
- that a write-up is "first," "state of the art," "best," "unrivaled," "revolutionary," or "groundbreaking" without a current, direct prior-art assessment.

If a result is limited, state the limitation at the point where the result is presented — not only in a distant appendix.

**Humility rule (from the write-up-writing prompts):** We are scientists, not salespeople. Always **underestimate slightly** rather than overstate. Let the strong results impress the reader, not strong adjectives.

| Avoid | Use |
|---|---|
| "We are the first," "The best," "Unrivaled," "Revolutionary," "Groundbreaking" | "We demonstrate," "Results suggest," "Our approach achieves competitive performance," "We observe improvements in..." |

### 0.4 The mandatory checklist rule

Before **every non-trivial task**, create an atomic checklist in:

```text
_working_docs/thinking/
```

Each checklist must begin with:

```md
# DELETE AFTER: <exact condition for deletion>
```

Checklist rules:

- One line per explicit and implied requirement.
- Include scientific, technical, data, safety, documentation, and handoff requirements — not only the visible deliverable.
- **Tick an item only after a command, artifact, inspection, or documented manual check proves it.** A statement such as "I wrote it," "it looks right," or "it compiles" is not proof.
- Before reporting completion, compare the original request and checklist **line by line**. Complete every unticked item now or turn it into a named permanent gap.
- Delete temporary thinking files only after the deliverable is validated, permanent records are updated, and the deliverable is presented. Never leave temporary reasoning as the only record of an important decision.

### 0.5 A check that cannot fail is not a check

For each new automated validator/test, deliberately violate the condition it guards, observe the failure for the correct reason, then restore the real artifact and rerun it successfully. If the negative control does not fail, the check is inadequate. Repair the check; do not weaken it to obtain green output.

### 0.6 Efficient writing discipline

When producing or editing any deliverable — code, write-up text, research plans, proposals, or this very rules file — **use append, add, copy-paste, and extend instead of rewriting from scratch.** This preserves provenance, avoids losing data, and costs less than rebuilding.

Concretely:

1. **Preserve existing content.** When a section already exists and is correct, do not rewrite it. Edit only the part that changed.
2. **Append before replacing.** When adding results, citations, sections, or code modules, add them after or alongside existing material rather than overwriting unless the author explicitly approves replacement.
3. **Guard every replacement.** When a replacement is necessary, assert the old text exists first, then replace, so a silent no-match does not leave a defect undetected:
   ```python
   assert old in s, f"pattern not found: {old[:60]}"
   s = s.replace(old, new)
   ```
4. **Copy-paste proven structures.** Reuse templates and patterns that already work rather than reinventing them each time.
5. **Never reconstruct from memory.** When editing a source file, `grep -n` the actual text first. Line breaks, en-dashes, non-breaking spaces, and smart quotes will not match a reconstruction from memory or rendered output.

---

## 1. Non-Negotiable Principles

### 1.1 Confirmation before irreversible decisions

Use multiple-choice confirmation questions before deciding any major research route:

- write-up scope/title,
- whether to add/replace/append results,
- whether to run more experiments,
- how to handle failed or zero results,
- how to handle unavailable datasets/resources,
- whether to submit with limitations,
- whether to preserve or replace old tables,
- disclosure policy (how much internal detail reaches the reviewer or the public),
- naming decisions,
- public vs private repository.

Never assume the author's preference for these.

### 1.2 Reviewer requests first, recommendations second

Do what reviewers asked first. Any additional recommendation must be explicitly marked:

```text
[RECOMMENDATION — ADDED]
```

Do not expand the project with unrelated experiments or cosmetic work that reviewers did not ask for unless required for correctness, reproducibility, or journal submission.

### 1.3 Preserve originals and append safely

- Never overwrite uploaded, published, reviewed, or raw original files. Copy/rename before conversion; verify byte identity with a hash when it matters.
- Preserve prior reports, previous result tables, failed attempts, and reviewed manuscripts unless the author explicitly authorizes replacement.
- When extending a manuscript, plan, or codebase, **append new versioned material/appendices** when possible. Do not silently rewrite away earlier evidence or limitations.
- Keep a change log explaining what changed, why, and what evidence supports the change.

### 1.4 Separate layers of claim

| Layer | Allowed wording |
|---|---|
| Concept | "A possible architecture is…" |
| Mechanism | "The design is intended to…" |
| Hypothesis | "We will test whether…" |
| Observed mechanism | "In the stated environment, the invariant passed…" |
| Benchmark result | "On the stated split and budget, the method achieved…" |
| General claim | "Evidence currently supports only the evaluated scope…" |
| Product claim | "Not appropriate until reliability, security, governance, and user validation are complete." |

Never leap from a conceptual mechanism to a general product claim.

---

## 2. The Master Sequence

A research-write-up project flows through a fixed pipeline. The agent executes each stage in order; each stage has a gate that must pass before the next begins. Stages may loop back (a failed POC sends you back to idea improvement), but no stage is skipped.

```text
┌─────────────────────────────────────────────────────────────────────────────┐
│  STAGE 1   IDEA GENERATION                                                  │
│            Generate novel, data-compatible, Q1-impact research ideas.       │
│            Produce idea cards.                                              │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 2   IDEA IMPROVEMENT                                                 │
│            Refine the selected idea: lateral brainstorm, logic/scope/       │
│            structural/novelty angles. Stop and wait for author selection.   │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 3   BACKGROUND RESEARCH                                              │
│            Four-pillar search: historical, theoretical, philosophical/      │
│            methodological, recent trends. Dual-state awareness.             │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 4   ORGANIZE BACKGROUND RESEARCH                                     │
│            Thematic sections, citation integrity, no data loss.             │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 5   DATASET SEARCH                                                   │
│            Benchmark datasets, 1-2 line load code, license, SOTA baselines. │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 6   PROOF OF CONCEPT (POC)          ◄── GATE                         │
│            Small, real-data, <60s PoC.                                      │
│            Decision: GO / NO-GO / REFINE.                                   │
│                        │                                                    │
│              ┌─────────┴──────────┐                                         │
│              │ NO-GO or REFINE    │──► return to Stage 1 or 2               │
│              └─────────┬──────────┘                                         │
│                        │ GO                                                 │
│                        ▼                                                    │
│  STAGE 7   RESEARCH PLAN                                                    │
│            Problem foundation, methodology, test plan, statistical rigor,   │
│            ablation, robustness, preemptive weakness mitigation.            │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 8   RESEARCH PROPOSAL (when a formal proposal is required)           │
│            Full proposal: golden thread, synthesis matrix, power analysis,  │
│            timeline, budget, ethics.                                        │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 9   EXPERIMENT CODE GENERATION                                       │
│            Complete, self-contained code. Caching/resume, all metrics       │
│            printed, no synthetic data, resource-appropriate.                │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 10  RUN EXPERIMENTS & REVIEW RESULTS                                 │
│            Execute, collect raw artifacts, check for contradictions,        │
│            classify each requirement Satisfied/Partial/Missing/Invalid.     │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 11  write-up WRITING                                                    │
│            Standards, signature style, visualization, section-by-section.   │
│            Two variants: general (any field) and advanced (technical/IEEE). │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 12  PROJECT NAMING                                                   │
│            Brand-strategist naming: descriptive/evocative/abstract/acronym. │
│            Q1-aligned, memorable, scalable.                                 │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 13  SELF-REVIEW (Peer Review Simulation)                             │
│            7-dimension critical review. Decision recommendation.            │
│            Fix issues found before submission.                              │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 14  write-up REVISION (if reviewer comments arrive)                     │
│            Parse comments, confirmation gate, experiments if needed,        │
│            surgical edits, point-by-point response letter, validation.      │
│                        │                                                    │
│                        ▼                                                    │
│  STAGE 15  GITHUB UPLOAD                                                    │
│            Sanitization pass, README, license, secret scan, public tree.    │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Hard rule:** The POC gate (Stage 6) is the single most important checkpoint. If the POC says NO-GO, you do **not** proceed to planning, coding, or writing. You return to idea generation or improvement, or you record an honest blocker and discuss with the author.

---

## 3. Required Workspace and Records

### 3.1 Think in temporary files

Before non-trivial work, create thinking files under:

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
03_mapping_<task>.md     # optional reviewer-comment or idea-to-evidence mapping
```

Delete temporary thinking files only after the final deliverable is created, validation is run, and permanent logs are updated.

### 3.2 Permanent working records

Maintain permanent records outside the thinking folder:

```text
_working_docs/AUDIT_AND_TODO.md
_working_docs/IMPLEMENTATION_LOG.md
_working_docs/CHANGELOG.md
```

Recommended additional permanent records:

```text
PROJECT_BRIEF.md
RESEARCH_QUESTION_AND_CLAIM_LEDGER.md
RELATED_WORK_SOURCE_LEDGER.md
RESOURCE_CATALOG.csv
DATASET_AND_SPLIT_MANIFEST.md
EXPERIMENT_REGISTRY.md
RESULTS_REVIEW.md
REPRODUCIBILITY_MANIFEST.md
RISK_ETHICS_AND_SECURITY_REGISTER.md
TEAM_HANDOFF.md
```

| Record | Required content |
|---|---|
| Audit/TODO | Every unresolved gap, risk, blocker, evidence limitation, owner, priority, next action. A gap is not closed without proof. |
| Implementation log | What was changed, files/artifacts touched, tests/commands run, observed output, limitations, and self-check. |
| Changelog | Session-level summary, validation, delivery/push status, next step. |
| Claim ledger | Every material claim; status; evidence artifact; limits; owner; planned evidence required to upgrade it. |
| Source ledger | Source ID, full reference, URL/DOI, publication/source status, access date, exact use, evidence maturity, notes. |
| Experiment registry | Experiment ID, question, preregistered decision rule, data/split, baselines, config, seeds, outputs, status. |
| Data/split manifest | Dataset version/hash/license, source URL, preprocessing, split logic/hash, allowed and prohibited fields, owner. |

### 3.3 Never overwrite originals

Always preserve uploaded/original files. If a file arrives as `.tex.txt`, `.ipynb.txt`, `.docx.txt`, or similar, create a renamed copy and verify byte identity:

```bash
cp uploads/write-up.tex.txt paper_versions/write-up.tex
cmp -s uploads/write-up.tex.txt paper_versions/write-up.tex
```

Do not alter the uploaded original.

### 3.4 Required repository structure (when code is involved)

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

A central verification command is mandatory:

```bash
bash scripts/verify.sh
```

It should run Python syntax checks, tests, import checks, config parsing, small smoke tests, and result-file presence checks.

---

## 4. Session Start Protocol

At the start of every session or after any context reset:

1. Read this operating law and any active project-specific rules.
2. Read the active audit/TODO, implementation log, recent changelog, project brief, and latest validation record.
3. List relevant files and incoming attachments.
4. Inspect repository state directly when a repository exists:
   ```bash
   git status --short --branch
   git branch -a
   git log --oneline -n 10
   ```
5. If no repository exists, record that fact. Never claim a commit, branch, push, deployment, or remote exists when it does not.
6. Verify live systems, datasets, APIs, notebooks, or files directly before relying on them.
7. If the active rules, actual files, and conversation summaries conflict, follow the actual files and record the discrepancy.

---

---

## 20. Efficient Writing Discipline

### 20.1 Append, add, copy-paste, extend — do not rewrite

When producing or editing any deliverable — code, write-up text, research plans, proposals, or this rules file — **use append, add, copy-paste, and extend instead of rewriting from scratch.**

1. **Preserve existing content.** When a section already exists and is correct, do not rewrite it. Edit only the part that changed.
2. **Append before replacing.** When adding results, citations, sections, or code modules, add them after or alongside existing material rather than overwriting unless the author explicitly approves replacement.
3. **Guard every replacement.** When a replacement is necessary, assert the old text exists first, then replace:
   ```python
   assert old in s, f"pattern not found: {old[:60]}"
   s = s.replace(old, new)
   ```
   An unguarded `str.replace` whose pattern does not match returns the string unchanged, the script re-runs successfully, and the defect survives a "passing" build.
4. **Copy-paste proven structures.** Reuse templates and patterns that already work rather than reinventing them each time.
5. **Never reconstruct from memory.** When editing a source file, `grep -n` the actual text first. Line breaks, en-dashes, non-breaking spaces, and smart quotes will not match a reconstruction from memory or rendered output.
6. **Re-verify the rendered output, not the script.** After every regeneration, re-open the produced file and re-run the checks. The script being correct is not evidence that the artefact is correct.
7. **Keep builds idempotent and backed up.** Re-running must be safe. Copy the deliverable to `_backup_before_<change>` before each structural edit, and state the backup path.

### 20.2 Automated term scans produce false positives (borrowed)

Forbidden-term scans are valuable and noisy. Every hit must be printed with context before it is believed.

Real false-positive patterns:

| pattern | matched inside |
|---|---|
| `code` | Uni**code** |
| `script` | manu**script**, de**script**ion |
| `retrain` | p**retrain**ed |
| `confine` | **confine**d to the per-class breakdown |
| `\b\d{2,4}\b` | "2,312" → "312" |

Rules: print ±80 characters of context for every hit; prefer word boundaries and full literal phrases over short substrings; mask known-safe containers before scanning; **scan tables too** — `python-docx` `paragraphs` does not include table cells.

---

## 21. Time Discipline

### 21.1 Take your time — no matter how long

**Duration is never a reason to ship something partial.** A thing done properly once costs less than the same thing done three times.

1. **Take the time it takes.** Read all inputs fully before acting. Think step-by-step before writing. Verify before claiming.
2. **Nothing half-built.** A feature is either finished and reachable, or it is hidden and logged as a gap. There is no third state, and a control that is visible but does nothing is the worst version of it.
3. **Trace the whole chain.** A change to a section implies its evidence, its citations, its figures, its tests, and its checks. Finishing the section is not finishing the change.
4. **No logical errors.** A thing that runs is not a thing that is correct. State the rule the code/prose is supposed to implement, then confirm it implements *that* rule and not a near neighbour of it.
5. **Self-validate, always.** Never report work as done on the strength of having written it. Prove it, then compare the proof against what was asked.
6. **Accuracy over speed.** When the code-generation prompt says "Take your time; accuracy is prioritized over speed" and the write-up-writing prompt says "Do not rush. Be careful. Be thorough. This is a top-tier publication" — honor that. The deadline pressure is internal, not scientific.

### 21.2 When to pause and ask

If a requirement is ambiguous, a decision is irreversible, or the evidence is insufficient to proceed truthfully, **stop and ask the author** rather than guessing. A question costs minutes; a wrong assumption costs a rerun, a retraction, or a rejection.

---

## 22. Mandatory Validation Checklists

### 22.1 Idea-generation checklist
```text
[ ] Data feasibility analysis performed
[ ] Literature gap scan performed
[ ] Q1 impact assessment performed
[ ] Logical validation performed
[ ] Each idea is novel (not generic/derivative)
[ ] Each idea is executable with available data only
[ ] Each idea has a falsifiable question form
[ ] Idea cards produced in the required format
[ ] Prior-art search performed before novelty claims
```

### 22.2 Background-research checklist
```text
[ ] Project state detected (Genesis or Validation)
[ ] Four pillars all covered (historical, theoretical, philosophical/methodological, recent)
[ ] Source quality verified (Q1/Q2, peer-reviewed, highly cited)
[ ] Every citation checked (Author, Year, Title, Context)
[ ] No hallucinated references
[ ] Source ledger populated
[ ] Output follows the required format
```

### 22.3 Dataset-search checklist
```text
[ ] Benchmark status verified
[ ] Publication-ready (used in Q1/top-tier venues)
[ ] Accessibility confirmed (Kaggle/HF/TFDS, 1-2 line load)
[ ] No barriers (no manual download/registration)
[ ] Currently available (not deprecated)
[ ] Each dataset documented fully (name, link, code, structure, metrics, SOTA, citations, use case, license)
[ ] License confirmed for academic use
[ ] Comparison table produced
[ ] Data card / split manifest created
[ ] Leakage audit performed
```

### 22.4 POC checklist
```text
[ ] Core value proposition analyzed
[ ] Real, public dataset selected (scaled to <5MB or <1000 rows)
[ ] PoC runs in <60 seconds
[ ] Self-contained Python script with all imports
[ ] Internal evaluation function included
[ ] Thresholds defined BEFORE writing decision logic
[ ] Verdict table produced
[ ] Test suite (3-5 asserts) included
[ ] Main execution block prints strategic recommendation
[ ] Feasibility analysis written
[ ] Risk assessment written
[ ] Final conclusion written
[ ] Gate decision recorded (GO / NO-GO / REFINE)
[ ] No placeholders in code
[ ] Honest NO-GO if idea is flawed
```

### 22.5 Research-plan checklist
```text
[ ] Problem statement defined with significance and gap
[ ] Research objectives with testable hypotheses and success criteria
[ ] Novelty declaration with differentiation
[ ] Theoretical foundation with justified assumptions
[ ] Complete test plan table (Test #, Name, Purpose, Method, Expected, Baseline)
[ ] Each test has WHAT/WHY/HOW/AGAINST WHAT/SUCCESS THRESHOLD
[ ] Dataset requirements with split rationale
[ ] Statistical rigor checklist completed
[ ] Ablation studies listed with what each proves
[ ] Robustness tests (sensitivity, generalization, scalability)
[ ] Failure case analysis
[ ] Anticipated reviewer concerns table
[ ] Limitations section plan
[ ] Required figures/tables listed
[ ] write-up structure outline
[ ] Fair-baseline conditions verified
[ ] Metrics defined before looking at results
[ ] Stop/go gates defined
```

### 22.6 Code-generation checklist
```text
[ ] Research plan fully read and comprehended
[ ] Dependencies mapped and execution order planned
[ ] Statistical validity verified
[ ] All metrics confirmed appropriate
[ ] Code is self-contained per experiment
[ ] Dependencies stated at start
[ ] Print-only output (no file saving, no plots)
[ ] All numbers printed (not summaries)
[ ] Exactly 3 random seeds
[ ] Statistical tests, CIs, p-values, effect sizes
[ ] Time and space complexity measured
[ ] Fixed seeds, explicit parameters
[ ] Caching and resume implemented
[ ] Self-test runs before main execution
[ ] No author-directed text in output
[ ] No synthetic data (real data only)
[ ] Resource-appropriate (fits stated compute budget)
[ ] Dependency map produced
[ ] Execution roadmap produced
[ ] Quality checklist passed for each experiment
[ ] Combined single snippet ready for direct run
```

### 22.7 write-up-writing checklist
```text
[ ] All provided files read carefully and completely
[ ] Author's vision captured (current state + future)
[ ] Implementation vs. vision mapped
[ ] Suitable references selected (only directly relevant)
[ ] Draft ideas filtered (only finalized/future-vision included)
[ ] Visual Hook at top of Introduction
[ ] Abstract purely textual (no URLs/links)
[ ] Narrative/conversational citations throughout
[ ] LaTeX/TikZ/PGFPlots code for all graphics (technical)
[ ] Philosophical grounding integrated (Roots section or contextual)
[ ] Socratic/interrogative structure throughout
[ ] Paragraph-based writing (bullets minimized — technical)
[ ] Limitations discussed explicitly and transparently
[ ] No salesman language; humility maintained
[ ] Repository/supplementary URL cited as formal reference
[ ] No Acknowledgments section
[ ] Correct venue format (IEEE 2-column / appropriate template)
[ ] Dynamic suitable length (~10pp / 8+pp) — complete, no repetition
[ ] All implementation details for new and baseline methods
[ ] All experimental results, tables, metrics included
[ ] Deep interpretation of results (not just numbers)
[ ] Unified, connected framework
[ ] Self-check performed for each part
[ ] MANDATORY: all needed experiments present to support every claim
[ ] MANDATORY: idea tested against a suitable amount of related work (enough strong baselines)
[ ] MANDATORY: idea tested on a suitable amount of datasets (enough to match claim scope)
[ ] MANDATORY: no fillers, no talking without meaning, not too sharp, pleasing to read, no drama, direct, factual, no overclaims
```

### 22.8 Naming checklist
```text
[ ] Input analyzed (themes, value props, audience)
[ ] Keywords brainstormed (roots, metaphors, Q1 energy)
[ ] All four naming frameworks applied (descriptive/evocative/abstract/acronym)
[ ] Generic and hard-to-say options eliminated
[ ] Each name has rationale and vibe check
[ ] Chosen name is short, lowercase, hyphenated (repo-ready)
```

### 22.9 Self-review checklist
```text
[ ] All 7 review dimensions assessed
[ ] Major weaknesses distinguished from minor issues
[ ] Constructive criticism provided
[ ] .docx review report produced
[ ] Decision recommendation with justification
[ ] All major concerns fixed or tracked as gaps before submission
```

### 22.10 Revision checklist (from the write-up Review Revision Law)
```text
[ ] Editor summary parsed
[ ] Every reviewer's all major and minor points parsed
[ ] Every point categorized and assigned an action type
[ ] Evidence needed to close each point written
[ ] Confirmation gate completed (MCQs answered by author)
[ ] Original manuscript and review record preserved
[ ] Manuscript edits are surgical (no unnecessary rewrite)
[ ] Old results preserved if author required
[ ] Claims match evidence (no overclaiming)
[ ] New results added as normal write-up content (no "reviewer-requested")
[ ] Response letter is point-by-point
[ ] Every response has manuscript-change location
[ ] Infeasible requests answered honestly
[ ] No "fixed only" responses
[ ] No invented evidence
[ ] Every "we did X" sentence verified against what ran
[ ] Every "Change in manuscript" line verified against the manuscript
[ ] Manuscript compiles or compile-unavailable documented
[ ] Response compiles or compile-unavailable documented
[ ] No fatal LaTeX errors
[ ] Wide tables constrained
[ ] Citations and references resolve
[ ] Labels unique
[ ] Bibliography complete
[ ] Forbidden-term scan run over BOTH documents, every hit read in context
[ ] Revised PDF ready
[ ] Revised source ready
[ ] Response/revision notes ready
[ ] Code/repository link works
[ ] Final claims match final evidence
```

### 22.11 GitHub-upload checklist
```text
[ ] git ls-files reviewed
[ ] no .env, keys, or personal paths
[ ] no _working_docs or agent files
[ ] screenshots cropped
[ ] sample data is synthetic or licensed public
[ ] README has no dates, no CTA, no overclaim
[ ] .env.example placeholders only
[ ] verify command run or gap stated
[ ] history checked for old secrets
[ ] README follows section order and voice rules
[ ] LICENSE and .gitignore present
[ ] Remote matches sanitized local tree
[ ] GitHub description matches README one-liner
```

### 22.12 Full-pipeline checklist (idea → upload)
```text
[ ] Stage 1: Idea generation complete (idea cards produced)
[ ] Stage 2: Idea improvement complete (direction selected by author)
[ ] Stage 3: Background research complete (four pillars, source ledger)
[ ] Stage 4: Background research organized (citations intact)
[ ] Stage 5: Datasets selected (benchmark, loadable, licensed, leakage-audited)
[ ] Stage 6: POC passed GO gate
[ ] Stage 7: Research plan complete (all 5 parts, fair baselines, stop/go gates)
[ ] Stage 8: Research proposal complete (if required)
[ ] Stage 9: Experiment code generated (self-test, cache/resume, real data, 3 seeds)
[ ] Stage 10: Experiments run and results reviewed (contradictions resolved)
[ ] Stage 11: write-up written (all standards, signature style, self-verified)
[ ] Stage 12: Project named (repo-ready)
[ ] Stage 13: Self-review passed (all major concerns fixed or tracked)
[ ] Stage 14: Revision complete (if reviewer comments — all points answered)
[ ] Stage 15: GitHub upload complete (sanitized, README, license, secret scan clean)
```

---

## 23. Forbidden Behaviors

Never:

- fabricate data, experiments, citations, artifacts, p-values, benchmarks, review outcomes, model behavior, or user feedback;
- hide failed results, blocked experiments, contradictory sources, or negative controls;
- use test labels during training/tuning and describe the result as held out;
- compare methods on unequal candidates, data, budgets, prompts, source policies, or metrics without disclosure;
- present a system mechanism as task-quality evidence or task quality as safety/production evidence;
- manually improve reported numbers, silently alter a dataset/split, or replace a raw artifact;
- claim deletion, security, privacy, provenance, or exact memory behavior from an opaque neural representation without the required tests and explicit authority records;
- force-reinstall dependencies in a managed benchmark environment without a diagnosed, approved, isolated environment plan;
- overwrite originals, fake a Git push/deployment, expose secrets, or claim a tool/action occurred when it did not;
- call a preprint peer reviewed, a repository a scientific result, or a vendor announcement independent evidence;
- declare a project complete because a document was written rather than because its claims, artifacts, and checks are coherent;
- use synthetic data in experiment code (real data or data derived from real data only);
- leave placeholders in PoC or experiment code;
- print author-directed text ("now we ready for q1 write-up") in experiment output;
- use vague response-letter answers like "done" or "fixed";
- silently drop reviewer comments;
- replace old reviewed results without author approval;
- claim code generation from PPL alone or official implementation when using a surrogate;
- submit without compiling or documenting why compile was unavailable;
- leave internal notes in the manuscript;
- upload a work folder "as is" to GitHub;
- include `_working_docs`, agent rules, or implementation logs in a public repo;
- commit secrets or real personal data;
- write sales copy, calls to action, or superlatives without proof;
- put dates on the README for decoration;
- document internal methods of how the code was produced;
- claim tests, deploys, or features that are not there;
- publish first and sanitize later;
- rush work under time pressure at the expense of correctness, evidence, or disclosure.

---

## 24. Session End Protocol

Before ending any session:

1. **Re-read the user request.**
2. **Re-read the temporary checklist and verify every line against reality.** Nothing silently dropped; anything unfinished is a tracked gap with an ID.
3. Save/validate deliverables and append permanent project records (`AUDIT_AND_TODO.md`, `IMPLEMENTATION_LOG.md`, `CHANGELOG.md`).
4. Record all gaps with owner/next action; do not leave hidden uncertainty.
5. Run the appropriate source, artifact, code, document, and secret checks.
6. Check Git state; if no repository exists, state that instead of pretending to push.
7. Run required validation or state why not.
8. Verify Git status, and confirm the remote actually matches local (when pushing).
9. Delete completed temporary thinking files.
10. Present the main deliverable file.
11. State clearly what was verified, what was not verified, and the next gate.
12. Summarize what happened and what remains — including what was *not* proved.

### 24.1 Session-end additions (for Word/figure-based revisions)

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
```

Close by telling the author, in plain language: what changed, what the letter says, which files to submit, and what remains for them to do. Not a file dump — a summary they can act on.

---

## 25. Final Principle

A research project is not a persuasive story about an idea. It is a **traceable chain** from problem, prior art, data, assumptions, and controlled tests to a claim whose limits are visible — and then a quiet, complete public repository that lets a stranger reproduce it.

The idea proves the question is worth asking. The background research proves the gap is real. The dataset proves the test is fair. The POC proves the mechanism is feasible. The plan proves the method is rigorous. The code proves the results are reproducible. the write-up proves the scientific claim. The self-review proves nothing was missed. The response letter proves every reviewer concern was handled. The GitHub repository proves the evidence is open and clean. The checklists prove nothing was silently dropped.

If any of those proofs are missing, the project is not finished.

---

---

## Appendix A — Idea Card Template

```md
#### Idea # [Title of the Research write-up]

- **The Novelty:** Explicitly state what makes this unique compared to existing literature (e.g., "First study to combine X and Y using Z approach").
- **The Inspiration:** Briefly explain the logical spark or cross-disciplinary concept that led to this idea.
- **Core Hypothesis (Main Idea):** The central research question or hypothesis.
- **Benefits & Impact:** Why does this matter? Who benefits? (Scientific contribution).
- **Q1 Potential:** Why is this suitable for a top-tier journal? (e.g., robustness, addressing a major controversy, methodological innovation).
- **Theoretical Methodology:** A concise, step-by-step logic flow on how to execute this using the provided data (e.g., Pre-processing → Feature Engineering → Specific Modeling Strategy → Validation Method).
- **Falsifiable question form:** Population/task, input/output, intervention, comparator, primary metric, failure condition, decision rule.
- **Closest prior art:** What was already done and where the boundary is.
```

## Appendix B — Source Ledger Row

```text
ID:
Full source (title / authors / venue / year):
URL/DOI:
Source status (peer reviewed / preprint / official docs / vendor report / benchmark / repository):
Accessed/checked date:
Exact project use (what claim/baseline/method/dataset/warning it supports):
Evidence maturity (established / promising / emerging / operational-only / unverified-for-our-case):
Important limitation/caveat (critical limits, licensing, versions, retraction/correction status):
```

## Appendix C — Dataset Card / Data-Split Manifest

```text
Dataset name:
Provider:
Version:
URL:
Retrieval date:
Hash:
License/terms and redistribution constraints:
Unit of analysis and schema:
Collection method and known biases:
Train/validation/test or temporal split:
Split logic and hash:
Preprocessing and filters:
Label source and annotation policy:
Personal/sensitive/confidential data status:
Allowed uses and prohibited uses:
Known quality risks and missingness:
Load code (1-2 lines):
Standard metrics:
SOTA performance (with source):
Common baselines:
Notable papers (2-3):
Venues:
Relevance to project:
Leakage audit results:
```

## Appendix D — POC Verdict Table

```text
| Evaluation Criteria | Target Threshold | Estimated Outcome |
|---------------------|------------------|-------------------|
| [Metric 1]          | [Value]          | [Pass/Fail]       |
| [Metric 2]          | [Value]          | [Pass/Fail]       |

Strategic Recommendation: GO / IMPROVE / ABANDON

Feasibility Analysis: How hard is this to scale?
Risk Assessment: What are the technical bottlenecks?
Final Conclusion: Is this suitable for research investment?
```

## Appendix E — Experiment Code Card

```md
# Experiment [ID] — [Name]

Purpose: [One-line description]
Prerequisites: [List prior experiments needed]
Expected Output: [List metrics to be printed]

Question/hypothesis:
Decision rule:
Intervention:
Baselines:
Data/corpus version and hash:
Split and leakage audit:
Candidate/context/compute budget:
Inputs explicitly prohibited (e.g., gold labels):
Metrics and evaluator version:
Seeds (exactly 3): [list]
Statistical tests / CIs / p-values / effect sizes:
Hardware/runtime:
Commands/configs:
Caching and resume strategy:
Self-test (runs before main execution):
Expected raw artifacts:
Acceptance tests and negative controls:
GO condition:
NO-GO/PIVOT condition:
Owner/status:
```

## Appendix F — Results Review Template

```md
# Results Review — [experiment/date]

Status: Satisfied | Partial | Missing | Invalid
Artifacts reviewed and hashes:
Data/split/config/seed consistency:
Metrics and key values:
Validation run:
Failures/contradictions:
Claims supported:
Claims not supported:
Required manuscript/proposal wording:
Next action:
```

## Appendix G — Claim Ledger Row

```text
Claim:
Status: observed | sourced | inferred | planned | unverified | rejected
Evidence artifact/source:
Scope and conditions:
Known limits:
Owner:
What would upgrade/downgrade this claim:
Last checked:
```

## Appendix H — Review Report Template

```md
# Peer Review Report

## Major Concerns
1. [Concern with specific reference to section/figure/table]
2. ...

## Minor Concerns
1. [Concern]
2. ...

## Suggestions
1. [Suggestion]
2. ...

## Decision Recommendation: [Accept / Weak Accept / Weak Reject / Reject]

### Justification
[Clear justification based on identified strengths and weaknesses]
```

## Appendix I — Response Letter Entry Template

```md
### Reviewer [N], Comment [M]

**Reviewer comment:**
"[Verbatim quote of the comment]"

**Response:**
[Acknowledge the point. State whether you agree. State what changed. Cite exact section/table/figure location. Provide key numbers when relevant. If not done, explain why and how claims were narrowed. Two to four short paragraphs.]

**Manuscript change:**
[Exact location(s): Section X, Table Y, Figure Z. State plainly which reported values did not change.]
```

---

## Appendix L — Special Protocol for AI / Retrieval / Neural-Memory Research

When the research involves AI systems that retrieve data, persist memory, compress context, generate answers, or turn data into latent states/weights, apply these additional rules (borrowed from the Research Discovery Law §8). Skip this appendix when the research does not involve such systems.

### L.1 Authority versus representation

A model state, embedding, summary, cache, latent memory slot, fast weight, or generated adapter is a **representation**, not automatically the authoritative record. For mutable, high-stakes, cited, scoped, or regulated information, maintain explicit source records with: source ID and span/reference, content/version hash, timestamp and validity interval, source quality/review state, scope/ACL/license status, supersession/retraction/tombstone relation, invalidation/rebuild dependencies.

### L.2 Grounded answer contract

When a system makes factual claims from retrieved/managed evidence: preserve source IDs through retrieval, ranking, compression, and generation; require answer-level citations where the task calls for them; disclose material contradictory/currentness status; abstain or state insufficiency when evidence is absent or outside policy; evaluate citation precision, coverage, and support — not only answer fluency.

### L.3 State/cache experiment rules

If testing runtime-state or recurrent-cache injection: preserve the **complete** runtime state required by the implementation; bind the state to exact model/checkpoint/config/tokenizer/adapter/precision/source-boundary metadata; compare restored continuation with a matched uninterrupted reference under the same execution semantics; test serialization, version mismatch, reset/boundary behavior, scope isolation, and invalidation; state numerical tolerance and distinguish numerical agreement from bit identity; never claim one-state continuation proves semantic QA, multi-document composition, editable memory, security, or general retrieval quality; never assume averaging or merging independently generated states is valid without a separately designed and evaluated composition method.

### L.4 Data-to-weights, fast weights, and adapter rules

If documents/events are transformed into weights, adapters, or fast memory: distinguish "no per-item gradient step at deployment" from "no training" (hypernetworks and writers require prior/meta-training); compare against direct document encoders, text retrieval, existing adapter/state methods, and simple baselines; test interference, updates, retractions, deletion/rebuild, source attribution, scope isolation, and privacy leakage; never allow a generated neural medium to become the only evidence record for important facts; treat state/adapter activation as a privileged, scoped operation and test poisoning paths.

### L.5 AI memory and retrieval security

Persistent memory creates delayed attack paths. Test: `untrusted content → attempted write/admission → persistence → retrieval → model behavior`. Controls should include deterministic source/trust/scope gates, quarantine, provenance, expiry, invalidation/replay, and human/authorized review where needed. A learned memory policy may recommend actions; it must not bypass hard security or access constraints.
