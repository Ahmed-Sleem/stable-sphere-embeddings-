# Figure Master Rules — v1 (2026-09-24)

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

> A standalone, reusable rule file for producing publication-quality figures in
> LaTeX for **any** write-up — not tied to one manuscript, venue, or subject.
>
> Send this file with any future figure task and it is the complete operating
> manual: what to draw, how to colour it, how to size it, the exact pgfplots
> incantations that work, the ones that break, how to caption it, and how to
> verify it before it enters a manuscript.
>
> Where this file and an older rules file disagree on *figures*, **this file
> wins unless the author says otherwise**. It does not override a venue's own
> author instructions; where a venue is stricter, the venue wins and the
> conflict is recorded.
>
> No secrets, credentials, private infrastructure or non-public data belong in
> this file.

---

## 0. The Standard (read first; it overrides everything else)

**A figure is a claim.** It makes an argument with pictures instead of words,
and it is held to the same evidentiary standard as a paragraph: it must be
true, complete, legible, and reproducible.

1. **A figure is not decoration.** If a figure does not change what the reader
   concludes, cut it. A figure that merely restates a two-line table is page
   budget spent for nothing.
2. **Every plotted quantity carries its uncertainty.** A point estimate plotted
   alone is an overclaim: it asserts a precision the experiment did not
   achieve. This is the single most common defect in submitted figures.
3. **Reality wins.** Numbers in a figure come from the raw result artifacts,
   never from memory, never from a previous draft, never typed by hand.
4. **A check that cannot fail is not a check.** "It compiled" is not a check.
   "It renders" is not a check. A check has a known failure mode.
5. **Render and look at it.** A figure that has not been *seen* at final size
   has not been verified. See §12.2 for what to do when you cannot see.
6. **Siblings, not strangers.** Every figure in one write-up is drawn from one
   style file so they look like one author made them.
7. **Take the time it takes.** Duration is never a reason to ship an ugly or
   unverified figure.

### 0.1 Checklist before starting

- [ ] Read the venue's figure instructions (widths, formats, file naming).
- [ ] Identify every number the figure needs and its source artifact.
- [ ] Decide the encoding (§2.2) *before* opening the editor.
- [ ] Confirm the style file is in the preamble and compiles alone.

### 0.2 Log what was done

For each figure, record: source artifact, the exact filter that produced the
numbers, the compile command, the verification performed, and who looked at it.
A figure without this record cannot be regenerated or defended in a rebuttal.

---

## 1. Scope and precedence

**Applies to:** every figure in a LaTeX manuscript — bar charts, line plots,
scatter plots, heat maps, box plots, histograms/ECDFs, architecture diagrams,
pipeline/flow diagrams, and multi-panel composites.

**Preferred toolchain:** `pgfplots` (data plots) and `TikZ` (schematics),
compiled with pdfLaTeX. Reasons: vector output, the document's own fonts and
math, no external files to lose, and diffable source. Matplotlib is acceptable
**only** when the plot is impractical in pgfplots (e.g. huge point clouds,
images, specialised statistical plots) — and then it must be exported as
**PDF or EPS vector**, never PNG, with fonts embedded and set to the document
size.

**Precedence:** venue author instructions > this file > general aesthetics.

---

## 2. Before you draw

### 2.1 Does this need a figure at all?

Ask, in order:

1. Can it be said in one sentence of text? → **no figure.**
2. Is it fewer than ~6 numbers with no shape to show? → **table, not figure.**
3. Is the point a *comparison of magnitudes*? → bars or dots.
4. Is the point a *trend or relationship*? → line or scatter.
5. Is the point a *pattern over two categorical axes*? → heat map.
6. Is the point a *distribution*? → ECDF (preferred) or histogram.
7. Is the point a *structure* (architecture, protocol, pipeline)? → TikZ
   schematic.
8. Is the point *how the method works*, not a result? → schematic, and put it
   early.

### 2.2 Encoding choice

| Data | Encoding | Never |
|---|---|---|
| Categorical x, magnitude y | bars, or **dots with error bars** (better) | 3-D bars |
| Continuous x, magnitude y | line, band for uncertainty | line with markers only, no band |
| Two continuous variables | scatter | bubble size as a third channel |
| Distribution | **ECDF** | histogram with arbitrary bins |
| Spread across groups | box or violin | mean ± SD as bars |
| Two categorical axes | heat map | clustered 3-D bars |
| Part-of-whole | stacked bars (few categories only) | pie chart |
| Structure / flow | TikZ schematic | a photographed whiteboard |

**Banned outright:** pie charts, donut charts, 3-D anything, dual y-axes,
truncated bar baselines, radar/spider charts for more than ~5 axes.

### 2.3 One figure, panels, or small multiples?

- Same axes, several conditions → **small multiples** (shared scale, one facet
  per condition). Far easier to read than 5 overlaid lines.
- Different units or different data types that belong to one argument →
  **panels** with letters (§7).
- Independent results → **separate figures.** Do not bundle to save space.

---

## 3. Colour

### 3.1 The categorical palette — Okabe-Ito

