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

