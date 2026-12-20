# write-up BUILD PLAYBOOK — Evidence-First, Phased Method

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

