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

