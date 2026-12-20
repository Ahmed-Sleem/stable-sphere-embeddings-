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

