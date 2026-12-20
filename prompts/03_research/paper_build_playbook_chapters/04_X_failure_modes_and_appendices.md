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

