# write-up BUILD PLAYBOOK — Evidence-First, Phased Method

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

**Version 2.0 · Phased backbone (P0–P10) + Writing Craft & Templates Companion (merged from `PAPER_WRITING_MASTER_PLAN.md`) · Also see `FIGURE_MASTER_RULES.md` for full figure craft · Output: ONE self-contained LaTeX file for Overleaf**

This playbook replaces "here are my results, write the write-up". The agent never writes the write-up straight from raw results. It moves through **11 phases (P0–P10)**. Each phase produces a file. The next phase reads **that file**, not the raw material. This keeps the context small and stops the agent from forgetting, skipping, or inventing.

---

## PART A — HOW TO USE THIS PLAYBOOK (read this first, every session)

### A.1 This file is big. You must NOT hold all of it in your head.

1. At the **start of every session** (and any time you feel lost, or your context was reset): read **Part A, Part B, and Part C** (about 10 minutes of reading). Then open `paper_work/STATE.md` (Part C.2). Then read **only the Part for your current phase**.
2. At the **start of every phase**, run the **ENTRY RITUAL** (A.2).
3. At the **start of every chunk** inside a phase, re-read that phase's rules for the chunk. Do not rely on what you remember.
4. At the **end of every phase**, run the **EXIT RITUAL** (A.3) and pass the **GATE**. No gate pass = no next phase.
5. If you cannot create or edit files in your environment, tell the author right away and ask how to proceed. Do not silently work from memory.

### A.2 ENTRY RITUAL (do these 5 things, in order, at the start of each phase)

1. Open `STATE.md`. Confirm which phase you are in and which gates already passed.
2. Re-read this playbook's section for the phase. Copy the phase checklist into `LOG.md` as unchecked lines.
3. Open the input files for the phase using the **Files-to-open matrix** (A.4). Open nothing else unless a rule says so.
4. Write in `LOG.md`: "Entering P#. Inputs opened: …".
5. If any input is missing, write it in `GAPS.md` and stop to ask the author. Do not guess.

### A.3 EXIT RITUAL (do these 5 things, in order, at the end of each phase)

1. Re-read the phase checklist in `LOG.md`. Tick a line **only** if you can point to a fact (a line number, a file, a computed value) that proves it.
2. Re-read the output file of the phase from top to bottom. Not a skim: read it.
3. Compare the output to the phase's GATE list. Every gate line must be true.
4. Update `STATE.md` (phase done, next phase, open gaps).
5. Write in `LOG.md`: "Exit P#: PASS" and what was NOT checked, if anything.

### A.4 Files-to-open matrix (which files you may open in each phase)

| Phase | Output file | Open these inputs | Do NOT open |
|---|---|---|---|
| P0 Intake | `00_INPUT_INVENTORY.md`, `STATE.md`, `GAPS.md`, `LOG.md` | all author files (list only, read headers) | — |
| P1 Read results | `01_RESULTS_MAP.md` | raw results (chunk by chunk), code/config if given | draft papers |
| P2 Claims | `02_CLAIMS.md` | `01_RESULTS_MAP.md`; raw results only to verify one item | the background papers |
| P3 Evidence Book | `03_EVIDENCE_BOOK.md` | `01_RESULTS_MAP.md`, `02_CLAIMS.md`; raw results to verify | — |
| P4 Presentation plan | `04_PRESENTATION_PLAN.md` | `03_EVIDENCE_BOOK.md`, `02_CLAIMS.md` | raw results |
| P5 write-up plan | `05_PAPER_PLAN.md`, `06_REFERENCES.md` | `02_CLAIMS.md`, `03_EVIDENCE_BOOK.md`, `04_PRESENTATION_PLAN.md`, background/refs file, plan/vision notes | raw results |
| P6 Pre-write audit | `06b_PLAN_AUDIT.md` | all of `01`–`06` | raw results |
| P7 Build visuals | `latex_parts/*.tex` | `03_EVIDENCE_BOOK.md`, `04_PRESENTATION_PLAN.md` | raw results |
| P8 Write | `write-up.tex` | the section card + its claims + its evidence blocks + its visuals + its refs only | raw results |
| P9 Audit | `08_AUDIT_REPORT.md`, fixed `write-up.tex` | `write-up.tex`, `02`–`06`, `latex_parts/` | raw results (except spot-checks) |
| P10 Deliver | final `write-up.tex` | `write-up.tex`, `LOG.md`, `GAPS.md` | — |

**Why raw results are closed after P3:** after P3 the Evidence Book is the only numeric source. If a number is not in the Evidence Book, it is not in the write-up. If you think a number is missing, that is a **P3 repair** (go back, add it with its source), not a shortcut.

### A.5 Context-economy rules (so you never forget or skip)

1. **Write it down immediately.** After reading any chunk, write what you learned into the phase output file *before* reading the next chunk. Never "remember" something for later.
2. **Refer by ID.** Use IDs everywhere: `OBS-012`, `C-03`, `N-045`, `D-007`, `T-02`, `F-03`, `S-4.2`, `G-009`. Never paste long text twice; point to the ID.
3. **One job at a time.** Do not plan the write-up while reading results. Do not write while planning.
4. **Cycle between files.** When you need a fact, open the specific file section and read it. Do not rely on memory of it.
5. **Keep each work file well-organized** (headers, tables, IDs) so a section can be found by searching for its ID.
6. **If your context is getting full:** finish the current chunk, write it down, update `STATE.md` (Part C.2) with the exact next action, and tell the author you are ready to continue in a fresh context. Never rush the last chunks to "finish before the limit".
7. **Never output the whole write-up in chat.** the write-up is built in a file (`write-up.tex`) section by section (P8). In chat, give short status messages only.

### A.6 If you are unsure (STOP-AND-ASK list)

Stop and ask the author (write the question in `GAPS.md` first) when:
- a number appears in two places with different values;
- you cannot find which file/line a number came from;
- the number of seeds, the split, or the dataset size is not stated;
- a baseline's source is unclear (author-run or copied from a write-up?);
- the target venue/template is unknown (P0 asks this once);
- a figure needs an image you cannot draw natively in LaTeX (A.7);
- a reference cannot be verified;
- a rule in this playbook seems to conflict with the author's instruction. (The author's explicit instruction wins, but write the conflict in `LOG.md`.)

### A.7 Hard output requirements (non-negotiable)

1. The final deliverable is **one `.tex` file** that compiles on Overleaf with **no external files**: no `.bib`, no `.png/.jpg/.pdf` images, no external data files, no custom `.sty`. References are in an inline `thebibliography`. All data for plots are inline.
2. **All graphs and graphics are native LaTeX**: PGFPlots for plots, TikZ for diagrams/architectures/flows. No placeholder boxes in the final file.
3. If a figure truly needs a raster image you cannot reproduce natively (e.g., a Grad-CAM overlay on a photo), do **not** fake it. Options: (a) draw a vector schematic of the idea if that is honest; (b) use a table of the numbers behind it; (c) ask the author. Log the decision.
4. **No invented numbers, results, baselines, hyperparameters, datasets, or references.**
5. write-up text has **no bullet or numbered lists** (flowing paragraphs; tables for many items; contributions as a paragraph with "First, … Second, … Third, …"). Algorithms (pseudocode blocks) are allowed and are not "lists".

---

## PART B — THE STANDARD AND THE LAWS

### B.1 The Standard

the write-up must be complete, correct, consistent, honest, and ready to submit. Duration is never a reason to ship something partial. "I wrote it" is not proof; "I re-read it and it matches rule X, and here is the line" is proof. The agent's own final message is testimony, not a record: back every "done" with a checkable fact.

### B.2 The twelve laws

1. **Truth first.** Raw results beat memory, summaries, and drafts. Numbers are never changed, only selected, aggregated (with shown arithmetic), or derived (with a recorded formula).
2. **Claims are made before writing, not during.** A claim has an ID, a strength level, evidence IDs, and a scope. No sentence in the write-up makes a claim that is not in `02_CLAIMS.md`.
3. **No overclaiming, no underclaiming.** Say the strongest thing the evidence fully supports, and not one step more.
4. **Curation is allowed; misrepresentation is not.** See P3 for the exact line.
5. **Everything has one source of truth.** Raw → Results Map → Claims → Evidence Book → Presentation Plan → write-up Plan → write-up. Each arrow is a checked hand-off.
6. **Chunk everything.** Read in chunks, plan in chunks, write in chunks, review in chunks, and review the whole at the end (Part C.1).
7. **Every number in the write-up traces to an `N-ID` or `D-ID`.** Every figure/table traces to a plan item.
8. **Why, not only what.** Every design choice and every improvement gets a reason (stated as a reasoned interpretation, never as an unsupported fact).
9. **Simple, clear, pleasant English.** No drama, no hype, no AI-sounding filler. Long explanatory paragraphs are fine if each sentence carries content.
10. **Narrative citations.** Say what the cited work did. Never a bare "[3]".
11. **Honest limitations.** Written from the real weaknesses in the evidence.
12. **Verify outside yourself.** Use scripts/commands for arithmetic and LaTeX checks when tools exist; otherwise recompute by hand and show the work.

---

## PART C — THE CHUNKING MECHANISM AND THE CONTROL FILES

### C.1 The Chunking Mechanism (adapted; applies in EVERY phase)

For any chunk of work, run this loop. Do not skip a letter.

