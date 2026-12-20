# Self-review of `paper/main.tex` (FULL mode, `PEER_REVIEW_PROMPT` Part II)

Reviewer stance: senior referee, top-tier venue (NeurIPS/ICLR-class). Reviewed: `paper/main.tex` in full, against
`docs/RESULTS_MAP.md`, `paper/PLAN.md` and the stored CSVs. Date: 2026-12-19.

---

## 1. Summary of the submission

The paper argues that the contrastive temperature should be treated as an **exchange rate** between run-to-run geometric
stability and accuracy, rather than as something to learn or grid-search. It measures that exchange at matched drift on
three (plus one confirmatory) corpora, shows the stability side follows a power law in effective negatives that can be
computed from a frozen encoder before training, and turns the price list into a selector that returns the measured ladder's
argmax in 5–7 runs instead of 18–31. Eight alternative remedies are reported as failing at the same standard.

## 2. Verdict

**Major revision** — and every major point below is a *reporting* issue, not a validity issue at the level of the central
claim.

The core claim (C4: selector = ladder argmax, regret 0.000, 5–7 vs 18–31 runs) is supported by stored artefacts, both
offline and live. The measurement claim (C1) is supported on three corpora in a controlled table. The paper's honesty about
what it does *not* show is unusual and should be preserved, not trimmed during revision.

---

## 3. Major issues

| # | Issue | Status |
|---|---|---|
| M1 | **The encoder was never named in the body.** A reader cannot reproduce a fine-tuning result that does not state the model. | **Fixed**: new §2.3 "The setting, once" gives encoder (all-MiniLM-L6-v2, 22.7M, 384-d), 150 steps, batch 32, hardware, seeds, corpora and headroom. |
| M2 | **"Four corpora" in the abstract was not matched by the controlled table** (three rows; the fourth appears only via a different probe). | **Fixed**: the abstract now says three in the controlled table plus a fourth in a confirmatory run, and §3.1 states which is which. |
| M3 | **Regret 0.000 printed everywhere invites the reading that the evaluation is trivial or broken.** | **Fixed**: a "note on the zeros" in §6 explains that regret is zero exactly when the pick *is* the argmax arm, and why that is reported rather than suppressed. |
| M4 | **No learnable-temperature baseline at matched compute**, while the paper argues on cost grounds against learning τ. | **Not fixed — recorded as a limit.** Running it is a new experiment; the limitation now says so in one sentence instead of leaving the argument one-sided. |
| M5 | **No significance testing on the temperature tables.** | **Partially fixed**: the limitation states that effect sizes are quoted against the replay floor and per-arm seed spread, and that no p-values are quoted. Deliberately not fixed by inventing a test post hoc. |
| M6 | **A reader may ask why the interior regime is missing.** | Already handled: Appendix B reports the three attempts (two void, one invalid) and the instrument lesson. Nothing to change; flagged here so a revision does not cut it for length. |

## 4. Minor issues

| # | Issue | Status |
|---|---|---|
| m1 | The exchange-rate claim's "0.03 accuracy" bound is a maximum over four corpora; the paper should not read as if all four cost 0.03. | Text already gives each corpus separately in Table 1; abstract's "at most 0.03" is correct as a bound. Kept. |
| m2 | Figure 4's bar chart mixes a live comparison (31 vs 15) with an offline one (18 vs 6) in one axis. | Caption states both pairs explicitly; kept for compactness, but the legend was rewritten to name the two settings. |
| m3 | The bbc-news table has three arms and no seed spread; a reader may over-weight it. | Caption says "the three arms that share a drift window"; the text uses it as a falsifier of a universal sign, not as an estimate. |
| m4 | $\lambda = 4$ appears in the text but is not in the parameter table. | The table says $\lambda$ is the user's and reports four values in §6.1; acceptable, noted for copy-editing. |
| m5 | Two sections both explain the two-end rule (method and results). | Kept: one is the procedure, the other is its ablation (98 % → 16 %). Not redundant. |

## 5. Questions a referee will ask, and where the paper answers them

1. *Is the disagreement real or numerical?* §2.1: replay floor $1.5\times10^{-6}$, $R = S/W \sim 10^{5}$.
2. *Is the comparison fair across temperatures?* §2.2: matched drift, learning rate solved per arm.
3. *Is the law a law?* §4.2: form yes, exponent a range 0.36–0.64, provenance of each fit attached, third corpus un-fittable.
4. *Does it transfer?* §6.3: one live corpus outside every fit; the limitation says "one".
5. *What fails?* §7: eight remedies, including the one this project started from.

## 6. Reproducibility and integrity

- Every table/figure cell traces to a file; Appendix C is the claim→artefact index.
- Three instrument errors are disclosed in §10 (a mis-keyed ladder row, a stale package in a live run, and the same
  mis-keying surviving in the offline bench). This is above the norm and strengthens rather than weakens the paper.
- No number in the text was produced by the writing process; the figure lines were recomputed from the measured points
  (the power-law intercept is 0.49, not an eyeballed constant).

## 7. Mechanical checks performed

| Check | Result |
|---|---|
| Environment balance (`\begin`/`\end` by name) | 0 unmatched |
| Brace balance | 0 negative depth, closes at 0 |
| Labels ↔ references (`\ref`, `\eqref`, `\figref`, `\tabref`, `\secref`) | 0 broken, 0 unreferenced |
| Citations ↔ bibliography | 0 missing, 0 unused |
| `\addplot` termination | 12 / 12 end with `;` |
| Plot coordinates inside declared axis limits | all inside (checked numerically) |
| Log-axis non-positive coordinates | none |
| Duplicate `symbolic x coords` | none (the earlier duplicate was removed in the first revision of the figure) |
| Table column counts | verified by hand against each column spec, including the two `\multicolumn` rows |
| Text-mode `_` / unescaped `%` | none found |
| Parse of the text body by an independent LaTeX parser (`plasTeX 3.1`) | parses with no errors (warnings only for the file's own `\secref`/`\tabref`/`\figref`/`\url` macros, which LaTeX resolves) |

**Not performed, honestly:** an actual `pdflatex` run. This sandbox reaches only PyPI and the GitHub API; there is no TeX
distribution, `tectonic` cannot be installed (its release assets redirect to a blocked host, and it needs a bundle from
CTAN at first run), and no PyPI package ships a working engine. The checks above are the strongest available substitute and
are listed so that the first real build can be compared against them.

---

**Recommendation to the author:** build once with `pdflatex main.tex` twice, confirm the 4 figures and 11 tables place as
intended, then submit to a venue where a measurement-plus-method contribution with an honest negative-results section is at
home (NeurIPS/ICLR main, or TMLR for the journal route).
