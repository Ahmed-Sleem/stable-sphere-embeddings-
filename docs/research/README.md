# Research folder — collected literature, baselines and measurement design

Purpose: hold everything we have learned *about the topic* (not about our runs), in a form that can
be audited later. Nothing here is a result of our experiments; it is prior art, definitions, and
candidate comparators.

| File | What it answers |
|---|---|
| `LITERATURE_REVIEW.md` | What is already known, by theme, and what each source does **not** establish |
| `INSTABILITY_EVIDENCE.md` | **How instability is actually proven** — per-study design, exact metric formulas, what "proven" means, the seven uniform omissions, the threats to validity |
| `PROBLEM_FRAMING.md` | **The normative framing** — the problem in one sentence, what it is not, the four layers a claim must specify, the stability ratio **R**, terminology glossary |
| `SOURCE_LEDGER.md` | Every source: ID, full reference, URL/DOI, status, access date, exact use, maturity |
| `BASELINE_CATALOGUE.md` | Candidate baselines and cutting-edge comparators — **the owner chooses from this list** |
| `BENCHMARKS_AND_METRICS.md` | Datasets, metrics, statistics, decision rules, environment/reproducibility contract |
| `GAP_AND_NOVELTY.md` | The exact hole our question sits in, and what a defensible contribution would need |

## Evidence maturity legend (used in every file here)

| Tag | Meaning |
|---|---|
| **P** | Primary source read at abstract + key results (arXiv/ACL/CVF/NeurIPS/JMLR/Springer page) |
| **P–** | Primary source, abstract only |
| **S** | Secondary summary (blog, agregator, explainer). Useful to find papers; **never** cited as evidence |
| **V** | Verified number quoted from the source text in this session |
| **U** | Unverified — written from memory or cited second-hand; must be checked before publication |

## Rules for this folder

1. A source enters only with a URL/DOI and a `P/S/U` tag. Secondary summaries are recorded as
   discovery aids and marked **S**.
2. Numbers are quoted with their source ID and marked **V**; otherwise they are not quoted.
3. "Not found" is written as *"not found in the sources searched (terms listed)"* — never as
   "does not exist".
4. Full texts were **not** read in this pass; searches returned abstracts and key sections. This is
   recorded as an open gap in `_working_docs/AUDIT_AND_TODO.md`.