- **R — Read** the rules for this chunk (this playbook's phase section) and the inputs for this chunk.
- **D — Do** the chunk fully. No "to be filled later", no assumed parts.
- **C — Check** your own output: re-open what you wrote and read it. Look for missing content, errors, gaps, inconsistencies, unfinished parts, and anything that breaks a rule.
- **X — Cross-check**: if the chunk depends on another chunk or file, open that and compare. If you find a problem in an earlier chunk, fix it now and log it.
- **L — Log** in `LOG.md`: chunk ID, what was done, what was checked, PASS/FIX.
- **Move on** only after PASS.

After the last chunk of a phase: a **whole-phase review** (read the entire output file once, top to bottom) before the GATE.

### C.2 Control files (create in P0, keep forever; folder `paper_work/`)

| File | Purpose |
|---|---|
| `STATE.md` | The control tower. Current phase, current chunk, gates passed, **exact next action**, open gaps count, file list. Update after every chunk. |
| `LOG.md` | One line per step: ID, what was done, what was checked, PASS/FIX. |
| `GAPS.md` | Everything missing, doubtful, or contradictory. Each: `G-ID | what | why it matters | proposed action | status`. |
| `00_INPUT_INVENTORY.md` | All author files, what each is, complete or not. |
| `01_RESULTS_MAP.md` | Chunk-by-chunk digest of the raw results with exact pointers (P1). |
| `02_CLAIMS.md` | All claims with strength levels and evidence (P2). |
| `03_EVIDENCE_BOOK.md` | The ONE unified file: curated results + claims + raw + aggregated (P3). |
| `04_PRESENTATION_PLAN.md` | Derived results, table plan, figure plan (P4). |
| `05_PAPER_PLAN.md` | Section cards and paragraph plans (P5). |
| `06_REFERENCES.md` | Verified reference pool with the one-line point of each (P5). |
| `06b_PLAN_AUDIT.md` | Pre-write audit of the plans (P6). |
| `latex_parts/` | Visual snippets: tables, figures (P7). |
| `write-up.tex` | The final single-file write-up (P8–P10). |
| `08_AUDIT_REPORT.md` | Audit findings and fixes (P9). |

**`STATE.md` template** (copy exactly):

```
# STATE
Phase: P__   Chunk: __   Last gate passed: P__
Venue/template: __   Variant: technical | general   Target length: __
EXACT NEXT ACTION: (one sentence, so a fresh agent can continue)
Open gaps: __ (see GAPS.md)
Files and status: 01 [ ] 02 [ ] 03 [ ] 04 [ ] 05 [ ] 06 [ ] 06b [ ] latex_parts [ ] write-up.tex [ ] 08 [ ]
Raw-results coverage: (file | chunks total | chunks done)
```

### C.3 Phase map (one-glance)

```
P0 Intake → P1 Read results (chunked) → P2 Claims → P3 Evidence Book (curation)
→ P4 Presentation plan (derived results, tables, figures) → P5 write-up plan + references
→ P6 Pre-write audit → P7 Build visuals in LaTeX → P8 Write chunk by chunk
→ P9 Audit, review, fix loops → P10 Final assembly and delivery
```

Why 11 phases instead of the 8 originally sketched: P0 and P6 were added because most failures come from missing inputs at the start and from unaudited plans before writing; P7 (visuals in LaTeX) was split out of writing so figures are tested separately; P10 makes delivery a checked step.

---

## PART P0 — INTAKE AND SETUP

**Goal:** know exactly what you have, what is missing, and what the author wants.

**Steps**

1. Create the folder `paper_work/` and the control files (C.2).
2. Make `00_INPUT_INVENTORY.md`: a table of every file/text block received: `name | what it is | size/lines | complete? | which phase uses it`. Expected items: results (tables/logs/JSON/CSV), code/config (optional but valuable), research plan, background references, draft notes/vision, repository URL, target venue/template, author names, this playbook, and any style/rules files.
3. Ask the author **once** (single message, all questions together):
   - Target venue and template (default: **IEEE two-column**, `IEEEtran`).
   - Variant: **technical** (default: philosophy woven in short links; selective related work; ~10 pages) or **general** (a dedicated roots section; fuller related work).
   - Author names, affiliations, emails; repository URL (appears as a reference if given).
   - Target length and reference count wishes.
   - Anything the author wants emphasized or hidden (scope, what is "future work").
4. Read the **headers/first lines** of every file to confirm it is what the inventory says. Do not deep-read yet.
5. Register missing items in `GAPS.md`.

**GATE P0**
- Inventory complete; venue/variant/authors known or in `GAPS.md`.
- Raw results exist. If not: STOP.
- `STATE.md` filled with the next action = "P1 chunk plan".

---

## PART P1 — READ THE RESULTS, CHUNK BY CHUNK → `01_RESULTS_MAP.md`

**Goal:** a faithful, complete, pointer-rich digest of **all** the raw results. Nothing is selected or dropped yet. Selection happens in P3.

### P1.1 Make the chunk plan first

For each raw file, add a row to the coverage ledger (in `STATE.md` and the top of `01_RESULTS_MAP.md`):
`file | total lines/size | chunking rule | chunks planned | chunks done`.

Chunk rules (use the first that applies):
- **Table/CSV:** about 150 rows per chunk; repeat the header in your notes; never split a row.
- **JSON:** by top-level key, then by array blocks (about 150 lines each). Never split an object in the middle.
- **Logs/console output:** about 250 lines per chunk; split at run boundaries when visible.
- **Markdown/text reports:** by heading; if a section is longer than about 12,000 characters, split at a paragraph boundary.
- **Code/config:** by file; read only for settings (hyperparameters, splits, seeds, metric definitions, baselines).

If the raw material is small (under about 8,000 characters), one chunk is fine, but still follow the loop.

### P1.2 For each chunk (loop R-D-C-X-L from C.1)

**Do:** read the chunk fully. Then write into `01_RESULTS_MAP.md` a block:

```
### CHUNK <file>:<line range>   (chunk k of n)
What this chunk is: (one sentence: e.g., "per-seed test accuracy for method X on dataset Y")
Setup facts seen: dataset, split, seeds, metric definition, units, hardware, hyperparameters (only if shown here)
Observations:
- OBS-001 | <exact value(s), copied exactly> | what it measures | method | dataset | seed/run | pointer: file:line
- OBS-002 | ...
Aggregates already present in the file (if any): (copy exactly, with pointer)
Oddities: (zeros, NaN, missing seeds, outliers, duplicated runs, different settings, anything surprising)
Possible claim seeds: (plain phrases; NOT claims yet)
```

Rules:
1. **Copy numbers exactly**, including decimals and units. Never round in this phase.
2. **Record everything**, including bad, negative, flat, and surprising results. You are not judging yet.
3. Every `OBS` has a pointer (file and line/key). No pointer, no OBS.
4. Do not compute anything except to note a count of rows/seeds.
5. If a table is huge, record it as a **table block**: header, row count, and pointer, plus the rows that matter later (all rows for the proposed method and each baseline's summary rows). If you compress, say how (e.g., "per-seed rows 1–5 compressed to mean/SD **as printed in the file**").

**Check:** re-open the chunk and verify **5 random OBS** values against the raw lines. Log the 5 results. Any mismatch → re-verify the entire chunk.

### P1.3 After the last chunk

1. **Coverage check:** every ledger row shows `chunks done = chunks planned`. If a file was only partially read, say so in `GAPS.md`.
2. **Contradiction hunt.** Compare across chunks/files: seeds count, split sizes, metric definitions, the same run reported twice, plan vs results vs code. List each in `GAPS.md` with both values and both pointers. Never choose silently.
3. **Setup summary** at the top of the map: datasets, splits, seeds, metrics (with definitions), hardware, hyperparameters, baselines (and whether author-run or copied).
4. **Inventory of result families**: e.g., main comparison, ablations, sensitivity, cost/efficiency, robustness, qualitative. For each: which OBS range.

**GATE P1**
- 100% coverage of raw files (or declared gaps).
- Every OBS has a pointer; random re-checks passed.
- Contradictions listed; any that affect a headline number are **resolved by the author** before P2.
- `STATE.md` updated.

---

## PART P2 — CREATE THE CLAIMS → `02_CLAIMS.md`

**Goal:** a complete list of the claims the write-up can make, each at the **right strength**: not above the evidence (overclaiming), not below it (underclaiming). Written in careful scientific language.

### P2.1 Read

Open `01_RESULTS_MAP.md` **chunk by chunk** (the same chunk discipline: at most one result family at a time). Open raw results only to verify a single item.

### P2.2 Claim types (cover all that the evidence allows)

| Type | Meaning | Example scope words |
|---|---|---|
| Mechanism | The component does what it was designed to do | "in our setting", "under this protocol" |
| Performance | Task quality vs baselines | name the baselines and metric |
| Ablation / necessity | Removing a part changes the result | "in the tested configuration" |
| Efficiency / cost | Time, memory, parameters, FLOPs on stated hardware | name the hardware |
| Robustness / generalization | Only if tested on shifted data/more datasets | name what was varied |
| Sensitivity | How hyperparameters affect results | name the range |
| Negative / limiting | Where it fails or gains nothing | state plainly |

**Claim layers rule:** never jump from "the mechanism works" to "the method is better on the task" to "the method is ready for use". These are separate claims with separate evidence. A proxy metric (loss, perplexity, accuracy on a proxy) does not prove the real task quality.

### P2.3 Strength ladder (every claim gets exactly one level)

| Level | Name | Allowed when | Typical wording |
|---|---|---|---|
| L1 | Observation | Any result | "reached", "was", "measured", "we observe that" |
| L2 | Consistent-with | Single run, or small/noisy gap, or one dataset | "is consistent with", "tends to", "in this setting" |
| L3 | Suggests | ≥3 seeds, mean±SD reported, gap clearly larger than the spread; one dataset | "suggests", "indicates", "points to", "appears to", "an early sign of" |
| L4 | Supports | L3 plus a controlled comparison (ablation/matched baseline) **or** ≥2 datasets/settings in the same direction | "supports", "provides evidence that", "the results show that removing X reduces Y by Z" |
| L5 | Establishes | L4 plus a valid statistical test (named, run, and reported in the files) plus replication across datasets/settings | "demonstrates", "establishes" (rare; most papers have none) |

Decision rules (apply in order):
1. Count seeds, datasets, baselines, and whether a controlled ablation/test exists **in the evidence**. Not what the author intended.
2. Take the **highest level whose "allowed when" is fully met**. That is the **maximum**.
3. **Under-claim check:** if your wording is two levels below the maximum, upgrade it, unless a reason is written in the card (for example, a known caveat).
4. **Over-claim check:** if your wording needs something the evidence lacks (a test, more seeds, another dataset), downgrade it or add the missing scope.
5. Do not use the word "significant" unless a statistical test was run; name the test and quote its value from the files. With 3 seeds say plainly that power is low. Never invent p-values or effect sizes.

### P2.4 Scientific vocabulary (use these on purpose)

| Intention | Use | Rules |
|---|---|---|
| Necessity (from ablation) | "must be present", "is required for … in our configuration", "cannot be removed without …" | Only with an ablation showing a clear drop; always add the scope "in the tested setting". |
| Reasoned design | "we expect", "one reason is", "this suggests that" | Interpretation, never stated as fact unless tested. |
| Early-stage / first evidence | "the start of", "an early indication", "a first step toward", "a promising first result" | Use for L2–L3 claims; say what is still missing. |
| Importance of a step | "an important step", "a central step in the pipeline" | Only about the role of the step **inside the method** (supported by an ablation or cost share). Never about importance to the whole field. |
| Strength | "clearly" only for L4+; "consistently" only if the direction held in all runs; "substantially" only with a stated number | Always follow with the number. |
| Hedge | "may", "can", "appears", "tends" | Do not stack hedges ("may possibly suggest") — one hedge per claim. |

**Banned unless a test supports them:** significant, proves, guarantees, always, never, perfect, optimal, outperforms (without naming what and by how much), generalizes, robust, scalable, real-time, state-of-the-art, first, novel (as decoration), groundbreaking, pivotal.

### P2.5 Claim card (copy this template for every claim)

```
### C-<nn>   Type: <mechanism|performance|ablation|cost|robustness|sensitivity|negative>
Statement (the exact sentence-level claim, with scope): ...
Level: L1..L5   Maximum allowed by evidence: L__   Under/over-claim check: PASS/FIX
Evidence: OBS-___, OBS-___  (later replaced by N-IDs in P3)
Seeds / datasets / baselines behind it: ...
Scope limits (what it does NOT say): ...
Allowed verbs: ...        Forbidden verbs: ...
Why it matters to the write-up (which section will use it): ...
Reviewer risk (what a skeptical reviewer will ask): ...
Needed in the write-up? must-have | supporting | optional
```

### P2.6 Procedure

1. For each result family, draft claims from the "possible claim seeds" and from the data.
2. Fill a card for each. Compute nothing new here: if a claim needs an average or a difference, put it as "needs D-derived value" and compute it in P3/P4.
3. Write **the headline set**: the 3 to 6 claims that carry the write-up. Order them by importance. the write-up's title, abstract, and contributions will come from these.
4. Write **limiting claims** (negative results, narrow scope). These are not optional: they feed the Limitations section and protect credibility.
5. **Whole-set review:** read all claims together. Look for duplicates, contradictions, and claims that depend on each other (a performance claim cannot be stronger than the mechanism claim under it).

**GATE P2**
- Every card has level, maximum, evidence IDs, scope limits, forbidden verbs.
- No card is L5 without a named test in the files.
- Headline set (3–6) chosen; limiting claims present.
- No claim contradicts another.

---

## PART P3 — THE EVIDENCE BOOK (CURATION) → `03_EVIDENCE_BOOK.md`

**Goal:** a ONE-file, organized, shortened version of the results containing **exactly what the write-up needs**: each claim, its raw numbers, its aggregates, and its context. After P3 you never open the raw results again except to spot-check.

### P3.1 The curation principle (read carefully; this is the exact line)

Shortening and selecting results is a normal part of writing a write-up. A write-up reports the results that matter for its question, not every log line. In this playbook, curation is **allowed and expected**. It stays legitimate under these rules.

**You MAY drop (write each drop in the Drop Register, P3.4):**
- duplicate or re-printed results;
- runs that crashed, were debugging runs, or used a setup that was later replaced by the final protocol (state the reason);
- exploratory settings that are not part of the final protocol;
- metrics, columns, or datasets that no claim in `02_CLAIMS.md` uses and that add no needed context;
- per-item/per-sample logs (keep summaries);
- baselines' extra variants that add nothing (keep the strongest and the most standard ones);
- anything the author tells you to leave out, when the write-up's claims stay true without it.

**You MUST NOT:**
1. **Change, round before aggregating, or invent any number.** Numbers are copied exactly. Aggregates are computed from the **full set of runs of the final protocol** (all seeds), never from a chosen subset of seeds.
2. **Drop a run of the final protocol because it was worse.** (Seed picking.) If runs belong to the same protocol, they all stay in every aggregate.
3. **Drop a result that makes a retained claim misleading.** Apply the **misleading test** to every drop: "If a careful reader saw this dropped item next to the retained claim, would the reader feel the claim was unfair or false?" If yes: keep the item, or narrow the claim to what stays true.
4. Drop a baseline that is strictly stronger than the proposed method on the headline metric while the write-up claims superiority. Either keep it, or narrow the claim (for example, "among methods of comparable cost").
5. Drop the information a reader needs to judge the claim: seeds, splits, dataset sizes, metric definition, hardware, hyperparameters.

Why this line: it keeps the write-up strong *and* defensible. Reviewers who receive code or ask for more results will find hidden contradictions, and a narrowed claim costs far less than a retracted one.

### P3.2 Structure of the Evidence Book (use these exact headings)

```
# EVIDENCE BOOK
## 0. Index (list of all claims C-ID → section in this book; list of table/figure sources)
## 1. Experimental context (datasets, splits with sizes, seeds, metrics with definitions, hardware, training config, baselines and whether author-run or reported)
## 2. Claim blocks (one per claim, in headline-first order)
## 3. Baseline and comparison tables (full numbers needed for the main tables)
## 4. Ablations and sensitivity blocks
## 5. Cost / efficiency block
## 6. Limiting and negative results that are KEPT (feed the Limitations section)
## 7. Number Index (every number the write-up may use, with N-ID)
## 8. Drop Register (what was dropped and why; for the author, never for the write-up)
```

**Claim block format (Section 2):**

```
### C-03 (L3, performance)   Statement: ...
Evidence table (raw, exact copies):
| run/seed | metric | value | pointer (file:line) |
Aggregates (arithmetic shown): mean = (a+b+c)/3 = 0.8123 ; SD (sample) = 0.0041 ; n = 3
Comparison: vs baseline B: difference = 0.8123 − 0.7950 = +0.0173 (abs.), +2.18% (rel.)
Context needed in the write-up: dataset, split, seeds, metric definition
Allowed wording (copy from card): ...
Not allowed: ...
Number IDs used: N-011 … N-018
```

### P3.3 Number Index (Section 7)

One row per number the write-up may use: `N-ID | value (exact) | what it measures | method | dataset/split | seeds/n | source (OBS or computation D) | rounding rule`. Rounding rule: pick one for the whole write-up (for example, 2 decimals for percentages, 3 decimals for scores, SD with the same decimals as the mean) and apply it everywhere. Keep unrounded values in the index; round only when writing the write-up.

### P3.4 Drop Register (Section 8)

`Dropped item | where it was (pointer) | reason | misleading test result (PASS) | author may want it? (yes/no)`. This register protects the author: they can reverse any drop.

### P3.5 Procedure (chunked)

1. Build the **empty skeleton** with all headings.
2. Fill Section 1 from the setup summary in `01_RESULTS_MAP.md`.
3. Fill claim blocks **one claim at a time** (headline claims first). Pull exact values by OBS pointers; recompute aggregates and show the arithmetic. Use a script (Python) for sums/means/SD if tools exist; otherwise compute by hand twice.
4. Fill Sections 3–6 in the same way, chunk by chunk.
5. Build the Number Index last, from what is actually in the book.
6. Fill the Drop Register from your decisions.

**Check:**
- **Recompute** 10 random aggregates from raw values. Log.
- Re-open the raw file for 10 random raw numbers. Log. Any mismatch → verify the whole block.
- **Misleading test** on every drop.
- **Coverage:** every claim in `02_CLAIMS.md` marked "must-have" or "supporting" has a block; every `N-ID` used in a block is in the Number Index.

**GATE P3**
- All claims have blocks; every number has a pointer to raw data (OBS) or a recorded computation.
- Drop Register complete; misleading test PASS on all drops.
- Sections 1–8 all present. The Evidence Book is readable on its own.
- Show the author a 10-line summary of what was dropped (optional but recommended when drops are large).

---

## PART P4 — PRESENTATION PLAN (DERIVED RESULTS, TABLES, FIGURES) → `04_PRESENTATION_PLAN.md`

**Goal:** decide exactly how each result will be shown, and compute anything derived, **before** touching LaTeX. In P7 you only convert these plans to LaTeX.

### P4.1 Derived results register (D-IDs)

You may derive new numbers **from the Evidence Book only**: relative improvements, ranks, averages across datasets, speedups, efficiency ratios (accuracy per parameter), differences, percentage changes, normalized scores, cost shares.

Row format: `D-ID | value | formula (written out) | inputs (N-IDs) | rounding | used in (T/F/C IDs)`.

Rules:
1. Every derived value has its formula and inputs written. Compute with a script if tools exist, else by hand twice.
2. **Say which baseline/denominator** is used. A "% improvement" without a denominator is not allowed.
3. Do not average across incomparable metrics. Do not average percentages of different bases without saying how.
4. Relative gains on small bases are easy to over-state: also record the absolute difference.
5. Derived values never create a claim stronger than the claim card's level.

### P4.2 Table plan (T-IDs)

For each table, write:

```
T-<nn>: Purpose (which claim C-ID it supports) | Source (N-IDs/D-IDs) | Columns | Rows | Units | Best-value rule (bold best, underline second) | Notes (seeds, split) | Draft caption (one sentence what + one sentence setup) | Where cited in the text
```

Table rules: use `booktabs` (top, mid, bottom rules; no vertical lines); units in headers; align decimals; same decimals everywhere; mean ± SD in one cell when seeds are reported; mark the best per column; the caption states seeds, split, and metric direction (↑/↓). Wide tables go in `table*` or are split. The main comparison table must include the strongest relevant baselines that remain after P3.

### P4.3 Figure plan (F-IDs)

For each figure, write:

```
F-<nn>: Question the figure answers | Claim(s) | Data (N/D-IDs) | Type (grouped bars+error bars | line+band | scatter | heat map | ECDF | box | TikZ architecture | TikZ flow) | Size (one column 3.5in / two columns 7.16in) | Encoding (position > length > color) | Palette | Uncertainty shown how | Direct labels or legend | Panels (a)(b)... | Draft caption | Where cited
```

Mandatory figures (unless the author says otherwise):
1. **F-1 hook figure on page 1** (TikZ): the architecture/pipeline of the method, or the one novel feature, so a reviewer understands the write-up in 10 seconds. Spans two columns (`figure*`) at the top of page 1.
2. An **overall framework/workflow** diagram if F-1 is only the novelty feature.
3. At least one **results figure** per headline claim, unless a table is clearly better.
4. An **ablation** figure or table.
5. A **cost/efficiency** figure or table.
6. Sensitivity/qualitative figures **only if data for them exist**.

Figure design rules (condensed from the author's figure rules; apply in P4 and check in P7):
- **Does it need a figure?** Few numbers → table. A figure must show shape, trend, or structure that a table cannot.
- **Encoding:** position on a common scale first; length second; color last. No 3-D, no pie charts, no dual y-axes. Bar charts start at zero. Prefer ECDF to histograms; show distributions when n is large enough.
- **Color:** Okabe–Ito palette (below), plus **redundant encoding** (marker shape/line style/hatch) so greyscale printing still works. No rainbow maps. Sequential data → viridis-type maps.
- **Uncertainty is mandatory** where seeds exist: error bars or bands; the caption states the convention (SD or 95% CI) and n. For n ≤ 5 show the individual points if possible.
- **Direct labeling** over legends when there are ≤ 5 series; otherwise a compact legend.
- **Axes:** labeled with units; light or no gridlines; no plot border; tick discipline (4–6 ticks).
- **Size:** one column = 3.5 in; two columns = 7.16 in; font in figure = same as document footnote size (`\footnotesize`/`\scriptsize`), never below `\tiny`. If text does not fit, split the figure into panels; do not shrink fonts.
- **Never scale a `tikzpicture`** (`scale=` scales fonts). Set `width` on the PGFPlots axis, or design TikZ at final size.
- **Panels:** letters (a), (b) in the same style; shared axes when comparing.
- **Captions:** a caption tells the reader what the figure is, how it was made (seeds, split, interval), and the main take-away in plain words. No claim stronger than the claim card.

Okabe–Ito palette (define as xcolor colors): black (0,0,0), orange (230,159,0), sky blue (86,180,233), bluish green (0,158,115), yellow (240,228,66), blue (0,114,178), vermillion (213,94,0), reddish purple (204,121,167).

### P4.4 Figure/table registry

At the end of the plan, a registry table: `ID | type | claim | data IDs | caption draft | status (planned)`. Status values: planned → built (P7) → inserted (P8) → audited (P9).

### P4.5 Checks and GATE

- Every **headline claim** has at least one table or figure.
- Every T/F item has a claim, a source, and a caption draft.
- Every D-ID has formula + inputs; recompute 5 at random.
- No figure that cannot be built natively (A.7) without a logged decision.
- **GATE P4:** the registry is complete; `STATE.md` updated.

---

## PART P5 — write-up PLAN AND REFERENCES → `05_PAPER_PLAN.md`, `06_REFERENCES.md`

**Goal:** decide what each section says, paragraph by paragraph, which claims/numbers/visuals/references it uses, and how it flows. Written so that P8 is mostly execution.

### P5.1 References first (`06_REFERENCES.md`)

Sources: the author's background research and plan files. Optional: web search if your tools allow it.

For each reference: `key | full reference (authors, year, title, venue, pages/DOI) | category (history/theory/method justification/recent/baseline/dataset/repo) | one sentence: what the source argued or showed | where it may be used (S-ID)`.

Rules:
1. **No fake references. Never.** Copy details exactly from the author's material. If a reference looks incomplete, or you cannot verify it, put it in `GAPS.md`; do not "fix" it from memory.
2. Cover the four pillars where the author's material allows: **historical/similar work**, **theoretical grounding**, **methodological/philosophical justification** (why this logic is valid), **recent work (last 1–3 years)**.
3. The author wants many references: aim for the number the venue norm and the author's file support (a conference write-up often has 25–50). **Real and verified beats many.** If fewer verified exist, state the count in `GAPS.md` and suggest the author run the background-research prompt to add more.
4. Include every baseline's source write-up and the repository URL (if given) and each dataset's source.
5. **Narrative citation rule:** each use must say what the source did. "Reported" is not "reproduced": say a result was reproduced only if the author ran it.

### P5.2 write-up plan structure

Start `05_PAPER_PLAN.md` with:
- the **working title** (3 options; pick one; title names the contribution, no hype);
- the **thesis in one sentence**;
- the **story arc** (motivation → gap → idea → method → evidence → meaning → limits);
- the **contribution paragraph plan** (3–4 contributions, each linked to claims C-IDs);
- the **page budget per section** (see P5.4);
- the **notation table** (symbols used throughout; keep consistent).

Then one **section card** per section, in this template:

```
### S-<n> <Section name>
Job of the section (one sentence):
Claims used (C-IDs) and the allowed level for each:
Numbers used (N/D-IDs):
Tables/figures here (T/F-IDs), and which paragraph introduces each:
References used (keys) and what each is cited for:
Paragraph plan:
  P1: job ... | key sentence ...
  P2: job ...
  ...
"Why" questions to answer in this section (two to four):
Transition in / transition out:
Must NOT say (forbidden claims, banned words, future work not built):
Length target:
```

### P5.3 What each section must do (blueprint)

**Title.** Specific; names the method and the problem; no hype words. Provide three candidates.

**Abstract (one paragraph).** In this order: motivation → problem → proposed method and its main components → experimental setup (data, baselines, seeds) → key results **with numbers** and the statistical statement (seeds, SD; a test only if run) → conclusion with scope. Follow with **Index Terms** (6–8 terms). No citations in the abstract. State what is shown, at the claim level allowed.

**I. Introduction.** Real-world motivation → background → existing limitations → the fundamental problem → intuition behind the approach → main idea → hook figure F-1 (referenced early) → contributions → roadmap. The contributions are a flowing paragraph ("First, … Second, … Third, …"), each tied to evidence, with no claim above its level. End with a roadmap paragraph: what each later section does.

**II. Related Work.** Organized by topic (3–5 topics). For each topic: what earlier approaches did, their strengths, their limits, how this work differs. Fair to prior work; narrative citations; smooth transitions between topics; selective, not a catalogue. The philosophy/theory roots appear here and in the Methodology as short links (technical variant) or as a dedicated section (general variant).

**III. Methodology.** Opens with the framework in plain words. **A. Problem Formulation** (notation introduced before equations; define every symbol). **B. Overall Framework** (architecture and workflow; refer to the TikZ figure). **C. Main Components** (for each component: motivation, intuition, math, algorithmic details, complexity; why this design and why not the simpler alternative; a short root/philosophy link). **D. Loss Functions** (equations; why each term is needed; explain every equation in words). **E. Training Procedure** (optimizer, hyperparameters from the Evidence Book, complexity). Include one algorithm block (pseudocode) for the core procedure. Only describe what was **built and tested**. Planned ideas go to Future Work, clearly labeled.

**IV. Experiments.** **A. Setup:** datasets (sizes, splits), metrics (definitions and direction), baselines (source, author-run or reported), hardware, training configuration, seeds. **B. Main Results:** tables with the strongest baselines; interpret deeply; answer "why does performance change?" with reasoning labeled as interpretation. **C. Ablation:** every component; explain the observed trend. **D. Sensitivity/cost:** hyperparameters, model size, compute. **E. Visualization:** only what the data support. Every number comes from the Evidence Book.

**V. Discussion.** Why the model works (interpretation, level-appropriate), failure cases, generalization (only what was tested), robustness, scalability, computational trade-offs, unexpected observations discussed honestly, future vision (clearly marked as vision).

**VI. Limitations.** Dataset limits, compute needs, assumptions, failure scenarios, generalization concerns, statistical power (for example, few seeds). Built from Section 6 of the Evidence Book and the "scope limits" of claim cards. Specific, not generic.

**VII. Conclusion.** Core idea, contributions, findings (with the key numbers), implications, future directions. No new claims. No new numbers.

**References.** From `06_REFERENCES.md`, IEEE style, in order of first citation. **Appendix** (after references) only if the author supplied extra material (extra tables, derivations, hyperparameter lists).

### P5.4 Page budget (technical variant; adjust to the venue)

Abstract 0.2 · Intro 1.2 · Related 1.0 · Method 2.5 · Experiments 3.0 · Discussion 0.8 · Limitations 0.4 · Conclusion 0.3 · References 0.8–1.0 → about 10 pages in IEEE two-column. Figures and tables are counted inside their sections.

### P5.5 Writing-style rules to embed in the plan (apply in P8)

1. Flowing paragraphs. No bullets/numbered lists in write-up text.
2. Simple, clear English. Short and medium sentences. Define terms on first use. Pleasant, not clipped; no telegraphic style.
3. **Why-driven reasoning, used with control:** at most 2–3 rhetorical "why" questions per section (for example, "One may ask why a gate is needed here. The answer lies in …"). Each must be answered with a reason that comes from the claims or the method, never filler.
4. Honest interpretation phrases: "This behavior suggests that…", "These results indicate…" (levels L3/L2 as allowed).
5. No marketing, no drama, no "revolutionary", no significance inflation.
6. Hedging follows the claim levels (P2.3–P2.4).
7. Humility about limits, in the right section; no apologizing inside the method section.

### P5.6 Coverage matrix (end of the plan)

A table: rows = claims; columns = where they appear (Abstract / Intro / Results / Discussion / Conclusion) and the table/figure. Check:
- every must-have claim appears in Results and in at least one of Abstract/Intro/Conclusion;
- every contribution maps to claims;
- every T/F is cited in some paragraph;
- every limiting claim appears in Limitations;
- no section card contains a claim not in `02_CLAIMS.md`.

**GATE P5**
- All section cards complete (Title through Conclusion, plus Appendix if needed).
- Reference pool verified, with no invented entries.
- Coverage matrix has no holes.
- Notation table complete.

---

## PART P6 — PRE-WRITE AUDIT OF THE PLANS → `06b_PLAN_AUDIT.md`

**Goal:** catch problems while they are cheap to fix (before any write-up text exists).

Open `01`–`06`. Run each audit as its own chunk and log PASS/FIX:

1. **Trace audit.** Pick 10 random N-IDs from the Evidence Book: confirm each has an OBS pointer, and re-open the raw line. Pick 5 D-IDs: recompute.
2. **Claim audit.** For each headline claim: level vs. evidence (P2.3 rules), wording allowed/forbidden, scope limits. Ask the hostile question: "what is the cheapest way a reviewer could break this claim?" If the answer is in the files, fix the claim now.
3. **Misleading-test re-run** on the Drop Register for the headline claims.
4. **Plan consistency.** Notation, terms, dataset names, baseline names, metric names: one spelling each (write a glossary at the end of the plan).
5. **Coverage matrix** (P5.6) recheck.
6. **Reference check.** Each reference has a purpose and exact details; none invented.
7. **Reviewer pre-mortem.** Write the six comments a strict Q1 reviewer would most likely make on this plan (one sentence each: novelty clarity, method rigor, validation sufficiency, baselines, reproducibility, limitations). For each, say how the plan answers it, or add an item to the plan/`GAPS.md`.
8. **Feasibility check.** Can every figure be built natively? Can the page budget fit the visuals?

**GATE P6:** all checks PASS; fixes applied to the right files (not only to the audit file); `STATE.md` updated.

---

## PART P7 — BUILD THE VISUALS IN LATEX → `latex_parts/`

**Goal:** convert every T/F item in the plan to tested LaTeX snippets. One snippet per file: `T-01.tex`, `F-01.tex`, and so on. Data are **inline** (from the Evidence Book/derived values only).

### P7.1 The standard preamble (put this in `latex_parts/preamble_test.tex`; it becomes the write-up's preamble in P8)

```latex
\documentclass[conference]{IEEEtran}   % journal: [journal]; non-IEEE venues: use that venue's class
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{amsmath,amssymb,amsfonts}
\usepackage{booktabs,multirow,array,makecell}
\usepackage{xcolor}
\usepackage{tikz}
\usetikzlibrary{arrows.meta,positioning,fit,shapes.geometric,calc,backgrounds,decorations.pathreplacing}
\usepackage{pgfplots}
\usepackage{pgfplotstable}
\usepgfplotslibrary{fillbetween,colormaps,statistics}
\pgfplotsset{compat=1.18}
\usepackage{algorithm}
\usepackage{algpseudocode}
\usepackage{cite}
\usepackage{microtype}
\usepackage[hidelinks]{hyperref}   % keep last or near-last
% Okabe-Ito palette
\definecolor{Cblack}{RGB}{0,0,0}
\definecolor{Corange}{RGB}{230,159,0}
\definecolor{Csky}{RGB}{86,180,233}
\definecolor{Cgreen}{RGB}{0,158,115}
\definecolor{Cyellow}{RGB}{240,228,66}
\definecolor{Cblue}{RGB}{0,114,178}
\definecolor{Cverm}{RGB}{213,94,0}
\definecolor{Cpurple}{RGB}{204,121,167}
```

Rules: no `minted`, `fontspec`, shell-escape, external images, `\input` of other files, or a `.bib`. If the venue class conflicts with a package, remove the package and log it. Do not load a package you do not use.

### P7.2 PGFPlots/TikZ technical rules (each of these breaks silently if ignored)

1. Set `width=` (and `height≈0.62×width`) **on the axis**; never `scale` a `tikzpicture`. One column: `width=\columnwidth`. Two columns: `width=\textwidth` in `figure*`.
2. Fonts inside axes: `\scriptsize` (10 pt documents) or `\footnotesize`; annotations `\tiny` at the smallest.
3. **Bar charts:** `ybar` needs the bar cycle list **via the key path**, otherwise all bars get one color:
   `/pgfplots/bar cycle list/.style={/pgfplots/cycle list={{fill=Cblue!72,draw=Cblue},{fill=Corange!72,draw=Corange}}}` and set `cycle list name`/`bar cycle list` as needed; always check visually in the compile that bars differ. Add hatch/pattern for greyscale if more than 3 bars per group (`\usetikzlibrary{patterns}`).
4. **Error bars:** use `error bars/.cd, y dir=both, y explicit` with columns `y error=...`, and style through `error bars/error bar style={...}` and `error bars/error mark options={...}` (key path required).
5. **Confidence bands:** `name path=upper` / `name path=lower`, `fill between[of=upper and lower]`, mean line drawn **last**, helper plots marked `forget plot`.
6. **Heat maps:** `matrix plot*` requires `mesh/cols=<n>, mesh/rows=<n>`; add annotated values only if legible.
7. Do not use unknown keys; if a key errors, consult the log message and fix at the source instead of removing the feature.
8. Use `\pgfplotstableread` with inline data (`\pgfplotstableread[row sep=\\,col sep=comma]{ ... }`) or `coordinates {...}`; **all values are copied from the Evidence Book/derived register by ID** (add `% N-014` comments).
9. TikZ diagrams: define styles once (`\tikzset{block/.style={...}}`); use `positioning` and `fit` so spacing is rule-based; arrows `-{Stealth}`; keep text inside nodes at `\footnotesize`; ensure no overlaps; use `figure*` for page-1 hook figure; keep consistent colors (Okabe–Ito) and consistent module names with the Methodology.
10. Every plot has axis labels with units; the legend does not hide data; log axes only with a reason stated in the caption.

### P7.3 Tables

`booktabs` only; `\small` or `\footnotesize` inside `table`; `\setlength{\tabcolsep}{...}` to fit; bold best, `\underline` second best; mean ± SD with `$\pm$`; the caption above the table (IEEE style), the figure caption below. Wide tables: `table*`. A table that does not fit is split or transposed, never shrunk with `\resizebox` below readability (do not use `\resizebox` on a table unless the result remains ≥ `\scriptsize`).

### P7.4 Procedure (chunk = one visual)

For each T/F: **R** (plan item + its data IDs), **D** (write the snippet with `\label{tab:...}`/`\label{fig:...}`, a caption from the plan, and ID comments), **C** (checks below), **L** (log; registry status → built).

**Checks per visual**
- Values match the Evidence Book/derived register (re-open and compare **every** value for small tables; sample 5 for large ones).
- Caption states what, how (seeds, split, interval convention), and the plain take-away.
- Compile test if a LaTeX compiler exists: compile the preamble + this snippet alone. If no compiler exists, do the **static check**: balanced braces and environments, every `\begin` has its `\end`, no undefined colors/styles, no missing library, `\label` unique, `&` and `\\` counts per row match.
- Visual rules (P4.3): palette, redundancy, uncertainty, size, no scaling, readable text.
- **Honesty check:** the visual does not suggest more than the claim level (for example, no truncated y-axis that inflates a small gap in a bar chart; if a zoom is needed use a line/dot plot and say so).

**GATE P7:** all registry items = built; each passed its checks; static/compile logs saved in `LOG.md`.

---

## PART P8 — WRITE the write-up, CHUNK BY CHUNK → `write-up.tex`

**Goal:** a single complete `.tex` file written section by section, each section from its card, claims, evidence blocks, visuals, and references. No section is written from memory.

### P8.1 Skeleton first (chunk 0)

Create `write-up.tex` with: the P7 preamble; title, authors (IEEE author block with the names and emails given by the author); abstract and `IEEEkeywords` placeholders marked `%%% TODO-S0`; section commands for all sections; an inline `thebibliography` placeholder; `\end{document}`. Mark every section with:
`%%%% BEGIN S-3 Methodology` … `%%%% END S-3`.
This lets you replace one section at a time without touching the rest. **Never rewrite the whole file to change one section**: replace only between markers.

### P8.2 Writing order (each is one chunk; for long sections split per subsection)

1. S-3 Methodology (A…E) → 2. S-4 Experiments → 3. S-2 Related Work → 4. S-5 Discussion → 5. S-6 Limitations → 6. S-1 Introduction → 7. S-7 Conclusion → 8. Abstract + title + Index Terms → 9. References/Appendix.

Why this order: the method and the results exist first, so the introduction and abstract can describe what was actually shown, not what was hoped.

### P8.3 Per-chunk procedure

**R — Read**, in this order: (1) the section card; (2) the claim cards it uses (strength, allowed/forbidden verbs); (3) the Evidence Book blocks it uses; (4) the visuals' snippets and their captions; (5) the reference entries it cites; (6) the last paragraph of the previous section (for the transition); (7) P5.5 style rules.

**D — Do**, writing the paragraphs in the card's order. For each paragraph:
- one job (as in the plan); topic sentence first; every sentence carries a fact, a reason, or a link;
- numbers copied from the Evidence Book/derived register **with an ID comment** at the end of the line: `... 0.8123 (SD 0.0041) % N-011,N-012`;
- claim wording at the card's level, with its scope; follow "why" reasoning where the card asks;
- references cited as narrative ("Vaswani et al.~\cite{vaswani} replaced recurrence with attention and showed…");
- equations: introduce notation before; number only equations that are referenced; explain every equation in words right after; keep symbols consistent with the notation table;
- the algorithm block (`algorithm` + `algpseudocode`) with a caption, inputs, outputs, and a reference in text;
- insert the visual snippet at the place the plan says (place `figure`/`table` after the paragraph that first cites it; use `[t]` or `[!t]`; `\ref` with `Fig.~\ref{...}`, `Table~\ref{...}`).

**C — Check** (re-open the written section and read it, then run this list):
1. Every number has an ID comment and matches the Evidence Book. Recompute 3 at random.
2. Every claim sentence matches its card level (read the card again; compare verbs).
3. No banned words (P2.4). No bullets/numbered lists in text.
4. No fact that is not in the files. No planned-but-unbuilt feature described as built.
5. Every figure/table in the section is cited before it appears; every cite key exists in `06_REFERENCES.md`.
6. Notation matches the notation table; terms match the glossary.
7. The section answers its "why" questions; the transitions in/out exist.
8. LaTeX static check of the section: balanced environments/braces, `\label`s unique, math in `$...$`, special characters escaped (`%`, `&`, `_`, `#`, `$`).
9. Length is near the page budget.

**X — Cross-check:** previous sections for contradictions (numbers, naming, scope). **L — Log** and mark the section PASS in `STATE.md`.

### P8.4 Section-specific reminders

- **Methodology:** only what the code/results prove was built. Each component: motivation → intuition → math → algorithm → complexity → why-not-simpler. Each equation is explained in words. One short root/philosophy link per component (technical variant).
- **Experiments:** report seeds and the exact protocol; compare to the strongest baselines; interpret deeply; every "improves" has a number and a baseline name; ablation language uses "in the tested configuration".
- **Discussion/Limitations:** include failures, flat results, cost increases, and low statistical power in plain words.
- **Introduction:** the first sentences are real-world motivation, not "In recent years…"; the contribution paragraph matches claim levels; the roadmap names every later section.
- **Abstract:** after all sections exist; keep numbers consistent with Results; no citations.

### P8.5 References chunk

Write `\begin{thebibliography}{99}` with `\bibitem{key}` entries in IEEE style, from `06_REFERENCES.md` only. Order: by first citation. Every `\bibitem` is cited at least once; every `\cite` has a `\bibitem`. If an appendix was supplied, add it **after** the references with `\appendix`.

**GATE P8:** all sections PASS; `write-up.tex` has no `TODO` markers, no missing visuals, and no placeholder text.

---

## PART P9 — AUDIT, REVIEW, AND FIX LOOPS → `08_AUDIT_REPORT.md`

**Goal:** improve and repair the complete write-up. Run the audits **in this order**, each as a chunk; after any fix, re-run the audits that the fix could affect.

### P9.1 Audit 1 — Number and trace audit

Extract every number in the text (a script is best; else read the write-up section by section). For each: confirm that it has an N/D-ID comment and matches the book. Check rounding consistency, units, metric direction (↑/↓), and that Abstract/Intro/Results/Conclusion agree. Check that every table value equals the Evidence Book.

### P9.2 Audit 2 — Claim audit

List every claim-bearing sentence. For each: card ID, allowed level, verbs used. Find over-claims (words from L4–L5 on L1–L3 evidence), under-claims (L2 wording on L4 evidence), scope missing, unsupported "first/novel/state-of-the-art", and claims that exist in text but not in `02_CLAIMS.md`.

### P9.3 Audit 3 — Strict reviewer simulation

Act as a selective Q1 reviewer (NeurIPS/ICML/CVPR/TPAMI-level). First write **exactly six one-sentence comments**, ordered from most to least critical, each specific to this write-up (novelty clarity; methodological rigor; experimental validation, including seeds, datasets, ablations, significance; baselines vs. state of the art; reproducibility; limitations/overclaiming/presentation), and a one-line verdict. Then write the **full list** of additional minor issues. Then resolve every comment: **fix in the write-up**, **narrow a claim**, or **log in `GAPS.md` for the author** (when it needs a new experiment). Do not invent experiments or numbers to answer a reviewer.

### P9.4 Audit 4 — AI-pattern and style pass (a light edit; it must not change meaning)

Scan and rewrite (keep content, keep numbers, keep citations, keep math and labels untouched):
- significance inflation ("pivotal", "crucial", "landmark", "underscores", "testament");
- vague attribution ("studies have shown" without a citation; "experts suggest");
- AI vocabulary ("delve", "tapestry", "landscape", "foster", "intricate", "showcase", "leverage" as filler, "robust" without a test);
- "-ing" tails that add fake depth ("…, highlighting the importance of …");
- negative parallelism ("not just X, but Y"), forced triples, and em-dash overuse;
- filler openers and generic conclusions ("In conclusion, this work paves the way…");
- the same sentence length and structure repeated through a paragraph (vary rhythm; keep formal register).
Academic neutrality is the correct voice: do not add opinions, first-person asides, or casual tone.

### P9.5 Audit 5 — Completeness and consistency

Coverage matrix vs. the write-up (every must-have claim present). Section blueprint check (P5.3): every required element exists (for example, the Problem Formulation, loss explanation, training procedure, ablation, sensitivity, limitations). Notation/glossary consistency; abbreviations defined at first use; figure/table numbering, references in text, and captions agree; contribution paragraph vs. conclusion vs. abstract agree.

### P9.6 Audit 6 — Figures and tables

Re-run the P7.4 checks on the **compiled/inserted** versions: placement, size, readability, color redundancy, uncertainty shown, captions self-contained, citations in text, and that figures do not repeat the same information as tables without added value.

### P9.7 Audit 7 — LaTeX validity (compile if possible)

If a compiler exists: compile twice, read the log for **errors, undefined references, undefined citations, overfull boxes (> 5 pt), missing packages**. If not: static check of the full file — environments balanced, all `\ref`/`\cite`/`\label`/`\bibitem` matched, no external file commands (`\includegraphics`, `\input`, `\bibliography`), special characters escaped, no placeholder text. Report plainly that the compile was **not** run if it was not run. Do not claim "compiles" without having compiled.

### P9.8 Fix loop rules

1. Fix **at the source** (claim card, Evidence Book, plan, or write-up), then propagate. For example, a wrong number is fixed in the book first, then everywhere it appears.
2. Log each fix: `finding | location | fix | re-audit done`.
3. Run at most **three loops**. After loop 3, anything still open goes to `GAPS.md` for the author, with a proposed action.
4. After the final loop, run Audit 1, 2, and 7 once more on the final file.

**GATE P9:** zero open number mismatches; zero claim above its level; reviewer comments resolved or logged; LaTeX checks done and honestly reported.

---

## PART P10 — FINAL ASSEMBLY AND DELIVERY

1. **Final whole-write-up read**: read `write-up.tex` from top to bottom once, as the reviewer would. Fix remaining issues (re-audit what you touch).
2. **Single-file check:** no external dependencies (A.7); all figures native; references inline; appendix (if any) after references.
3. **Optional cleanup:** keep the `% N-…` trace comments unless the author wants them removed (if removing, do it by script/regex and compile-check after).
4. **Receipt** (put in your final chat message, short): what was done in each phase (one line each); what was verified and how (counts: numbers traced, claims audited, loops run); what was **not** verified (for example, "not compiled", "baseline X source unverified"); open gaps from `GAPS.md`; what the author must decide; a list of what was dropped from the results in the Drop Register (short), so the author can reverse any drop.
5. **Deliver:** `write-up.tex` (and, if useful, the Evidence Book and Claims file as supporting files). Do not paste the whole write-up in chat.

**FINAL READINESS (all must be true):** all gates passed; every number traced; every claim at its level; no invented references; all visuals native LaTeX and checked; no unresolved contradictions affecting headline numbers; honest receipt written.

---

## PART X — FAILURE MODES AND RECOVERY (for weaker agents)

| Failure | How it shows | What to do |
|---|---|---|
| Skipping chunks of results | Coverage ledger incomplete | Return to P1, finish the ledger. |
| "Remembering" instead of reading | Numbers with no pointer | Delete the number, find the pointer, re-add. |
| Writing claims while writing prose | Sentences with no C-ID basis | Remove, or add a claim card in P2 and re-run the gate. |
| Overclaiming drift | "clearly", "significantly", "outperforms" without a number or test | Check the card; replace the verb or add the scope. |
| Picking good seeds | Aggregates over fewer seeds than the protocol | Recompute over all seeds; log. |
| Inventing a reference | Details you cannot find in the files | Remove; log in `GAPS.md`. |
| Placeholder figures | Boxes saying "figure here" | Return to P7; build natively or log a decision. |
| Rewriting the entire file for a small fix | Large diffs, lost text | Edit only between `%%%% BEGIN/END` markers. |
| Declaring "done" early | Gates not ticked | Re-run the EXIT RITUAL. |
| Context reset | You do not know where you are | Read Parts A–C, `STATE.md`, and the current phase; continue from "EXACT NEXT ACTION". |
| Tools missing (no compiler/script) | Cannot run code | Do arithmetic twice by hand with shown steps; do static LaTeX checks; say so in the receipt. |
| Conflicting instructions | Author vs. playbook | Follow the author's explicit instruction; log the conflict. |

---

## APPENDIX 1 — Minimal LaTeX examples (adapt; do not copy values)

**Grouped bars with error bars (one column):**

```latex
\begin{figure}[t]
\centering
\begin{tikzpicture}
\begin{axis}[
  width=\columnwidth, height=0.62\columnwidth,
  ybar, bar width=6pt, ymin=0,
  symbolic x coords={DatasetA,DatasetB,DatasetC}, xtick=data,
  ylabel={Accuracy (\%)}, ylabel style={font=\footnotesize},
  tick label style={font=\footnotesize},
  legend style={font=\scriptsize, at={(0.5,1.03)}, anchor=south, legend columns=-1},
  error bars/y dir=both, error bars/y explicit,
  error bars/error bar style={line width=0.5pt},
  error bars/error mark options={rotate=90, mark size=2pt},
]
\addplot[fill=Cblue!72, draw=Cblue] coordinates {(DatasetA,0) +- (0,0) (DatasetB,0) +- (0,0) (DatasetC,0) +- (0,0)}; % N-IDs here
\addplot[fill=Corange!72, draw=Corange, postaction={pattern=north east lines}] coordinates {(DatasetA,0) +- (0,0) (DatasetB,0) +- (0,0) (DatasetC,0) +- (0,0)};
\legend{Baseline,Proposed}
\end{axis}
\end{tikzpicture}
\caption{What it shows. Mean $\pm$ SD over $n$ seeds, split, metric direction.}
\label{fig:main}
\end{figure}
```

(The zeros above are placeholders **inside this template only**; in the write-up every value comes from the Evidence Book.)

**TikZ pipeline hook figure (page 1, two columns):**

```latex
\tikzset{blk/.style={draw=Cblue,fill=Cblue!10,rounded corners=2pt,minimum height=8mm,
  minimum width=20mm,font=\footnotesize,align=center},
  arr/.style={-{Stealth[length=2mm]},line width=0.6pt}}
\begin{figure*}[t]
\centering
\begin{tikzpicture}[node distance=8mm]
\node[blk] (in) {Input};
\node[blk,right=of in] (m1) {Module 1};
\node[blk,right=of m1] (m2) {Module 2};
\node[blk,right=of m2] (out) {Output};
\draw[arr] (in)--(m1); \draw[arr] (m1)--(m2); \draw[arr] (m2)--(out);
\end{tikzpicture}
\caption{The proposed framework: what enters, what each module does, and what leaves.}
\label{fig:hook}
\end{figure*}
```

**Algorithm block:**

```latex
\begin{algorithm}[t]
\caption{Name of the procedure}\label{alg:main}
\begin{algorithmic}[1]
\Require Inputs and hyperparameters
\Ensure Output
\For{$t=1$ \textbf{to} $T$}
  \State compute \ldots
  \State update \ldots
\EndFor
\State \Return result
\end{algorithmic}
\end{algorithm}
```

## APPENDIX 2 — Quick claim-wording table

| Evidence | Write | Do not write |
|---|---|---|
| 1 run, 1 dataset, +1.0 point | "reached 0.83, 1.0 point above X in this run" | "outperforms", "improves significantly" |
| 3 seeds, gap ≫ SD, 1 dataset | "suggests a gain of 1.7 points over X (mean of three seeds)" | "significantly better", "generalizes" |
| + ablation with clear drop | "removing module M lowers accuracy from a to b, so M must be present in this configuration" | "M is essential for all settings" |
| + 3 datasets, same direction | "the gain holds on all three tested datasets" | "robust across domains" |
| Test run and reported | "the paired test gives p = … (test name, n)" | any p-value not in the files |
| Cost measured on one GPU | "latency was X ms on GPU Y" | "real-time", "scalable" |
| A failure case exists | state it plainly in Limitations | omit it from the write-up while claiming "always" |

## APPENDIX 3 — Gap and log templates

`G-ID | what is missing/contradictory | where found (pointers) | why it matters | proposed action | status (open/asked/resolved)`

`LOG line: [P#.chunk] did: … | checked: … (how) | result: PASS/FIX | not checked: …`

---

**End of playbook. Start with Part A → P0. Return to the matching Part at the beginning of every phase and every chunk.**

---

## COMPANION PART — WRITING CRAFT, BLUEPRINT, `figstyle.tex` & TEMPLATES

> **Merged from `PAPER_WRITING_MASTER_PLAN.md`.** Use the **P0–P10 phase sequence and control files in Parts A–P10 above** as the authoritative workflow. Read the craft sections below during **P5 (plan), P7 (visuals), P8 (writing), and P9 (audit)**. For complete figure-design rules, also consult `FIGURE_MASTER_RULES.md`. *(Any reference below to `PAPER_LOG.md` maps to `LOG.md` in P0–P10.)*

## 1. THE TEN LAWS (short version of everything)

1. **Truth first.** Reality wins. The raw result files beat memory, summaries, and earlier drafts.
2. **No overclaiming.** Say less than the evidence allows, never more. Let numbers impress, not adjectives.
3. **Simple English.** Short and medium sentences. Technical terms only where they are the right term, defined on first use.
4. **No filler, no drama, no slop.** Every sentence carries a fact or moves the argument. See §6 and Appendix C.
5. **Pleasant to read.** Not terse, not telegraphic. Smooth paragraphs with natural transitions.
6. **Paragraphs, not bullets.** See §0.3.
7. **Tell the reader the map early.** The introduction ends with a roadmap paragraph. Every section opens by saying what it will do.
8. **Narrative citations.** Never a bare "[3]". Always say what the cited work argued or showed.
9. **Complete evidence.** Enough experiments, enough strong baselines, enough datasets for the claims made. If not, narrow the claims (§9).
10. **Check everything manually, step by step.** Nothing moves on until the check passes.

---

---

## 5. write-up BLUEPRINT (what each section must do)

Every section follows two habits. It starts with one or two sentences saying what the section will do and why that comes next. It ends with a sentence that makes the next section feel natural. Do not make the ending a repeat of what was just said.

### 5.0 Title

State the method, the task, and the setting in plain words. No hype words. No acronym the reader has not seen.

### 5.1 Abstract

One paragraph, about 150 to 250 words, purely text. No URLs, no code links, no citations, no bullets. Cover in this order: the problem, why current methods fall short, the idea, how it was tested, the main results with real numbers and what they were compared to, and the main limit. A reader who reads only this should understand the whole project. Write it last.

### 5.2 Introduction

Place the **hook figure** at the very top of this section. It is compact and carries the core idea of the write-up in one picture.

Write these paragraphs in this order.

1. **The problem in human terms.** Start with a real, tangible situation. Why does this problem matter to someone? Do not start with technical jargon or with a general statement about the world.
2. **What is wrong now.** What do current methods do, and where do they fail? Cite specific works in narrative form. Be fair to them.
3. **The gap.** State exactly what is missing. One clear statement.
4. **The idea and where it came from.** Two to four sentences on the conceptual root of the idea, then connect it right away to what was built. This is the "philosophical grounding". It must explain *why* the design is shaped the way it is. It must not be abstract talk detached from the method. (General variant: this paragraph introduces the Roots section.)
5. **What we did.** In plain words, what the method is and how it was tested.
6. **Contributions.** One paragraph in prose: "this write-up makes three contributions. First, ... Second, ... Third, ..." Humble wording, no "first ever" claims.
7. **Roadmap.** One paragraph saying how the write-up is organized, section by section, with one clause each. Example: "Section II reviews the work that this write-up builds on. Section III describes the method one module at a time. Section IV explains the experimental setup, and Section V reports the results. Section VI discusses what the results mean and where the work is going, and Section VII lists the limitations and concludes." Adjust to the real sections. Check that every section named exists, in that order.

### 5.3 Related work

Selective and purposeful. Group by theme, not by author. Each paragraph: say what the theme is, say what the cited works showed (narrative), say what they leave open, and say how this write-up relates. Include enough direct competitors that the comparison in the Experiments section is believable. Briefly trace history only where it helps the reader understand why the field moved the way it did. End with the exact gap this write-up fills. Do not list papers just because they were supplied.

### 5.4 Methodology (the "quest")

Begin with a short overview paragraph: the problem restated in one sentence, the main idea, and the list of modules in prose. Place the **overview figure** here.

Then one subsection per module. For each module, use this order.
- *Why this module exists.* One or two sentences stating the limitation it addresses. Use a question when it helps: "How can the model handle X? By ...". (Question rules in §6.5.)
- *The idea behind it.* Two to three sentences on the principle that motivated the design.
- *How it works.* Step by step, in prose: inputs, operations, outputs, equations where needed, hyperparameters and their values, and preprocessing and postprocessing. Place the module's figure next to this text.
- *How it connects to the neighbor modules.* What flows in and out.

If there were earlier prototypes, describe the progression and why the design changed, but only what is real in the code or notes.

**Baselines in full detail.** After the proposed method, describe each baseline: what it is, who proposed it (narrative citation), how it was implemented here, what configuration and hyperparameters were used, and why it was chosen. State plainly what was kept identical between all methods (data, splits, budget, metric, seeds). If a baseline gets more data, more parameters, or more tuning, say so.

Mention the repository in the body: "All code and results are available in [Ref N]," written as a sentence with a normal citation.

Do not leave out any implementation detail that exists in the code. This is a hard rule. Reproducibility depends on it.

### 5.5 Experimental setup

Write in paragraphs. Cover: the datasets (name, source, size, split sizes, license, what a sample is), the preprocessing, the leakage checks that were done, the metrics (defined, with how they are computed), the hardware and software environment, the number of seeds and which, the training budget, and how each baseline was run. State that experiments used the full dataset. Use a table for dataset statistics and a table for hyperparameters. Do not use a list.

### 5.6 Results and analysis (the "climax")

Include every table and every metric from the results files. Do not omit any. For each table or figure, write at least one paragraph that does four things: says what the table contains, states the main observation with the numbers, explains *why* it probably happened (and says clearly when it is a hypothesis rather than a tested fact), and notes where the method does not help. Then include the ablations, robustness checks, efficiency measurements (time and memory), failure cases, and statistics. Order the subsections to follow the claims, not the order in which the experiments happened to run.

Statistics rules are in §9.4.

### 5.7 Discussion and future vision

Connect the results back to the questions asked in the Introduction. Say what the results mean for the field, in modest terms. Then describe the author's vision for where this work is going: planned capabilities and next steps, taken from the features list and vision notes. Mark clearly what is current and what is planned. Do not describe planned features as if they exist.

### 5.8 Limitations

Direct and honest. State what the method cannot do, where it fails, which claims the evidence does not cover, which baselines or datasets were not included and why, the small number of seeds if it is small, and the conditions under which the results may not hold. No hedging language. No burying the limitation inside another topic. Write it as its own subsection or section.

### 5.9 Conclusion

One to three paragraphs. State what was done and the main finding with one or two numbers, then the limits, then the next steps. Do not introduce new facts. Do not end on a big promise.

### 5.10 References

Use the venue's bibliography style. Include the repository as a formal entry (author, title, "GitHub repository", URL). Include any dataset or supplementary-material links as entries. No acknowledgments section.

---

---

## 6. VOICE AND WRITING RULES

### 6.1 Simple, clear English

- Prefer short and medium sentences. A sentence over about 30 words must be split unless it is a clean list-like clause chain.
- Use ordinary words. Use a technical term when it is the correct term, and define it in one clause the first time: "attention, a mechanism that lets each token weigh the other tokens".
- Do not use a rare word when a common one works. Replacement examples: *utilize* to *use*, *leverage* to *use*, *facilitate* to *help* or *allow*, *demonstrate* to *show*, *commence* to *start*, *in order to* to *to*, *a plethora of* to *many*, *numerous* to *many*, *subsequently* to *then*, *methodology* (when you mean one method) to *method*.
- Do not write sentences that sound academic but say nothing. Every sentence must carry a fact, a definition, an explanation, or a necessary step in the argument.
- Prefer active voice: "We train the model for 30 epochs." Use passive only when the actor does not matter.
- Prefer one idea per sentence. Prefer concrete subjects: name the module, the dataset, or the metric.
- Use "we" for the authors' actions. Use "the method" or the method's name for what the method does.

### 6.2 Pleasant, not clipped

The text must not read like a telegram. Vary sentence length. Use connecting words (because, so, however, in turn, as a result) where they carry real logic. Let paragraphs have a clear topic sentence, support, and a link to the next idea. A paragraph is usually 4 to 8 sentences. A reviewer should enjoy reading it, not push through it.

### 6.3 No drama, no hype

State what was done, what was found, and what it means, in measured prose. Do not write suspense ("Surprisingly,"), emotion ("This is a critical challenge"), or revelation ("This changes everything"). Do not use "To our surprise". Present results calmly.

### 6.4 Humility and understatement

We are scientists, not salespeople. Underestimate slightly.

| Do not write | Write |
|---|---|
| We are the first to... | To our knowledge, earlier work on X did not test Y. (Only if you checked.) |
| The best / unrivaled / revolutionary / groundbreaking | The method reaches competitive or higher accuracy than the baselines tested |
| Significantly better (without a test) | Higher by 2.1 points on average over 3 seeds |
| Proves | Suggests / is consistent with / shows (for measured results) |
| Solves | Reduces / improves |
| State of the art | Better than the strongest baseline we tested, [name] |

Do not use "novel" as a decoration. If something is new, say precisely what is new.

### 6.5 Socratic and teaching style (use with control)

the write-up explains, step by step, like a good teacher. When a reader would naturally ask "why" or "how", ask the question in the text and answer it in the next sentence. Example: "Why add a second stage? The first stage ranks candidates only by similarity, so it cannot tell a close duplicate from a useful match. The second stage adds that information."

Limits, so this does not become a tic: use at most two or three such questions per section; never ask a question you do not answer immediately; never ask a question whose answer is obvious; never stack two questions in a row.

### 6.6 Banned claim-words (unless a test supports them)

significant (use only for a statistical test you ran, and name the test), proves, guarantees, always, never, perfect, optimal (unless proven), outperforms (without naming what and by how much), generalizes (unless tested on more than one dataset or domain), robust (unless a robustness test was run), scalable (unless a scale test was run), real-time (unless latency was measured), state-of-the-art, first, novel as decoration.

### 6.7 Narrative citations

Every citation sentence must say what the source did or argued. A bare "[3]" at the end of a vague sentence is not allowed.

Good: "Vaswani et al. [3] replaced recurrence with attention and showed that this speeds up training on translation."
Good: "Following the argument in [7] that small models can match large ones when data are filtered, we filter by..."
Bad: "Transformers are widely used [3]."
Bad: "Many methods exist [1, 2, 3, 4]."

If you need to cite several works for one point, give each its own half-sentence of what it contributed, or cite fewer. Cite where the claim appears. Keep "the write-up reports" separate from "we reproduced": never say a result was reproduced unless the author ran it.

### 6.8 Philosophy and roots, done right

Technical variant: the philosophical or conceptual grounding must be short and tied to design choices. Two to three sentences per component: the principle, then immediately the implementation. Do not write a separate abstract essay. If the principle does not explain a design choice, leave it out. General variant: a medium-sized Roots section is required, still concrete and connected to the contribution.

### 6.9 Storytelling without drama

the write-up has an arc: a real problem, what is wrong with current approaches, how this work approaches it, what was found, and what follows. Let the structure carry the story. Do not add dramatic language to build it.

### 6.10 Things the write-up must never contain

Bullet or numbered lists; an acknowledgments section; URLs in the abstract; any internal note such as "reviewer asked", "TODO", or "as discussed"; text addressed to the author or to the reader about the writing process; any sentence about how the write-up was produced or which tools produced it; placeholders like "XX.X" or "lorem"; hype or marketing words.

---

---

## 7. TABLES

Use `booktabs` rules (top, mid, bottom). No vertical lines. Put units in the header. State the number of seeds and what "±" means in the caption (§9.4). Bold the best value in each column only when the comparison is fair, and say in the caption what bold means. Keep the same method names and the same order of methods in every table. Every table is cited and discussed in the text. A table that is too wide for one column goes in `table*`. Hyperparameters, dataset facts, and implementation settings belong in tables, not in lists.

Caption for a table: say what it contains, the setting (data, split, seeds), what ± means, and the one finding.

---

## 8. FIGURES

These rules are from the author's Figure Master Rules and are mandatory.

### 8.1 Principles

A figure is a claim, held to the same standard as a paragraph. It must be true, complete, legible, and reproducible. If a figure does not change what the reader concludes, cut it. Every number comes from the raw result files, never from memory and never typed from a previous draft. If real numbers are missing, use clearly marked placeholders and list them in `GAPS.md`. Every figure in the write-up is made from the same `figstyle.tex` so they look like one author's work.

### 8.2 Which figures a write-up has

1. **Hook figure** at the very top of the Introduction. Compact, exceptionally clean, and it shows the core idea in one picture.
2. **Overview figure** of the whole method in the Methodology opening.
3. **One figure per major module**, placed next to the paragraph that explains it, with clear arrows for what flows between modules. Do not draw one giant diagram of everything.
4. **Result figures** only where a picture shows what a table cannot.
5. Figures are spread through the write-up, each placed where its concept is discussed. Never cluster them at the end.

### 8.3 Choose the encoding

Comparison of magnitudes across categories: dots with error bars, or bars with a zero baseline. Trend: line plus band. Two continuous variables: scatter. Distribution: ECDF (preferred) or box plot. Two categorical axes: heat map with a color bar. Structure or flow: TikZ schematic. Banned: pie, donut, 3-D, dual y-axes, truncated bar baselines, radar charts, rainbow (jet) color maps.

### 8.4 Color and style

Use the Okabe-Ito palette from Appendix B. No more than 6 series in one axis; beyond that use small multiples. The same concept keeps the same color in every figure. Color is never the only difference between two series: also change dash pattern and marker. White background. No gradients, shadows, or 3-D. Heat maps use viridis, always with a color bar and fixed range.

### 8.5 Technical rules (these break if ignored)

- Never put `scale=` on a `tikzpicture`. It scales the fonts. Set `width=` on the axis.
- Axis width is `\columnwidth` for one column (about 3.5 in in IEEE) or `\textwidth` in a `figure*` for two columns (about 7.16 in in IEEE).
- Font sizes: `\scriptsize` for ticks, labels, and legends; `\tiny` for in-figure notes; never smaller. If it does not fit, split into panels. Never shrink the font.
- Remove the plot border: bottom and left axis lines only. Light horizontal grid only. 3 to 6 ticks per axis, round numbers, `scaled ticks=false`.
- Bar baselines start at zero.
- Log axis only for values spanning many orders of magnitude, and say so in the label.
- Every axis has a label with units.
- Prefer direct labels over legends. If a legend is needed, no box and no fill.
- Panel letters: capital **A**, **B**, **C**, outside the top-left of the panel, and described in the caption. Comparable panels share the same scale.
- Preamble needs `pgfplotstable`, `fillbetween`, `colormaps`, and `\pgfplotsset{compat=1.18}`.
- Bar charts use the bar cycle list defined in `figstyle.tex`. `matrix plot*` needs `mesh/cols` and `mesh/rows`. Error bars need the `error bars/` key path. Do not use the key `tick label shift`; it does not exist.
- Panel-letter macros take bare coordinates, like `iq.north west`, with no parentheses.
- Compile twice. Judge from the second run.
- Vector output only (PDF or TikZ). No PNG or JPG for plots or diagrams.

### 8.6 Uncertainty (mandatory)

Every plotted quantity shows its uncertainty. Many of the author's experiments use exactly 3 seeds. With fewer than 5 runs, do **not** draw a confidence interval. Plot all individual points (small, slightly offset), plus the mean, and connect paired observations across conditions with a thin grey line when the seeds are paired. Report the standard deviation in tables and write "SD over 3 seeds" in the caption. If five or more seeds exist, show a 95% confidence interval of the mean and say so. A distribution plot or a schematic needs no error bars. Always state the convention in the caption.

### 8.7 Captions

Three jobs, in order: say what is plotted with units; say how (number of seeds, interval type, meaning of reference lines and shading); say the one finding. The caption must be understandable without the body text. Do not just repeat the axis labels. Do not use causal language for a correlation. Describe panels: "(A) ... (B) ...". Place captions below figures.

### 8.8 Figure check (run for every figure, record in `PAPER_LOG.md`)

1. It compiles alone with zero errors.
2. Every number matches `NUMBERS_SHEET.md`.
3. Uncertainty is shown, and the caption states the convention.
4. No `scale=` on any `tikzpicture`.
5. It fits the column. Measure the rendered width; do not guess.
6. Fonts are not smaller than `\tiny`, and labels do not overlap.
7. Series are distinguishable in greyscale.
8. There is no banned practice from §8.3 to §8.5.
9. The caption has all three jobs.
10. You looked at the rendered figure at final size. If you cannot view images, say so in `PAPER_LOG.md` and in the final report. Passing a text-based check is not the same as having looked.

---

---

## 12. FORBIDDEN BEHAVIORS (final list)

Never fabricate data, results, references, p-values, hyperparameters, or baselines. Never hide a failed or negative result. Never present a plan or draft idea as an implemented feature. Never claim an experiment was run when it was not. Never claim significance without a test. Never compare unfair setups without saying so. Never write bullets or numbered lists in the write-up. Never use a bare numeric citation. Never leave a placeholder in the delivered write-up unless it is listed in `GAPS.md` and marked in the text for the author. Never include an acknowledgments section. Never put a URL in the abstract. Never omit the repository reference. Never mention the writing process, the tools, or this plan inside the write-up. Never rush; a finished, checked write-up is the goal, not a fast one. Never mark a check as passed if you did not do it.

---

---

# APPENDIX A. LaTeX STARTER (IEEE two-column default)

```latex
\documentclass[conference]{IEEEtran}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{microtype}
\usepackage{xcolor}
\usepackage{tikz}
\usepackage{pgfplots}
\input{figstyle}        % Appendix B (it loads pgfplotstable and libraries)
\usepackage{hyperref}   % keep last

\begin{document}

\title{<Plain title: method, task, setting>}
\author{\IEEEauthorblockN{<Author names supplied by the author>}
\IEEEauthorblockA{<Affiliation supplied by the author>}}
\maketitle

\begin{abstract}
<One paragraph of plain text. No URLs. No citations. No lists.>
\end{abstract}

\begin{IEEEkeywords}
<5 to 6 keywords supplied or agreed with the author>
\end{IEEEkeywords}

\input{sections/sec_introduction}
\input{sections/sec_related_work}
\input{sections/sec_method}
\input{sections/sec_setup}
\input{sections/sec_results}
\input{sections/sec_discussion}
\input{sections/sec_limitations}
\input{sections/sec_conclusion}

\bibliographystyle{IEEEtran}
\bibliography{refs}

\end{document}
```

Section files begin with `\section{...}` and `\label{sec:...}`. The Introduction file starts with the hook figure. Do not add `\section*{Acknowledgments}`. Make sure the section order in `main.tex` matches the roadmap paragraph. If the roadmap names Limitations after Discussion, the files must be in that order.

To measure the real column width of any new template, put `Column width: \the\columnwidth` in a draft, compile once, read the value, then remove that line.

---

---

# APPENDIX B. `figstyle.tex` (copy exactly; edit only the semantic aliases)

```latex
% figstyle.tex: shared figure design system. pdfLaTeX + pgfplots 1.18.
% Rules: Section 8 of the master plan. Change a value here, it changes everywhere.

% --- Palette: Okabe-Ito (colour-blind safe). Yellow is for large fills only.
\definecolor{Cblack}{HTML}{000000}
\definecolor{Corange}{HTML}{E69F00}
\definecolor{Cskyblue}{HTML}{56B4E9}
\definecolor{Cbluishgreen}{HTML}{009E73}
\definecolor{Cyellow}{HTML}{F0E442}
\definecolor{Cblue}{HTML}{0072B2}
\definecolor{Cvermillion}{HTML}{D55E00}
\definecolor{Creddishpurple}{HTML}{CC79A7}
\definecolor{Cgrid}{HTML}{E8E8E8}
\definecolor{Caxis}{HTML}{4D4D4D}
\definecolor{Cannotetext}{HTML}{595959}

% --- Semantic aliases: EDIT PER write-up. Same concept = same colour everywhere.
\definecolor{Hprimary}{HTML}{0072B2}     % this write-up's method
\definecolor{Hsecondary}{HTML}{009E73}   % main comparison
\definecolor{Hbaseline}{HTML}{E69F00}    % published baseline
\definecolor{Hcontrol}{HTML}{56B4E9}     % matched control
\definecolor{Hvariant}{HTML}{CC79A7}     % ablation or variant
\definecolor{Halt}{HTML}{D55E00}         % further alternative
\definecolor{Hreference}{HTML}{4D4D4D}   % bound, ceiling, reference

% --- Libraries
\usepackage{pgfplotstable}
\usepgfplotslibrary{fillbetween}
\usepgfplotslibrary{colormaps}
\usepgfplotslibrary{statistics}
\pgfplotsset{compat=1.18}
\usetikzlibrary{arrows.meta}

% --- Base style: set width on the AXIS, never scale a tikzpicture.
\pgfplotsset{
  figbase/.style={
    width=\columnwidth,
    height=0.62\columnwidth,
    tick label style={font=\scriptsize, /pgf/number format/fixed,
                      /pgf/number format/precision=2, color=Cannotetext},
    label style={font=\scriptsize, color=Cannotetext},
    legend style={font=\scriptsize, draw=none, fill=none,
                  cells={anchor=west}, inner sep=1.5pt, row sep=0pt},
    axis line style={Caxis, line width=0.5pt},
    axis x line=bottom,
    axis y line=left,
    ymajorgrids=true, xmajorgrids=false,
    major grid style={Cgrid, line width=0.4pt},
    tick style={Caxis, line width=0.4pt},
    tick align=outside,
    every axis plot/.append style={line width=0.9pt},
    mark size=1.9pt,
    enlarge x limits=0.06,
    enlarge y limits={0.08, upper},
    scaled ticks=false,
    /pgf/number format/1000 sep={},
  },
}

% --- Line cycle: each series differs by hue, dash, and marker.
\pgfplotscreateplotcyclelist{figcycle}{%
  {Cblue,          solid,          mark=*},%
  {Corange,        dashed,         mark=square*},%
  {Cbluishgreen,   dotted,         mark=triangle*},%
  {Creddishpurple, dashdotted,     mark=diamond*},%
  {Cvermillion,    densely dashed, mark=pentagon*},%
  {Cskyblue,       loosely dotted, mark=otimes*},%
}

% --- Bar cycle: bars need the bar-cycle key path, not a plain cycle list.
\pgfplotscreateplotcyclelist{figbars}{%
  {fill=Cblue!72,          draw=Cblue!85!black},%
  {fill=Corange!72,        draw=Corange!85!black},%
  {fill=Cbluishgreen!72,   draw=Cbluishgreen!85!black},%
  {fill=Creddishpurple!72, draw=Creddishpurple!85!black},%
  {fill=Cvermillion!72,    draw=Cvermillion!85!black},%
  {fill=Cskyblue!72,       draw=Cskyblue!85!black},%
}
\pgfplotsset{
  figbar/.style={
    ybar=0pt, bar width=5.5pt,
    /pgfplots/bar cycle list/.style={/pgfplots/cycle list={
      {fill=Cblue!72,          draw=Cblue!85!black},%
      {fill=Corange!72,        draw=Corange!85!black},%
      {fill=Cbluishgreen!72,   draw=Cbluishgreen!85!black},%
      {fill=Creddishpurple!72, draw=Creddishpurple!85!black},%
      {fill=Cvermillion!72,    draw=Cvermillion!85!black},%
      {fill=Cskyblue!72,       draw=Cskyblue!85!black},%
    }},
    cycle list name=figbars,
  },
}

% --- Uncertainty. Error bars for categories; band for continuous x.
\pgfplotsset{
  figerr/.style={
    error bars/y dir=both,
    error bars/y explicit,
    error bars/error bar style={line width=0.7pt, color=Caxis},
    error bars/error mark options={line width=0.7pt, mark size=2.2pt,
                                   rotate=90, color=Caxis},
  },
  % Band usage (needs fillbetween): draw upper, lower, fill between, then the mean LAST.
  figupper/.style={draw=none, name path=upper, forget plot},
  figlower/.style={draw=none, name path=lower, forget plot},
  figband/.style={fill=#1!18, fill opacity=1, draw=none, forget plot},
  figband/.default=Cblue,
  figline/.style={line width=1.0pt, solid},
}

% --- Heat map: viridis only. matrix plot* needs mesh/cols and mesh/rows.
\pgfplotsset{
  figmatrix/.style={
    colormap/viridis,
    view={0}{90},
    colorbar right,
    colorbar style={font=\scriptsize, width=1.6mm, height=0.62\columnwidth,
      yticklabel style={/pgf/number format/fixed,
                        /pgf/number format/precision=2}},
    every node near coord/.append style={font=\tiny, color=white},
  },
}

% --- Annotations
\newcommand{\figpanel}[2]{%
  \node[anchor=south west, inner sep=0pt, font=\small\bfseries,
        color=Cannotetext] at (#1) {#2};%
}
\newcommand{\fignote}[3][above right]{%
  \node[#1, inner sep=1.5pt, font=\tiny, color=Cannotetext] at (#2) {#3};%
}
\newcommand{\figrefline}[2][Caxis]{%
  \draw[#1, dashed, line width=0.5pt] #2;%
}

% --- Schematics: one accent colour per ROLE, reused everywhere.
\tikzset{
  figbox/.style={rectangle, rounded corners=2pt, draw=Caxis, line width=0.5pt,
                 fill=#1!12, text=Cannotetext, inner sep=3.5pt,
                 font=\scriptsize, align=center},
  figbox/.default=Cblue,
  figarrow/.style={-{Stealth[length=2.2mm, width=1.6mm]}, Caxis,
                   line width=0.6pt},
  figdata/.style={figbox=Cbluishgreen},
  figmodel/.style={figbox=Cblue},
  fighead/.style={figbox=Corange},
  figalt/.style={figbox=Creddishpurple},
  figdashed/.style={figarrow, dashed},
}
```

Typical use for a result figure:

```latex
\begin{figure}[t]
\centering
\begin{tikzpicture}
\begin{axis}[figbase, figbar, figerr,
  ylabel={Accuracy}, ymin=0, ymax=1,
  symbolic x coords={Dataset A,Dataset B}, xtick=data, legend pos=north west]
  \addplot table[y error plus=sd, y error minus=sd] {
    x         y      sd
    {Dataset A}  0.71   0.01
    {Dataset B}  0.64   0.02
  };
  \legend{Ours}
\end{axis}
\end{tikzpicture}
\caption{<What is plotted>. <Number of seeds, what the bars mean>. <The finding>.}
\label{fig:<name>}
\end{figure}
```

(The numbers above are format placeholders. Real figures take values only from `NUMBERS_SHEET.md`.)

---

---

# APPENDIX C. SLOP WATCH-LIST

Search for these. Fix real hits. Words in the first group are almost never needed.

**Words and phrases to remove or replace:** delve, delves into, tapestry, landscape (as in "the AI landscape"), realm, paradigm shift, game-changing, cutting-edge, groundbreaking, revolutionary, transformative, seamless, seamlessly, holistic (unless the author's own technical sense), pivotal, crucial, vital role, plays a key role, it is worth noting, it is important to note, it should be noted, interestingly, notably (as a filler), in today's rapidly evolving, in the era of, in recent years (as an opener), a plethora of, a myriad of, myriad, comprehensive (as praise), robust (without a robustness test), leverage, utilize, harness, unlock, empower, shed light on, pave the way, underscore, showcase, foster, navigate (as a metaphor), embark, journey (as a metaphor), meticulous, intricate, nuanced (as filler), multifaceted, testament to, at the forefront, state-of-the-art (without a named baseline), novel (as decoration), significantly (without a test), dramatically, remarkably, surprisingly, to our surprise, unparalleled, unprecedented, first-ever, best-in-class.

**Habits to remove:** an opening sentence that states something true of all science ("Deep learning has achieved great success"); a closing sentence that repeats the paragraph; "Not only X, but also Y" in every paragraph; threes ("A, B, and C") everywhere; very short dramatic fragments; rhetorical questions that are not answered; em dashes used as decoration; the same sentence opening three times in a row; adjectives that do not change the meaning; abstract nouns standing in for facts ("various aspects", "key factors", "different approaches").

---

---

# APPENDIX D. WRITING EXAMPLES

**Bad (filler, drama, bare citation):**
"In today's rapidly evolving landscape, memory is a crucial and pivotal component of intelligent systems [1,2]. It is worth noting that existing approaches struggle. Our groundbreaking framework revolutionizes this space."

**Good (plain, specific, narrative citation, measured):**
"Language models forget what they read once it leaves their context window. Park et al. [1] store past events in a text log and retrieve the relevant ones at each step, which works for short histories but slows down as the log grows. We ask a narrower question: can the model keep a compact memory that stays fast as the history grows? this write-up tests one way to do that."

**Bad (too terse):**
"Model trained. 30 epochs. Accuracy 0.71. Better than baseline."

**Good (pleasant and direct):**
"We train each model for 30 epochs and report accuracy on the held-out test split. The proposed method reaches 0.71, compared with 0.68 for the strongest baseline, averaged over 3 seeds (SD 0.01)."

**Good Socratic passage:**
"Why does the second module read from the first module's output instead of from the raw input? The raw input contains the noise that the first module was built to remove. Reading the cleaned output keeps that noise out of the later stages."

**Good roadmap paragraph (end of the Introduction):**
"The rest of the write-up is organized as follows. Section II reviews the work this write-up builds on and states the gap more precisely. Section III describes the method one module at a time and then describes the baselines. Section IV gives the datasets, metrics, and training setup. Section V reports the results, including ablations and failure cases. Section VI discusses what the results suggest and where the work is going, and Section VII states the limitations and concludes."

(The numbers in these examples are for style only. Never reuse them in a real write-up.)

---

---

# APPENDIX F. FINAL CHECKLIST (tick only with proof in `PAPER_LOG.md`)

```
[ ] Every input read; every missing item listed in GAPS.md
[ ] FACT_SHEET, NUMBERS_SHEET, REFERENCE_SHEET, CLAIM_LEDGER, FIGURE_REGISTRY complete
[ ] No unresolved contradiction behind any headline number
[ ] Three completeness questions answered; claims narrowed where needed
[ ] Hook figure at the top of the Introduction
[ ] Overview figure and one figure per major module, placed next to their text
[ ] Every figure passed the figure check; uncertainty shown; captions complete
[ ] Abstract: plain text, no URLs, no citations, no lists
[ ] Introduction ends with a roadmap paragraph that matches the real section order
[ ] Every section opens with what it will do
[ ] All implementation details for the new method and every baseline are in the text
[ ] All tables, all metrics, and all comparisons from the results files are reported and interpreted
[ ] Fair-comparison conditions stated in plain sentences
[ ] Seeds stated; no unsupported significance claim
[ ] Limitations are explicit and in their own place
[ ] Future vision is clearly separated from what exists
[ ] Every citation is narrative and from the reference sheet
[ ] Repository is a formal reference and cited in the body
[ ] No bullets, no numbered lists, no \item anywhere in the write-up
[ ] No acknowledgments section
[ ] Slop scan run; every hit read in context
[ ] Read-aloud test done for every section
[ ] Compiled twice, zero errors, warnings listed
[ ] All numbers in the PDF match NUMBERS_SHEET (count checked, mismatches = 0)
[ ] Final report to the author written: done, verified, not verified, needs decision
```

**End of the write-up Writing Master Plan.**