The default for any categorical series. Colour-blind safe (deuteranopia,
protanopia, tritanopia), the de facto standard in scientific publishing, and
recommended in Bang Wong's *Nature Methods* colour series.

| Name | Hex | Role |
|---|---|---|
| Black | `#000000` | reference, text |
| Orange | `#E69F00` | series 2 |
| Sky blue | `#56B4E9` | series 6 |
| Bluish green | `#009E73` | series 3 |
| Yellow | `#F0E442` | **fills only** — see note |
| Blue | `#0072B2` | series 1 |
| Vermillion | `#D55E00` | series 5 |
| Reddish purple | `#CC79A7` | series 4 |

**Yellow `#F0E442` must not be used for thin strokes or text.** It is too light
against white at ≤1 pt and vanishes when printed. Use it for large fills only.

**Structural greys:** grid `#E8E8E8`, axis `#4D4D4D`, annotation text `#595959`.
Never pure black for gridlines.

### 3.2 Palette discipline

- Order matters: series are assigned in cycle-list order, so put the most
  important and most separable colours first.
- **Maximum 6 categorical series per axis.** Beyond that, no palette saves you —
  switch to small multiples.
- The **same concept keeps the same colour in every figure** of the write-up.
  Define semantic aliases once (§3.3) and never reassign.
- Colour is a *label*, not a *quantity*. Never encode magnitude in hue unless
  using a proper sequential map (§3.4).

### 3.3 Semantic aliases

Define one alias per recurring concept, once, in the style file:

```latex
\definecolor{Hbaseline}{HTML}{0072B2}   % the published baseline
\definecolor{Hours}{HTML}{009E73}       % this write-up's method
\definecolor{Hcontrol}{HTML}{56B4E9}    % the matched control
\definecolor{Hceiling}{HTML}{4D4D4D}    % an upper bound / reference
```

If a reader learns "green = our method" in Figure 2, green must be our method
in Figure 9.

### 3.4 Sequential and diverging maps

- **Sequential:** `viridis` (default), `cividis`, `magma`, `inferno`. All
  perceptually uniform, colour-blind safe, and monotone in greyscale.
- **Diverging:** `RdBu`-style (cool–warm) for signed values centred on a
  meaningful zero.
- **`jet`/rainbow is banned.** It is not perceptually uniform: it manufactures
  boundaries where the data are smooth and hides structure inside flat bands.
  It also fails in greyscale and for colour-blind readers.

### 3.5 Redundant encoding — mandatory

**Colour must never be the only channel** distinguishing two series. Every
series differs in at least two of: hue, dash pattern, marker shape.

This is not fastidiousness. It is the difference between a figure that
survives: greyscale printing, a photocopy, a projector, a colour-blind reader
(~8% of men), and a PDF viewer at 50% zoom.

### 3.6 Banned colour practice

- Red/green as the *only* contrast between two series.
- Rainbow/jet colormaps.
- More than 6 hues in one axis.
- Saturated fills at 100% opacity over text.
- A background that is not white.
- Colour that carries meaning not stated in the caption or a legend.

---

## 4. Type, size, and resolution

### 4.1 Widths

| Venue / class | One column | Two columns |
|---|---|---|
| IEEE (IEEEtran, journals & conferences) | 3.5 in = 88.9 mm = 21 picas | 7.16 in = 182 mm = 43 picas |
| Springer (`llncs`) | ~122 mm (fallback) | ~252 mm (fallback) |
| Elsevier (1p/5p) | ~90 mm / ~140 mm | ~190 mm |
| ACM (`acmart`) | ~84 mm (fallback) | ~178 mm (fallback) |

