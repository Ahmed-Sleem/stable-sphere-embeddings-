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