> **Fallback warning.** Only the IEEE row is quoted from a primary source
> (IEEE's own figure guidelines). The other rows are marked *fallback*: they
> are the values commonly used, but they were **not** verified against the
> venue's current author instructions in this research pass. For a non-IEEE
> submission, measure the real `\columnwidth` in the final class before
> trusting any row but the first — see §4.5 for how.

IEEE additionally caps a figure at 7.16 × 8.8 in and requires vector where
possible; for raster, >300 dpi for colour/greyscale and >600 dpi for line art.
IEEE can shrink a figure but cannot enlarge it — **never size below one
column.**

### 4.2 Never scale a `tikzpicture`

```latex
% WRONG — scales the FONTS too, giving illegible or oversized type
\begin{tikzpicture}[scale=0.5]

% RIGHT — set width on the AXIS; fonts stay at document size
\begin{tikzpicture}
  \begin{axis}[width=\columnwidth, ...]
```

pgfplots deliberately does **not** scale fonts with the axis width. That is a
feature: it is exactly why you must set `width=` on the axis and leave the
fonts alone. If labels do not fit after that, the answer is never to shrink the
font — see §5.6.

### 4.3 Font sizes

Axis labels, tick labels, and legends: `\scriptsize` in a 10pt article,
`\footnotesize` in conference classes with small body text. In-figure
annotations: `\tiny`. Never below `\tiny`, ever.

If `\tiny` does not fit, the figure is too crowded — split it into panels.

### 4.4 Aspect ratio

Bank the plot to ~45°: choose the height so the average slope of the data is
about 45°. A practical default is **height ≈ 0.6 × width** (≈1.6:1) for bars
and lines; heat maps are square or match the data's aspect.

Avoid: extreme letterboxing (flattens every trend) and tall narrow plots
(exaggerates noise).

### 4.5 How to measure the real width

Put this in the draft once, compile, and read the number off the page:

```latex
Column width: \the\columnwidth \quad Text width: \the\textwidth
```

Do this for every new document class rather than trusting a table.

### 4.6 Vector vs raster

- **Vector (PDF/EPS) is required** for line art, plots, and schematics.
- Raster (PNG/TIFF) is acceptable only for photographs and genuine image data.
- Never embed a JPG for anything with text or lines — the ringing artefacts
  around glyphs are visible in print.

---

## 5. Structure: axes, grid, and ink

### 5.1 Drop the plot border

A full rectangle around the data is four lines of ink that carry no
information. Draw only the bottom and left axis lines:

```latex
axis x line=bottom, axis y line=left,
axis line style={Caxis, line width=0.5pt},
```

### 5.2 Gridlines

- **Horizontal only**, very light (`#E8E8E8`, 0.4 pt), **behind** the data.
- Vertical gridlines are almost always noise. Enable them only when the reader
  must read a precise x value off a sparse axis.
- Gridlines exist to aid value lookup, never to decorate. If the reader never
  needs to read a value, drop the grid entirely.

### 5.3 Axis labels and units

Every axis gets a label with units: `Accuracy`, `Isolation memory (bytes)`,
`SNR (dB)`. Put the unit in parentheses after the quantity, never in the tick
labels. Never repeat the unit on every tick.

### 5.4 Tick discipline

- **3–6 ticks per axis.** More is clutter.
- Round numbers only: 0, 0.2, 0.4 — not 0.17, 0.39.
- Turn **off** pgfplots' automatic scaling factors:
  `scaled ticks=false`. An axis that silently relabels everything as
  "×10⁻³" is a figure the reader will misread.
- Ticks point **outward** (`tick align=outside`) so they never overlap data.

### 5.5 Bar baselines start at zero

A bar encodes magnitude by *length*. If the baseline is not zero, the lengths
lie, and the lie is proportional to how much was cut. If the interesting
variation is small and far from zero, **use dots with error bars, not bars** —
or break the axis explicitly with a visible break marker.

### 5.6 Legends versus direct labels

**Direct labelling beats a legend.** A legend forces the reader's eye to
travel back and forth and remember which symbol was which. If there is room,
label the series at its right end, or annotate the last point.

Keep a legend when: series interleave and cannot be labelled cleanly, or there
are more than ~4 series. Then: no box, no fill, no border, entries left-aligned,
placed where it does not cover data.

### 5.7 Logarithmic axes

Use a log axis when values span more than ~1.5 decades or when the argument is
about *ratios* rather than differences (memory in bytes, λ sweeps, parameter
counts). State it in the axis label: `Isolation memory (bytes, log scale)`.
Set explicit ticks at powers of ten. Never log-axis a quantity that can be zero
or negative.

### 5.8 Reference lines

Chance level, a theoretical bound, a joint/upper-bound ceiling, zero: draw as a
thin (0.5 pt) dashed grey line, and **say what it is** in the caption or with an
in-figure note. An unexplained dashed line is a mystery, not a reference.

---

## 6. Uncertainty — mandatory

### 6.1 The rule

**Every plotted quantity gets its uncertainty shown.** No exceptions, no
"the error bars were too small to matter". If they are too small to matter,
showing them costs nothing and proves the point.

Exceptions, and they are narrow:
- A distribution plot (ECDF, box, violin, histogram) *is* the uncertainty.
- A schematic contains no data.
- A quantity with genuinely no spread (a deterministic count) — then say so in
  the caption.

### 6.2 Which interval

State which one you are plotting. Defaults:

| Situation | Show |
|---|---|
| Mean across n ≥ 5 seeds/runs | **95% CI** of the mean |
| n < 5 | **all individual points**, plus the mean; never a CI |
| A distribution | ECDF or box plot, with n stated |
| A count/proportion | binomial CI, or just n |

Prefer CI of the mean over SD: readers care where the mean lies, not how much
individual runs scattered. If you plot SD, say "SD", not "error bars".

### 6.3 Forms

**Discrete categories (bars, points):** error bars, thin, dark, with serifs:

```latex
\addplot+[rfclerrbars] table[y error plus=hi, y error minus=lo] \data;
```

**Continuous x (curves, sweeps):** a shaded band, drawn **before** the mean
line so the line sits on top:

```latex
\addplot[rfclupper]    table[...]; % y = mean + halfwidth  (name path=upper)
\addplot[rfcllower]    table[...]; % y = mean - halfwidth  (name path=lower)
\addplot[rfclbandfill] fill between[of=lower and upper];
\addplot[rfclline]     table[...]; % the mean — LAST, on top
```

Band opacity ~15–25%. The band must be visible but must not obscure anything
underneath.

### 6.4 Say the convention in the caption

Always: *"Error bars: 95% CI across 5 seeds."* A reader cannot otherwise know
whether a bar is a CI, an SD, an SEM, or a range — and those differ by
factors of 3.

### 6.5 Small n

With fewer than 5 seeds, do not draw an interval. Plot every point, jittered if
they overlap, and connect paired observations across conditions with a thin
grey line. A paired line is worth more than any error bar: it shows the
*direction* each seed moved.

---

## 7. Multi-panel figures

### 7.1 Panel letters

- Capital letters: **A**, **B**, **C** — no box around them, no trailing period.
- Placed **outside** the top-left of each panel's data area, never inside it,
  never over data.
- Same relative position in every panel.
- Refer to them in the caption: *"(A) head comparison. (B) memory ledger."*

### 7.2 Shared axes

Panels that are comparable **must share a scale** — same ymin/ymax, same ticks.
Comparing heights across panels with different scales is a visual lie and a
common reviewer complaint. If two panels genuinely cannot share a scale, do not
put them side by side as a comparison; say so in the caption.

### 7.3 Alignment

Align panel edges, not centres. Give every panel the same width and height
unless the data's aspect genuinely differs (heat maps may differ).

---

## 8. Recipes by figure type

All recipes assume the style file in Appendix A is loaded.

### 8.1 Grouped bars with error bars

```latex
\begin{tikzpicture}
\begin{axis}[rfclbase, rfclbars, rfclerrbars,
  ylabel={Accuracy}, ymin=0, ymax=0.6,
  symbolic x coords={Task A,Task B,Task C},
  xtick=data, legend pos=north west]
  \addplot table[y error plus=e1, y error minus=e1] {
    x           y      e1
    {Task A}    0.412  0.031
    {Task B}    0.377  0.028
    {Task C}    0.351  0.026
  };
  \addplot table[y error plus=e1, y error minus=e1] { ... };
  \legend{ours, baseline}
\end{axis}
\end{tikzpicture}
```

Rules: baseline at zero; bar width ≤ 6 pt; thin darker edge on the fill;
gap between groups larger than within groups; **no 3-D, no shadows, no
gradient fills.**

### 8.2 Line with confidence band

```latex
\begin{tikzpicture}
\begin{axis}[rfclbase, cycle list name=rfcl,
  xlabel={SNR (dB)}, ylabel={Accuracy}, xmin=-20, xmax=18]
  \addplot[rfclupper, Cblue] table[x=snr, y=hi] \data;
  \addplot[rfcllower, Cblue] table[x=snr, y=lo] \data;
  \addplot[rfclbandfill=Cblue] fill between[of=lower and upper];
  \addplot[rfclline, Cblue] table[x=snr, y=mean] \data;
\end{axis}
\end{tikzpicture}
```

Rules: band before line; ≤4 lines per axis; markers only if there are ≤10
points per line; line width 0.9–1.0 pt.

### 8.3 Scatter

Marker size ~2 pt, semi-transparent fill (`opacity=0.7`) when points overlap,
thin stroke on the marker. For >2000 points, use a 2-D density/hexbin or
sample — overlapping opaque markers lie about density.

### 8.4 Heat map / matrix

```latex
\begin{axis}[rfclbase, rfclmatrix,
  mesh/cols=5, mesh/rows=5,
  xlabel={Task $j$}, ylabel={After task $i$},
  point meta min=0, point meta max=1]
  \addplot[matrix plot*, point meta=explicit] table[meta=v] { ... };
\end{axis}
```

Rules: `viridis`; **always** a colorbar (a heat map without a scale is
decoration); **always** fixed `point meta min/max` so panels are comparable;
in-cell numbers only if legible at final size — otherwise drop them.

### 8.5 ECDF (preferred over histograms)

```latex
\addplot[rfclline, Cblue] table[x=x, y=cdf] \data;
```

Rules: y from 0 to 1 labelled "Cumulative fraction"; x is the quantity; step
shape (`const plot`), not linear interpolation; one line per group, ≤5 groups.
Histograms are acceptable only when the *shape* of the density matters more
than reading off quantiles — and then fix the bins explicitly and state them.

### 8.6 Box / violin

Show the median, the box, the whiskers, **and the individual points** when
n < 20. State what the whiskers are (1.5×IQR? min–max? percentiles?).

### 8.7 Architecture / pipeline schematic (TikZ)

```
[Input] --> [Encoder] --> [Head variants: A | B | C] --> [Output]
```

Rules:
- One accent colour per **role** (data, model, head, quantum), reused
  consistently.
- Rounded rectangles, 0.5 pt rules, generous inner separation.
- Arrows: `-{Stealth[length=2.2mm, width=1.6mm]}`, 0.6 pt. One arrowhead style
  for the whole write-up.
- Left-to-right or top-to-bottom flow; arrows must not cross without need.
- Label every box; a diagram with an unlabelled box is incomplete.
- **The diagram must be self-contained:** a reader should understand the method
  from the figure and its caption alone, without the body text.

### 8.8 Flow / protocol diagram

Order elements in reading order (top-left → bottom-right). Mark task
boundaries explicitly. Distinguish "training" from "evaluation" phases by
shape or colour, and say which is which in the caption.

---

## 9. pgfplots and TikZ: the technical rules

These are the things that actually break. Each was hit and fixed in practice.

### 9.1 Required preamble

```latex
\usepackage{pgfplots}
\usepackage{pgfplotstable}          % REQUIRED for \pgfplotstableread
\usepgfplotslibrary{fillbetween}    % confidence bands
\usepgfplotslibrary{colormaps}      % viridis (predefined, but needs this)
\usepgfplotslibrary{statistics}     % box plots
\pgfplotsset{compat=1.18}           % always set explicitly
\usetikzlibrary{arrows.meta}
```

Omitting `pgfplotstable` produces a confusing error at the first
`\pgfplotstableread`. Omitting `colormaps` makes `colormap/viridis` unknown.

### 9.2 Set `width` on the axis (see §4.2)

```latex
\begin{axis}[width=\columnwidth, height=0.62\columnwidth, ...]
```

### 9.3 Cycle lists

A **line** cycle list is set with `cycle list name=`.

A **bar** cycle list needs the key path, not the plain style:

```latex
\pgfplotsset{
  rfclbars/.style={
    ybar=0pt, bar width=5.5pt,
    /pgfplots/bar cycle list/.style={/pgfplots/cycle list={
      {fill=Cblue!72, draw=Cblue!85!black}, ... }},
    cycle list name=rfclbarlist,
  }}
```

Bars ignore an ordinary `cycle list name` for fills. Getting this wrong
produces bars that all share one colour — a silent, easy-to-miss failure.

### 9.4 Error bars need the key path

```latex
error bars/error bar style={...},
error bars/error mark options={...},
```

Writing `.cd` inside a `.style`, or using a bare `error bar style=`, does not
work. The failure is silent: error bars appear with default (too thick) styling.

### 9.5 Confidence bands

- Load `fillbetween`.
- Give the upper and lower paths names (`name path=upper`, `name path=lower`).
- Draw the fill **between** them, then draw the mean line **last**.
- Mark the helper plots `forget plot` so they do not appear in the legend.

### 9.6 `matrix plot*` needs the grid declared

```latex
mesh/cols=<n>, mesh/rows=<n>
```

Without them pgfplots raises *"matrix input=image is unsupported for line
plots"* — an error message that gives no hint about the real cause.

### 9.7 Known invalid keys

`tick label shift` is **not** a valid pgfplots key. Use `tick label style={...}`
with `xshift`/`yshift` instead.

### 9.8 Panel-letter macros take bare coordinates

```latex
\rfclpanel{iq.north west}{A}      % correct
\rfclpanel{(iq.north west)}{A}    % WRONG: "No shape named `(iq' is known"
```

### 9.9 Compile workflow

Always compile **twice** — once to resolve references, once to place floats and
cross-references:

```bash
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

Judge the figure from the **second** run. Check the log for:
`undefined citations/references`, `overfull box`, `underfull box`,
`Missing character`, `not defined`.

### 9.10 Speed

For a document with many heavy plots, use `tikzexternalize` so unchanged
figures are not rebuilt:

```latex
\usetikzlibrary{external}
\tikzexternalize[prefix=figures/cache/]
```

Requires `-shell-escape`. Turn it **off** for the final camera-ready build so
every figure is rebuilt from source.

---

## 10. Captions

A caption has three jobs, in this order:

1. **Say what is plotted** — the quantities and their units.
2. **Say how** — n, the error-bar convention, the significance of any reference
   line, the meaning of any shading.
3. **Say the finding** — one sentence on what the reader should conclude.

Rules:

- Place below the figure (IEEE, most venues).
- End with a period. Full sentences.
- **Self-contained:** a reader who reads only the figure and its caption must
  understand the result. Define every abbreviation again in the caption.
- State `n` and the interval type: *"Mean ± 95% CI over 5 seeds."*
- Do not merely restate the axis labels (*"Accuracy versus SNR"* is a wasted
  caption).
- Do not interpret beyond the data. No causal language for a correlational
  plot.
- Panel letters are described: *"(A) heads. (B) memory."*

Template:

```
<What is plotted, with units>. <n, interval convention, reference lines>.
<The one finding the reader must take away>.
```

---

## 11. Organisation and regeneration

### 11.1 One style file, one source of truth

Every figure draws its colours, sizes, and structure from a **single** style
file (Appendix A). Never restate a colour or a size inside a figure.

Consequence: changing the palette is a one-line change, and figures cannot
drift apart.

### 11.2 Numbers are never typed by hand

Every number in a figure comes from a raw result artifact (a JSON, a CSV, a
console dump) through a recorded transformation. Typing a value from memory or
from a previous draft is how figures end up contradicting tables.

If the real numbers are not yet available, plot **placeholders** and mark them
visibly as placeholders:

```latex
% PLACEHOLDER DATA — replace from results.json before submission
```

A placeholder that is indistinguishable from real data is a hazard.

### 11.3 Keep a registry

A single markdown file mapping each figure to: its number, its data source,
what it shows, its status (planned / drafted / verified), and any honesty note
(what it does *not* show). This is what makes a figure set defensible in a
rebuttal and reproducible a year later.

### 11.4 Naming

`fig_<topic>.tex` or numbered `fig01_<topic>.tex`. One file per figure keeps
diffs readable and lets figures be compiled in isolation.

---

## 12. Verification

### 12.1 Mechanical (every figure, every time)

- [ ] Compiles with **0 errors**; warning set compared against a baseline, not
      merely "no errors".
- [ ] Fits the column: measure the rendered bounding box, do not eyeball it.
- [ ] Every number in the figure matches the source artifact **exactly**.
- [ ] Uncertainty present on every plotted quantity.
- [ ] Caption states n, interval convention, and the finding.
- [ ] Panel letters present where there is more than one panel.
- [ ] Greyscale-safe: series separable without colour.
- [ ] No `scale=` on any `tikzpicture`.
- [ ] No banned practice from §13.

### 12.2 Visual — mandatory

Render and **look at the figure at final size**, ideally printed. Look for:

- Text that is too small when the page is scaled to 100%.
- Labels that collide or overlap.
- Series that cannot be told apart.
- Error bars clipped by the axis limits.
- Gridlines drawn over the data.
- Bands that hide the line they belong to.
- A legend that covers data.
- White space that dominates.

**Never shrink a font to make labels fit.** Split the figure into panels
instead. Tiny type is the most common reason a figure is unreadable in print.

### 12.3 When you cannot see the figure

If you are working without the ability to view the rendered page, the
following checks are **necessary but not sufficient** — they catch blank,
overflowing, and clipped figures, but they cannot catch ugly. Say plainly that
visual inspection is outstanding; do not let a passing programmatic check stand
in for having looked.

```python
import fitz                     # PyMuPDF
doc = fitz.open("main.pdf")
page = doc[0]
# 1. ink coverage — catches blank or near-empty panels
pix = page.get_pixmap(dpi=170)
arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
ink = (arr[..., :3].mean(axis=2) < 250).mean()
assert 0.01 < ink < 0.9, f"suspicious ink fraction {ink:.3f}"
# 2. text present — catches missing labels/ticks/legends
text = page.get_text()
for needed in ["Accuracy", "SNR", "ours"]:
    assert needed in text, f"missing label: {needed}"
# 3. bounding box — catches overflow past the column
for b in page.get_text("blocks"):
    assert b[2] <= COLUMN_WIDTH_PT + 1, f"content past the column: {b[2]:.1f}pt"
```

`poppler-utils` may be unavailable in a locked-down sandbox; PyMuPDF is a
pure-Python wheel and installs without root.

---

## 13. Anti-patterns — banned

| Anti-pattern | Why | Instead |
|---|---|---|
| Point estimate with no uncertainty | asserts precision not achieved | error bars / band |
| Pie / donut chart | angle is read poorly, no error bars | bars or a table |
| 3-D bars / 3-D anything | occludes, distorts length | 2-D |
| Truncated bar baseline | lengths lie | zero baseline, or dots |
| Dual y-axes | implies a relationship that is an artifact of scaling | two panels |
| jet / rainbow colormap | not perceptually uniform; invents structure | viridis/cividis |
| Red–green as the only contrast | ~8% of men cannot read it | Okabe-Ito + dash + marker |
| `scale=` on `tikzpicture` | scales the fonts | `width=` on the axis |
| Automatic `×10⁻³` tick scaling | silently relabels the axis | `scaled ticks=false` |
| Chartjunk: gradients, shadows, drop-shadows, bevels | ink that carries no data | flat fills |
| Legend box with a border and fill | competes with the data | borderless legend, or direct labels |
| Vertical gridlines | almost always noise | horizontal only, or none |
| Shrinking a font to fit | unreadable in print | split into panels |
| Numbers typed from memory | contradicts the tables | regenerate from artifacts |
| Caption that restates the axis labels | wastes the caption | state the finding |
| Unexplained dashed reference line | a mystery | caption or in-figure note |
| Panels with different scales, presented as comparable | a visual lie | share the scale, or separate |

---

## 14. Workflow

1. **Decide** the encoding (§2.2) before writing any code.
2. **Collect** the numbers from the raw artifact; write the transformation down.
3. **Draft** with the shared style file; use placeholders if data is pending,
   marked as such.
4. **Compile twice**; read the log.
5. **Verify mechanically** (§12.1).
6. **Look at it** (§12.2) at 100% and in print size.
7. **Update the registry** row to `verified` with the data source.
8. **Only then** does the figure enter the manuscript.

---

## 15. Checkable rule IDs

Machine-checkable subset, enforced by `checks/figure_rules.py`.

| ID | Severity | Rule |
|---|---|---|
| FR-01 | critical | No `scale=` on any `tikzpicture` |
| FR-02 | critical | No `jet`/rainbow colormap |
| FR-03 | high | Every data axis sets `width=` explicitly |
| FR-04 | high | `scaled ticks=false` wherever ticks are drawn |
| FR-05 | high | Figures that plot quantities show uncertainty (error bars or a band) |
| FR-06 | high | No truncated bar baseline (bar axes set `ymin=0`/`xmin=0`) |
| FR-07 | medium | No chartjunk: shadows, gradients, bevels |
| FR-08 | medium | No dual y-axes |
| FR-09 | medium | Bar charts use a bar cycle list |
| FR-10 | medium | `compat=` is set explicitly for pgfplots |
| FR-11 | medium | `fillbetween` is loaded where bands are used |
| FR-12 | low | Error bars use the `error bars/` key path |
| FR-13 | low | Captions state n and the interval convention |

Run: `python3 checks/figure_rules.py [figures...]`

---

## 16. Sources

IEEE and venue guidance:

1. IEEE, *Guidelines for Figures and Tables* — one column 3.5 in / 88.9 mm /
   21 picas; two columns 7.16 in / 182 mm / 43 picas; vector preferred; >300 dpi
   colour, >600 dpi line art.
2. IEEE Author Center, *Resolution and Size for Figures* — never size below one
   column; IEEE can shrink but not enlarge.
3. IEEE Conferences, *Improve Your Graphics* — same column widths; maximum
   7.16 × 8.8 in.

Colour:

4. Bang Wong, *Color blindness*, Nature Methods 8:441 (2011) — the origin of
   the Okabe-Ito palette as a publication standard.
5. Okabe & Ito, *Color Universal Design* — the original 8-colour set.
6. Paul Tol, *Colour Schemes* — SRON technical note; alternative palettes and
   the sequential/diverging schemes.
7. Crameri et al., *The misuse of colour in science communication*,
   Nature Communications 11:5444 (2020) — why rainbow/jet maps mislead.

Design:

8. Tufte, *The Visual Display of Quantitative Information* — data-ink ratio,
   chartjunk, small multiples.
9. Rougier, Droettboom, Bourne, *Ten Simple Rules for Better Figures*,
   PLOS Computational Biology 10(9):e1003833 (2014).
10. Klionsky, *A few key points about figure presentation*, PLOS Biology
    (2015), PMC4502698 — panel letters, label discipline, never shrink type.
11. Cleveland & McGill, *Graphical perception* — why angle and area are read
    worse than length and position (the case against pies).

Technical:

12. pgfplots manual, *Scaling Options* (tikz.dev) — pgfplots does not scale
    fonts with width; set `width=` on the axis.
13. TeX Stack Exchange, verified in practice: `fillbetween` bands; the
    `error bars/error bar style` key path; the `/pgfplots/bar cycle list/.style=`
    requirement for bar fills; `viridis` requiring `colormaps`; `matrix plot*`
    requiring `mesh/cols`/`mesh/rows`.

**Not verified in this pass:** the non-IEEE column widths in §4.1 (marked
fallback), and any venue-specific requirement not in sources 1–3. Measure
`\columnwidth` for each new class.

---

## Appendix A — the reusable style file

Save as `figstyle.tex`, `\input` it after `\usepackage{pgfplots}`, and change
only the **semantic aliases** (§A.2) for a new write-up. Everything else is
write-up-independent.

```latex
% ============================================================================
%  figstyle.tex — shared figure design system. pdfLaTeX + pgfplots 1.18.
%  Rules: FIGURE_MASTER_RULES.md. Change a value here, it changes everywhere.
% ============================================================================

% ------------------------------------------------------- A.1 palette --------
% Okabe-Ito, 8 colours. Colour-blind safe; the de facto publication standard.
% #F0E442 is NOT in the default cycle: too light on white at small sizes.
\definecolor{Cblack}{HTML}{000000}
\definecolor{Corange}{HTML}{E69F00}
\definecolor{Cskyblue}{HTML}{56B4E9}
\definecolor{Cbluishgreen}{HTML}{009E73}
\definecolor{Cyellow}{HTML}{F0E442}
\definecolor{Cblue}{HTML}{0072B2}
\definecolor{Cvermillion}{HTML}{D55E00}
\definecolor{Creddishpurple}{HTML}{CC79A7}

% Structural greys. Never pure black for grid.
\definecolor{Cgrid}{HTML}{E8E8E8}
\definecolor{Caxis}{HTML}{4D4D4D}
\definecolor{Cannotetext}{HTML}{595959}

% --------------------------------------------- A.2 semantic aliases ---------
% EDIT THIS BLOCK for each write-up. One alias per recurring concept; the same
% concept keeps the same colour in every figure of the write-up.
\definecolor{Hprimary}{HTML}{0072B2}     % this write-up's method
\definecolor{Hsecondary}{HTML}{009E73}   % the main comparison
\definecolor{Hbaseline}{HTML}{E69F00}    % the published baseline
\definecolor{Hcontrol}{HTML}{56B4E9}     % a matched control
\definecolor{Hvariant}{HTML}{CC79A7}     % an ablation / variant
\definecolor{Halt}{HTML}{D55E00}         % a further alternative
\definecolor{Hreference}{HTML}{4D4D4D}   % bound, ceiling, or reference

% ------------------------------------------------------ A.3 libraries -------
\usepackage{pgfplotstable}        % inline data tables
\usepgfplotslibrary{fillbetween}  % confidence bands
\usepgfplotslibrary{colormaps}    % viridis
\usepgfplotslibrary{statistics}   % box plots
\pgfplotsset{compat=1.18}         % always explicit
\usetikzlibrary{arrows.meta}

% ------------------------------------------------------- A.4 base style -----
% Set width= on the AXIS and leave fonts at document size.
% NEVER \begin{tikzpicture}[scale=...] — that scales the fonts.
\pgfplotsset{
  figbase/.style={
    width=\columnwidth,
    height=0.62\columnwidth,               % ~1.6:1; bank trends to ~45 deg
    tick label style={font=\scriptsize, /pgf/number format/fixed,
                      /pgf/number format/precision=2, color=Cannotetext},
    label style={font=\scriptsize, color=Cannotetext},
    legend style={font=\scriptsize, draw=none, fill=none,
                  cells={anchor=west}, inner sep=1.5pt, row sep=0pt},
    % structure: bottom and left axis lines only
    axis line style={Caxis, line width=0.5pt},
    axis x line=bottom,
    axis y line=left,
    % grid: horizontal only, very light, behind the data
    ymajorgrids=true, xmajorgrids=false,
    major grid style={Cgrid, line width=0.4pt},
    tick style={Caxis, line width=0.4pt},
    tick align=outside,
    % data marks first
    every axis plot/.append style={line width=0.9pt},
    mark size=1.9pt,
    enlarge x limits=0.06,
    enlarge y limits={0.08, upper},
    % never let pgfplots invent a tick scale factor
    scaled ticks=false,
    /pgf/number format/1000 sep={},
  },
}

% ------------------------------------------------------- A.5 cycle list -----
% Six series. Each differs by hue AND dash AND marker, so every series is
% separable in greyscale and under colour blindness if colour is lost.
\pgfplotscreateplotcyclelist{figcycle}{%
  {Cblue,          solid,          mark=*},%
  {Corange,        dashed,         mark=square*},%
  {Cbluishgreen,   dotted,         mark=triangle*},%
  {Creddishpurple, dashdotted,     mark=diamond*},%
  {Cvermillion,    densely dashed, mark=pentagon*},%
  {Cskyblue,       loosely dotted, mark=otimes*},%
}

% Bars need the bar cycle list key path, not a plain cycle list name.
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

% ------------------------------------------------------ A.6 uncertainty -----
% Discrete categories: error bars. Continuous x: a band. Use one of them for
% every plotted quantity.
\pgfplotsset{
  figerr/.style={
    error bars/y dir=both,
    error bars/y explicit,
    error bars/error bar style={line width=0.7pt, color=Caxis},
    error bars/error mark options={line width=0.7pt, mark size=2.2pt,
                                   rotate=90, color=Caxis},
  },
  % Band usage (needs fillbetween):
  %   \addplot[figupper] table[...];              % mean + halfwidth
  %   \addplot[figlower] table[...];              % mean - halfwidth
  %   \addplot[figband=Cblue] fill between[of=lower and upper];
  %   \addplot[figline]      table[...];          % the mean, LAST, on top
  figupper/.style={draw=none, name path=upper, forget plot},
  figlower/.style={draw=none, name path=lower, forget plot},
  figband/.style={fill=#1!18, fill opacity=1, draw=none, forget plot},
  figband/.default=Cblue,
  figline/.style={line width=1.0pt, solid},
}

% ---------------------------------------------------------- A.7 heat map ----
% Viridis: perceptually uniform, CB-safe, monotone in greyscale. Never jet.
\pgfplotsset{
  figmatrix/.style={
    colormap/viridis,
    view={0}{90},
    % matrix plot* REQUIRES mesh/cols=<n>, mesh/rows=<n> on the axis
    colorbar right,
    colorbar style={font=\scriptsize, width=1.6mm, height=0.62\columnwidth,
      yticklabel style={/pgf/number format/fixed,
                        /pgf/number format/precision=2}},
    every node near coord/.append style={font=\tiny, color=white},
  },
}

% ------------------------------------------------------ A.8 annotations -----
% Panel letters: capital, no box, no trailing period, outside the data area.
\newcommand{\figpanel}[2]{%
  \node[anchor=south west, inner sep=0pt, font=\small\bfseries,
        color=Cannotetext] at (#1) {#2};%
}
% A short in-figure note ("chance = 0.091"). Use sparingly.
\newcommand{\fignote}[3][above right]{%
  \node[#1, inner sep=1.5pt, font=\tiny, color=Cannotetext] at (#2) {#3};%
}
% Reference line (chance, bound, zero): thin, dashed, grey — and explain it.
\newcommand{\figrefline}[2][Caxis]{%
  \draw[#1, dashed, line width=0.5pt] #2;%
}
% Uniform figure frame so every figure is framed identically.
% #1 placement, #2 caption, #3 label, #4 body.
\newcommand{\figfigure}[4]{%
  \begin{figure}[#1]\centering #4\caption{#2}\label{#3}\end{figure}%
}
\newcommand{\figfigurewide}[4]{%
  \begin{figure*}[#1]\centering #4\caption{#2}\label{#3}\end{figure*}%
}

% ------------------------------------------------------- A.9 schematics -----
% One accent colour per ROLE; reuse it everywhere.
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

---

*End of Figure Master Rules v1.*
