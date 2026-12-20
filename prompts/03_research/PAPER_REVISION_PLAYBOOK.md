# write-up Revision Playbook — LaTeX Revisions (v2)

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

> **Merged source:** Combines `PAPER_REVISION_MASTER_RULES.md` (core backbone) with unique LaTeX & field-lesson appendices from `PAPER_REVIEW_REVISION_LAW.md` (both originals archived under `_archive/merged_conflicts/B1_paper_revision/`).
>
> **Locked Policy Decisions:**
> - **Format:** **LaTeX only.** *(If you ever need Word `.docx` zip-XML rules, consult the archived original `PAPER_REVIEW_REVISION_LAW.md` §22.)*
> - **Published results:** **Strict append-only** — keep all old results untouched; only append new results.
> - **Marked-copy macros:** **Both options kept** (Option A: `\ifrevcolor` + `RGB{0,140,0}` + clean-copy pixel proof; Option B: `green!50!black` + `revblock` + `\texorpdfstring`).
> - **Disclosure:** Explicit short opening **policy paragraph** (*"all originally published numbers kept untouched..."*) + **minimal disclosure** for everything else (no volunteered internal tool/GPU/failed-run details unless author opts in).

> A standalone, reusable rule file for the whole journey that follows a journal
> decision letter: reading the comments, running or re-running experiments,
> revising the manuscript with tracked (coloured) edits, verifying everything
> mechanically and visually, and writing the point-by-point response letter.
>
> Send this file with any future revision task and it is the complete operating
> manual. It generalises the author's standing requirements from completed
> revisions and borrows the surviving clauses of the earlier rules files
> ("Agent Working Rules", "write-up Review Revision Law"). Where this file and an
> older rules file disagree, **this file wins unless the author says otherwise**.
>
> No secrets, credentials, private infrastructure details or non-public
> operational data belong in this file.

---

## 0. The Standard (read first; it overrides everything else)

**The revision must be submission-ready, truthful, complete and
reviewer-focused.** Not "better than before", not "good enough for now".

1. **Take the time it takes.** Duration is never a reason to ship something
   partial. Give every task its time and attention, no matter how long.
2. **Nothing half-built.** Every reviewer point is either closed with evidence,
   or answered honestly as infeasible, or recorded as a tracked gap. There is
   no third state.
3. **Reality wins.** When memory, summaries, notes and actual files disagree,
   the actual files and command outputs win. Verify directly before claiming.
4. **A check that cannot fail is not a check.** Every verification must have a
   known failure mode; an assertion that passes on wrong input is not a check.
5. **No overclaiming, ever.** The manuscript may claim exactly what the
   evidence supports, and the letter may claim exactly what the manuscript
   contains.
6. **Self-validate, always.** Never report work as done on the strength of
   having written it. Prove it, then compare the proof against what was asked.

### 0.1 Checklists are mandatory
Before any non-trivial task write an explicit checklist, one atomic line per
requirement *including the requirements implied but not stated*. Tick an item
only when a command or a rendered page has proved it — not when it compiles,
not when it looks right. At the end, do a line-by-line comparison of the
original request against the checklist; anything unticked is done now or
recorded as a tracked gap, never silently dropped. Ready-made checklists are in
Appendix A.

### 0.2 Log everything
Every task gets a log entry: what was changed, where (file + section/line),
how it was verified, and the outcome. Three permanent records:
- **implementation log** — per-task entries, append-only;
- **change log** — per session summary;
- **status page** — one page, current state, next steps, deadline slack.

---

## 1. Intake and identification

1. **Identify the manuscript by CONTENT, never by title or filename.** Titles
   change between submission, editorial records and drafts. Compare tables,
   model lists, section structure and numerical fingerprints.
2. **Promote a byte-identical pristine copy** of the submitted source into the
   working tree and never modify it. All edits happen in a separate working
   copy. The pristine copy is the diff baseline for the whole revision.
3. **Record hashes** (md5/sha256) of every intake artefact: source, decision
   letter, comments, notebooks, result logs.
4. **Verify the reviewer roster from the editorial system, never by
   assumption.** Missing reviewer numbers (e.g. "no Reviewer 2") are facts to
   confirm with the author, not gaps to invent around.
5. **Parse the comments verbatim** into a permanent inventory file: reviewer,
   point id, exact text, action type (add experiment / fix formatting / fix
   claim / explain / add reference), and the manuscript locations it touches.
6. **Establish code provenance**: which repository/notebook produced which
   published number; what code still exists; what is lost. Lost code is a
   disclosure, not a secret.
7. **Record the deadline** (first-author window, extra-author window) and
   recompute the slack at every session start and session end.
8. Compile the pristine source **before any edit** to prove the toolchain
   works and to capture the baseline warning/error set. Re-install any
   missing toolchain (LaTeX engine, bundles, PDF libraries) immediately;
   `/tmp`-installed tools do not survive between sessions.

---

## 2. Planning gate: no editing before an approved plan

1. **Do not start editing at all until a detailed plan exists and the author
   has approved it.** Plan first, in chat *short, concise and simple*; in a
   plan file, in detail.
2. The plan maps **every reviewer point → exact edit (location + content
   sketch) → verification method**, plus every new experiment → table/figure →
   section, plus the moderation pass and the letter.
3. The plan states the **numbering policy** up front: new tables are appended
   where published table numbers cannot shift; if a figure must be inserted
   earlier, the renumbering mapping is written into the plan and later into
   the letter.
4. Decisions that are the author's to make are presented as **2–4 explicit
   options with a recommendation** (e.g. "change the number / explain it /
   relabel as two runs"), never decided silently.
5. Execution is **point by point**: finish one plan item, verify it, log it,
   then move to the next. Never batch unverified edits; never move on from a
   point that is not fully finished and double-checked.

---

## 3. The inviolable rule: published results

1. **Never alter, replace or delete an existing published number.** New
   results are **append-only**.
2. **Strict append-only policy:** keep ALL originally published numbers untouched
   during revision — **only add/append** new runs, tables, intervals, or clarifications.
   Do **not** edit, overwrite, or delete old published results. *(If a reviewer or
   editor explicitly requests a numeric discrepancy be addressed, keep the original
   number as published, append the new run/recomputed value clearly labeled beside
   it, run a cascade check across all tables/text, and explain the difference transparently
   — never silently replace the old number.)*
3. **Formatting-only fixes** (bold placement, column alignment, table rules)
   are always allowed provided every value stays byte-identical; prove it
   with a numeric-token diff of the table before/after.
4. **Hiding results:** results that serve no purpose in the write-up's argument
   may be omitted from the manuscript **only if** (a) no reviewer asked for
   them, (b) their omission is recorded in the internal results document, and
   (c) nothing cited elsewhere depends on them. Results a reviewer requested
   are never hidden. Omission is never a substitute for honesty.
5. **Withdraw, don't defend.** If a published claim (e.g. a significance
   statement) has no supporting computation anywhere in the code or logs, it
   is withdrawn openly in the manuscript and in the letter, with the evidence
   for the withdrawal.

---

## 4. Minimal-edit doctrine

1. The **smallest edit that closes the comment** is the right edit. No
   drive-by rewrites, no restyling of untouched paragraphs.
2. Keep an edit census (count of marked edits) and be able to justify each
   one by reviewer point id.
3. When a reviewer's suggested wording is correct, **adopt it almost
   verbatim** — it removes an argument and costs nothing.
4. Every edit, however small, is marked (see §5). An unmarked edit is an
   unverifiable edit.

---

## 5. Marked copy and clean copy

1. **All changes render in green** (or the colour the author chooses). Choose
   whichever LaTeX macro option fits the manuscript best (**Option A** recommended
   for full marked + clean dual builds; **Option B** for lightweight inline edits):
   - **Option A (`\newif\ifrevcolor` global switch + `RGB{0,140,0}`):** single switch
     controlling marked vs clean builds, plus `\revcoloron` for whole floats and the
     mechanical clean-copy + pixel-verification proof (Appendix C).
   - **Option B (`green!50!black` + `revblock` environment):** simple robust inline
     macro `\DeclareRobustCommand{\rev}[1]{\textcolor{green!50!black}{#1}}` and
     `\newenvironment{revblock}{\begingroup\color{green!50!black}}{\endgroup}` — plus
     `\texorpdfstring{\rev{...}}{...}` whenever `\rev` appears in titles/headings.
2. The **clean publication copy is generated mechanically** from the marked
   source by flipping the one switch line — never by hand-editing a second
   file. After generating it, *prove* it: the two PDFs must have identical
   extracted text, the clean PDF must contain **zero** markup-coloured pixels
   (sample the pixels), and both must compile with 0 errors.
   (Known trap: shell-escaping inside `python -c "..."` can turn the
   replacement string into a no-op; always assert the switch actually
   changed.)
3. The manuscript must be **publication-ready in content**: no TODOs, no
   notes-to-self, no "as the reviewer requested" meta-commentary, no
   placeholder text. The markup is colour only.
4. Deliver both copies plus compiled PDFs of both.

---

## 6. Experiment gates (when new runs are needed)

1. **Budget gates, stated in the plan:** per-experiment wall-clock cap,
   per-session cap, hardware named (e.g. Kaggle T4×2). Data may be
   subsampled and sizes varied to fit; the subsampling is disclosed.
2. **Comparisons must be parameter-matched** (or the mismatch disclosed and
   excluded from "comparable" claims).
3. **Additive code only:** new experiments live in new notebooks/files with
   new names in the public repository; original notebooks are never edited or
   deleted. The letter states this.
4. **Wait for run results before editing the manuscript** if the author so
   chooses; do not write results into the write-up before they exist.
5. **One unified protocol** for all new runs; document every previously
   undocumented step that the scale or the metric depends on (target
   transforms, standardisation constants, subset construction, checkpoint
   policy, seed list, SD convention).
6. **Disclose deviations** honestly: hardware differences, gradient
   checkpointing, shared projections, decode settings, generation pathology,
   parse-rate asymmetries. Disclosures go in the write-up, not only in logs.
7. **Statistics before claims:** item-level paired tests with multiplicity
   correction, confidence intervals, and a minimum-detectable-effect / power
   statement. If the test set cannot resolve the observed differences, say
   exactly that, and rank results as point estimates, not orderings.
8. **Re-implementation honesty:** rows produced by your own re-implementation
   of code that is not public are flagged (e.g. †) with a footnote saying they
   are independent reconstructions, not reproductions.

---

## 7. Verification doctrine (how code, numbers and write-up are checked)

### 7.1 Machine checks (run after every edit batch and at the final gate)
- **Numeric integrity:** an assertion script compares the numeric tokens of
  every *original* table, pristine vs revised — must be identical.
- **New-number traceability:** every new number in the manuscript is asserted
  present and equal to the value in the verified results file / run log
  (mind LaTeX protections such as `6{,}751.15` when matching).
- **Headline preservation:** the published headline values and their
  `mean ± sd` spellings are asserted present, unchanged.
- **Compile:** 0 errors, and the warning set compared against the pristine
  baseline (new warnings must be explained or fixed).
- **References:** 0 unresolved `\ref`/`\cite` (`??` count in extracted PDF
  text = 0).
- **Overclaim scan:** grep the overclaim vocabulary (Appendix B) and justify
  or fix every hit that describes *our* results.
- **Leftover scan:** 0 literal markup artifacts (`**`, TODO, FIXME), 0
  occurrences of superseded titles/counts.

### 7.2 Patch hygiene
- Apply edits with scripts that **assert `count(old)==1` before replacing**
  and write the file only after all asserts pass; after a failure, re-run the
  *whole* patch (a mid-script abort applies nothing).
- After every patch session, **prove the file actually changed** (grep/diff);
  a silent no-op is the worst outcome.
- Re-run the full validator suite after every patch session, not at the end
  only.

### 7.3 Visual checks
- **Render and look.** Every new or changed figure, table and the markup
  itself is rendered to an image (≥150 dpi, cropped) and inspected by eye.
  Bounding-box bugs (a stray arrow stretching a `resizebox`), overlaps and
  tiny type are only visible this way.
- Check float placement and page breaks around inserted material.

### 7.4 Reference verification
- Every reference a reviewer names is added with **fully verified
  bibliographic data**: Crossref lookup (authors, venue, volume, article
  number, year) **and** DOI resolution (HTTP 200). Record both in the log.
- Entries follow the manuscript's existing bibliography style and sort order.
- Do not add unverifiable "root" references to look thorough; the named ones
  plus what the evidence supports are enough.

### 7.5 Reviewer-reported typos and inconsistencies
- Before "fixing" a reported typo, **render the page at high dpi and measure
  it** (word-gap comparison against neighbouring pairs). PDF text-extraction
  artifacts (bold-span boundaries swallowing spaces) are not typos; answer
  with the evidence and touch the text only if genuinely useful.
- Before "fixing" a reported numerical inconsistency, first determine the
  *provenance* of each number (which run, which seed, which checkpoint); if
  provenance is unrecoverable, say so and answer with new evidence instead of
  altering published values.

### 7.6 Final read-through
- Read the **compiled PDF** end to end, chunk by chunk (title/abstract →
  each section → references). Fix what it surfaces, then **re-run all machine
  checks and re-render** the affected pages. A read-through without a
  re-verification pass afterwards does not count.

---

## 8. Figures and tables craft

1. Match the manuscript's existing libraries and visual language (e.g. TikZ /
   pgfplots with the same option sets); new figures must look like siblings of
   the old ones.
2. Style bar: modern, minimal, top-tier, pretty — pastel fills, thin rules,
   clean arrows, no chartjunk; self-contained captions.
3. A framework/overview figure must show every element the reviewer listed,
   and be self-contained (protocol visible inside the figure).
4. `tabular*` without `\extracolsep{\fill}` (or the class equivalent) raises
   underfull-alignment warnings — fix the specifier, never the values.
5. Watch `resizebox` bounding boxes: an off-picture coordinate silently
   shrinks all type. Verify by rendering.
6. Numbers in tables are sacred (§3); only specifiers, bolding and captions
   move, and each such move is a marked edit justified by a reviewer point.

---

## 9. Language, claims and tone

1. **Moderate to the evidence:** replace "demonstrates / proves / confirms /
   superior / significant" about own results with "indicates / is consistent
   with / records a lower MSE than / in this experimental setting", plus
   explicit pointers to the statistics section.
2. Keep the **author's vision and voice**: hedged future-work framing
   ("indicates better reasoning potential") survives; only the strength of
   claims changes.
3. Withdrawn claims are withdrawn **openly** ("we withdraw the significance
   claim made in an earlier version of this section"), never quietly deleted.
4. Limitations gain every new honest limitation the revision discovered
   (power, absolute accuracy, benchmark breadth, qualitative-evidence scope).
5. Proofread the whole manuscript: list/punctuation normalisation, consistent
   hedge language, title aligned with the editorial record.
6. No robotic writing anywhere the author's voice or the letter's voice
   appears; each answer is written for its specific comment.

---

## 10. Session discipline

1. **One point at a time** (§2.5). Finish → verify → log → next.
2. **Avoid very long sessions.** Split the work into logical blocks; at the
   end of a block, checkpoint to the author with a 5–10 line summary (what is
   done, what is verified, what remains, any decision needed) and wait for
   "continue" or for feedback. A preview PDF of the current state may be
   handed over at checkpoints.
3. **Give each task its time and attention no matter how long** — a checkpoint
   is a pause, not a shortcut.
4. At session start: re-verify toolchain, re-read status page and plan,
   recompute deadline slack. At session end: logs updated, previews refreshed,
   checkpoint message sent.

---

## 11. Communication with the author

1. **Short, concise, simple conclusions in chat.** Tables and bullets over
   prose; the detail lives in files.
2. Present author-owned decisions as options with a recommendation and a
   one-line consequence per option.
3. **Report your own errors openly** (silent no-op bugs, withdrawn claims,
   wrong earlier assumptions) with what was done about them.
4. Never surprise the author at submission time: everything in the package
   was shown or announced earlier.
5. Deliverables are presented (opened in the viewer) and their paths listed;
   scratch/intermediate files are not presented.

---

## 12. The response-to-reviewers document

### 12.1 Content
- Standalone LaTeX, **minimal, polite, professional**, not robotic; each
  answer tuned to its comment.
- Header block: manuscript number, title, journal, editor, authors, date.
- Short opening paragraph to the editor: thanks, what improved, and the two
  forms returned (clean + marked).
- **Opening policy paragraph (required):** keep it short — explicitly state that
  **all originally published numbers were kept untouched** (naming only exact
  exceptions if explicitly requested by the reviewers/editor, where new values were
  appended alongside the originals). Do **not** volunteer internal process details
  after this paragraph (see Appendix E — Minimal Disclosure Default).
- **Per-comment replies (minimal disclosure):** write only what the reviewer needs:
  acknowledgement, what the issue was, what changed (append-only where results apply),
  and where to find it (page/section/line). Do **not** volunteer internal tools, GPUs,
  failed runs, or what could not be reproduced unless the author explicitly chooses
  to disclose them.
- And the
  principle "where a claim was stronger than the evidence, we weakened the
  claim, not the evidence".
- **Index of all changes** (ref → one-line change → locations), breaking
  across pages (a list, not an unbreakable table).
- Per comment: **verbatim comment in a shaded box** → **Response** in black →
  **Changes in the manuscript** as a list with section/table/figure **and page
  numbers**.
- Strengths are quoted and thanked, and used (e.g. a praised comparison
  motivates the replication section).
- Numbering shifts (figures/tables) stated explicitly with the mapping.
- Closing: code/data availability URL, additive-release statement, one
  courteous sentence of hope for acceptance.

### 12.2 Locations are computed, never guessed
Page numbers come from a **page map** generated by searching the compiled
clean PDF for unique caption/heading strings. Re-generate the map after any
pagination change.

### 12.3 Design
- Minimal but structured and coloured, elegant pastel tones: comment boxes
  (pale blue-grey fill, muted frame), strengths box (pale green), answers
  black, **locations in a muted red/bold**, section headings in a steel blue,
  hairline rules. Compiles with 0 errors; modest length (≈1 page per 2–3
  comments).
- "Never say only *fixed*": every answer states what was done, where, and
  with what evidence; infeasible requests are answered with reasons and the
  closest feasible substitute.

---

## 13. Submission package and final gate

Deliverables: marked source, clean source, response letter source + PDF,
compiled PDFs of all, plus the internal documents (results file, plan, logs).
Before declaring done, run the Final Gate Checklist (Appendix A.4) and paste
its outcome into the change log. Only then present the files.

---

## 14. Known traps (generalised field lessons)

1. `/tmp`-installed toolchains vanish between sessions — reinstall and
   re-verify at session start; keep build stubs (e.g. CAS `thumbnails/`)
   inside the workspace.
2. Shell-escaping inside `python -c "..."` silently corrupts replacement
   strings (`\r` escapes) — use quoted heredocs for patch scripts and assert
   the result.
3. Multi-replacement patch scripts that abort mid-way apply **nothing** —
   that is safe, but the whole patch must then be re-run; verify afterwards.
4. PDF text extraction loses spaces at bold/italic boundaries and ligatures;
   never "fix" a typo on extraction evidence alone.
5. `grep "six baselines"` misses line-wrapped occurrences — search
   whitespace-insensitively when auditing phrases.
6. Reviewer counts, table counts and figure numbers in *your own notes* go
   stale after insertions — recompute from the compiled PDF, always.
7. A figure inserted early renumbers everything after it; LaTeX fixes
   `\ref`s but reviewers' letters do not — publish the mapping.
8. Under-powered comparisons are the norm at small test sets; compute the MDE
   before writing any comparative sentence.
9. Degenerate generations, parse-rate asymmetries and checkpoint policies hide
   in generative protocols — disclose them in the write-up, not just in logs.
10. An honest withdrawal of one bad claim buys more credibility than ten
    perfect-looking ones; editors and reviewers reward it.

---

## Appendix A — Master checklists

### A.1 Intake
- [ ] manuscript identified by content; pristine copy promoted, hashed
- [ ] decision letter, comments verbatim, rules files, code, logs collected + hashed
- [ ] reviewer roster verified with the author/editorial system
- [ ] comment inventory built (id, verbatim, action type, locations)
- [ ] code provenance table written (which code produced which number)
- [ ] deadline + slack recorded
- [ ] pristine source compiles; baseline warnings captured

### A.2 Per task (repeat for every plan point)
- [ ] exact source region read before editing
- [ ] edit applied with asserted, single-match replacement
- [ ] file proven changed (grep/diff)
- [ ] compiles with 0 errors
- [ ] affected region rendered and inspected
- [ ] machine checks re-run (numeric integrity, refs, overclaim scan)
- [ ] edit marked green; census updated
- [ ] log entry written (what/where/verification/outcome)

### A.3 Session end
- [ ] checkpoint message sent (done / verified / remaining / decisions needed)
- [ ] change log + status page updated; deadline slack recomputed
- [ ] previews refreshed; worktree contains no secrets

### A.4 Final gate
- [ ] marked + clean copies compile, 0 errors; texts identical; clean has 0 markup pixels
- [ ] all original tables numerically byte-identical to pristine
- [ ] every new number asserted against the verified run log
- [ ] 0 unresolved refs; 0 leftover artifacts; overclaim scan justified
- [ ] full compiled-PDF read-through done; fixes re-verified
- [ ] figures/tables rendered and approved by eye
- [ ] named references Crossref- + DOI-verified, style- and order-correct
- [ ] letter: verbatim comments, policy paragraph, index, per-comment locations with real page numbers, renumbering note, repo URL
- [ ] logs complete; deliverables presented; submission checklist handed to author

---

## Appendix B — Claim vocabulary

**Flag and justify/fix when describing own results:**
`significant(ly)`, `prove(s/n)`, `demonstrate(s) superiority`, `confirm(s)`,
`validates`, `outperforms` (unqualified), `superior`, `consistently`,
`robust`, `crucially`, `guarantee(s)`, `establish(es)`.

**Preferred replacements:**
`indicates`, `is consistent with`, `records a lower/higher X than`,
`in this experimental setting`, `among the tested settings`,
`directionally ahead`, `point estimate`, `we treat … as run-dependent`,
`we therefore do not claim …`, `better reasoning potential`.

**Mandatory companions for any comparative sentence:**
effect size or difference, variability or CI, and the power/MDE statement when
the test set is small.

---

## Appendix C — Markup skeleton (LaTeX)

```latex
% in preamble, after xcolor
\newif\ifrevcolor \revcolortrue          % \revcolorfalse => clean copy
\definecolor{revgreen}{RGB}{0,140,0}
\newcommand{\rev}[1]{\ifrevcolor\textcolor{revgreen}{#1}\else#1\fi}
\newcommand{\revcoloron}{\ifrevcolor\color{revgreen}\fi} % whole floats
```

Clean copy generation (quoted heredoc — never `python -c` with escapes):

```bash
python3 - <<'PY'
s=open('main.tex').read()
assert s.count('\\revcolortrue')==1
open('main_clean.tex','w').write(s.replace('\\revcolortrue','\\revcolorfalse',1))
PY
```

Clean-copy proof: identical extracted text; sampled green-pixel fraction
`0.0000` in clean vs `>0` in marked; both compile with 0 errors.

---

*End of rules. When in doubt: reality wins, claims match evidence, edits stay
minimal and marked, checks must be able to fail, and the author is told the
truth in short sentences.*

### Option B — Lightweight Inline Macro (`green!50!black` + `revblock`)

```latex
\DeclareRobustCommand{\rev}[1]{\textcolor{green!50!black}{#1}}
\newenvironment{revblock}{\begingroup\color{green!50!black}}{\endgroup}

% Protect PDF bookmarks when \rev appears inside a title or section heading:
\texorpdfstring{\rev{Changed Title Text}}{Changed Title Text}
```

---

## Appendix D — MCQ Confirmation Templates (Author Decision Gates)

### D.1 Scope decision

```text
What scope should the revised write-up take?
A. Recommended: narrow to the supported claim.
B. Keep original broad claim.
C. Hybrid wording.
```

### D.2 Results handling

```text
How should new results be added?
A. Recommended: replace old tables if allowed.
B. Append new tables after old results.
C. Wait for cleanup before editing.
```

### D.3 Functional metrics

```text
How should zero/failed functional metrics be handled?
A. Recommended: limitation/appendix and response letter.
B. Main table.
C. Response letter only.
```

### D.4 Larger dataset request

```text
No larger dataset is available. How should we answer?
A. Recommended: explicit scope limitation + future work.
B. Future work only.
C. Avoid discussion.
```

### D.5 Leakage or data-audit warning

```text
A leakage audit found near-overlaps. What do we do?
A. Recommended: list examples and disclose/correct wording.
B. Ignore.
C. Rerun split/results.
```

### D.6 Edit marking

```text
How should changes be marked?
A. Recommended: all substantive changes in green.
B. Prose only in green.
C. No colors.
```

---

---

## Appendix E — Minimal Disclosure Policy & Response-Letter Content Rules

How much internal detail reaches the reviewer is **not** a technical judgement.
It is the author's call, and it must be asked, not assumed.

### E.1 Default to minimal

A response letter is not a confession. The reviewer needs:

1. acknowledgement of the point,
2. what was wrong, stated plainly and briefly,
3. what was changed,
4. where to find it.

They do not need: which tools were used, what infrastructure was available, who ran
what, what could not be accessed, how long it took, or what else was discovered.

### E.2 Things to keep out unless the author asks otherwise

```text
tool and platform names
statements about code, data, or checkpoint availability
statements that something could not be re-run or re-verified
new metric values from a rebuild that the write-up does not report
offers to withdraw, remove, or narrow a contribution
speculation about causes that were not confirmed
apologies beyond one, and self-criticism beyond the facts
```

### E.3 Do not volunteer a menu of retreat options

Offering the editor a choice such as "remove the analysis, or confine the contribution"
invites the more damaging option. State the correction; offer to follow further
guidance; stop.

### E.4 Honesty and minimalism are compatible

Say nothing false. Say nothing unnecessary. "We identified an error in the rendering
of the attention maps ... the rendering step has been corrected ... the figures have
been regenerated" is entirely true and discloses no operational detail.

### E.5 Purge disclosure everywhere, not just where it was written

Hedging language propagates. After a disclosure policy change, sweep the **whole**
manuscript: caveat sentences had also been placed in the results section and the
limitations section, and both survived the first pass. Grep the forbidden vocabulary
across both documents and read every hit.

---

### Additional Response-Letter Content Rules

Extends Section 13.

#### E.991 Quote the comment verbatim

Reproduce each comment in full before answering it. It proves nothing was
paraphrased away, and it lets the reviewer read the letter without their own file.

#### E.992 Always give the location, with specificity

Every answer ends with where to look. Section number, table number, figure number,
or "Abstract, first sentence". A "Change in manuscript" line with no location is not
an answer. If a change spans several places, list them all.

#### E.993 Name the defect concretely, in one or two sentences

"An error in the visualisation" is not an answer. "The values were written as a single
row and stretched across the image width instead of being arranged on the NxN grid"
is. Concreteness demonstrates a real diagnosis without exposing operations.

#### E.994 State plainly which reported values did not change

When correcting anything numerical or graphical, say explicitly what was **not**
affected. It closes the reviewer's natural follow-up question before it is asked.

#### E.995 Arithmetic beats assertion

Where a reviewer found a numerical inconsistency, prove the resolution with arithmetic
they can check themselves — an impossible subset, a partition that reproduces the
published totals exactly, a public dataset's known distribution. This needs no
internal access and is verifiable from the write-up alone.

#### E.996 Offering more than was asked is good, if it is cheap and relevant

Adding extra examples of a corrected figure demonstrates the fix generalises beyond
the cases the reviewer saw. Announce it in one sentence in the relevant answer and in
the change line. Do not let it grow into unrequested scope.

#### E.997 Keep answers short

Two to four short paragraphs per comment. If an answer exceeds that, it is usually
carrying internal reasoning that belongs in the working notes.

---

---

## Appendix F — Figures Are Evidence — Pixel-Level Audit

A reviewer complaint about a figure is a **measurable claim**. Do not answer it from prose.
Extract the image and quantify it.

### F.1 The one-axis test

For any heat map, saliency map, attention map, or overlay, fit a one-axis-only model
and report the variance explained:

```python
def axis_r2(h):
    h = np.asarray(h, float); v = h.var()
    if v < 1e-10:
        return 1.0, 1.0, True                      # constant / dead
    col = 1 - ((h - h.mean(0)[None, :]) ** 2).mean() / v
    row = 1 - ((h - h.mean(1)[:, None]) ** 2).mean() / v
    return col, row, False
```

Interpretation table — memorise this:

| x-only R² | y-only R² | meaning |
|---|---|---|
| ~1.00 | ~0.00 | vertical banding: the map varies along x only |
| ~0.00 | ~1.00 | horizontal banding |
| **~1.00** | **~1.00** | **degenerate/blank map — NOT banding** |
| < 0.6 | < 0.6 | healthy two-dimensional structure |

**Never conflate the third row with the first.** A guard that only tests one axis will
report "banding" on an all-zero image and send you chasing the wrong bug.

### F.2 Crop borders before measuring

White margins, titles, and figure padding dilute the statistic and can hide a
defect entirely. A figure measured at `x-only R² = 0.81` looked acceptable; cropping
30 px off each edge revealed the true value of **1.000**. Always measure the interior.

### F.3 Isolate the overlay from the underlay

For a colour map composited on a greyscale image, the greyscale carries anatomy and
the colour carries the signal. Separate them before measuring:

```python
overlay = rgb[:, :, 0] - rgb[:, :, 2]   # R-B isolates a jet/turbo overlay well
```

Test R-G, G-B, and R-B and use whichever is most sensitive for the colormap in use.

### F.4 Recover the native resolution

The periodicity of the artefact tells you what the underlying tensor was:

- resample the 1-D profile to N samples for a range of N, reconstruct, and take the
  N that minimises reconstruction error;
- compare that N against the architecture's natural grid
  (e.g. a 224/16 ViT gives 14x14 = 196 patch tokens);
- an exact match is proof of the reshape that was actually used.

This is how a rendering bug is proven from a published PNG with no code present.

### F.5 Check every panel and every figure, not one

A figure block can contain more than one image. Enumerate images **in document order**
and test each. In this session three superseded images survived the first fix because
each figure block held two pictures and only the second of each pair was replaced.

```python
for i, c in enumerate(doc.element.body):
    if 'blip' in c.xml:
        ids = re.findall(r'r:embed="(rId\d+)"', c.xml)
        print(i, [rels[x] for x in ids])     # expect ONE per figure block
```

---

---

## Appendix G — Rebuilding a Lost Pipeline (Field Lessons)

Reviewer asks for something the original code can no longer produce. The code, the
checkpoints, and the environment are gone. Part I says write a blocker note. That is
the fallback, not the first move.

### G.1 Establish feasibility before choosing disclosure

Ask, in order:

1. Is the dataset public? (most benchmark datasets are)
2. Is the model standard? (a named backbone from `timm`/HuggingFace usually is)
3. **Does the manuscript itself specify the recipe?** Sections on experimental setup
   normally give optimiser, learning rate, schedule, epochs, batch size, class weights,
   augmentation, and splits.
4. Can the author execute a notebook anywhere (Kaggle, Colab, a lab machine)?

If 1-4 are yes, **you do not need the original code. You need code that does what the
write-up says was done.** Rebuilding is usually hours, not weeks, and converts the weakest
answer in the letter into the strongest.

### G.2 Ask the author before choosing the route

This is a Section 7 confirmation gate. Offer, with a recommendation:

```text
A. Recommended: regenerate the artefact from the write-up's own described recipe.
B. Disclose the limitation honestly and change nothing.
C. Remove the affected figure/section.
```

Warn explicitly when option C guts the write-up's title or headline contribution — that is
usually a rejection route, not a revision route.

### G.3 Reconstruct from the manuscript, and cite where each setting came from

Put the provenance in the code so the author can check it:

```python
CFG = dict(
    batch_size = 32,     # Sec 5.1
    epochs     = 30,     # Sec 5.1
    lr         = 1e-4,   # Sec 5.1, Adam
    w_minority = 2.88,   # Sec 5.1, class-weighted loss
)
```

If a needed setting is genuinely absent from the write-up, that is a finding: note it,
choose a documented default, and tell the author which knob you invented.

### G.4 A regenerated artefact is not a new result

Regenerating a *figure* does not license changing *numbers*. Keep them separate:

- the figure is a rendering of the model's behaviour → replaceable;
- the reported metric came from the original run → **not** replaceable without an
  explicit author decision (Section 1.3, Section 7).

A rebuilt run will not reproduce the original metric exactly — different seed,
different split, different library versions. Expect a gap and decide the disclosure
policy with the author **before** writing any sentence about it.

---

---

## Appendix H — Automated Term Scans, Scope Lock, Incomplete Records & Session-End Additions

### H.1 Automated Term Scans Produce False Positives

Forbidden-term scans are valuable and noisy. Every hit must be printed with context
before it is believed.

Real false positives from this session:

| pattern | matched inside |
|---|---|
| `code` | Uni**code** |
| `script` | manu**script**, de**script**ion |
| `retrain` | p**retrain**ed |
| `confine` | **confine**d to the per-class breakdown |
| `\b\d{2,4}\b` | "2,312" → "312" |

Rules:

- print ±80 characters of context for every hit;
- prefer word boundaries and full literal phrases over short substrings;
- mask known-safe containers before scanning (`text.replace("manuscript","")`);
- **scan tables too** — `python-docx` `paragraphs` does not include table cells, and a
  summary row was nearly missed because of it.

---

### H.2 Scope Lock

When the author says "only what the reviewers asked", that is a hard constraint on
the manuscript, and it is easy to violate accidentally.

#### H.21 Record author-found defects, do not fix them

An independent audit will find real problems no reviewer raised — impossible metric
values, mislabelled related-work rows, unit errors, missing captions, duplicated
captions, internally inconsistent figures. Under a scope lock these stay **in the
manuscript** and go **in the working notes**.

Keep the list explicit and re-assert its absence in the final audit:

```text
[ ] none of the author-found defects were silently corrected
```

#### H.22 Distinguish a measurement from a transcription

Measurements are untouchable. A demonstrable transcription error — a subset larger
than its parent set — may be corrected, because it is a typo about data rather than a
change to data. Get this distinction confirmed by the author once, then apply it
consistently.

#### H.23 State residual risk honestly to the author

If a scope lock leaves part of a reviewer's request unaddressed, tell the author which
comment is likely to come back, and why. That is the author's decision to accept.

---

### H.3 Incomplete Reviewer Records

Reviewer numbering reveals what is missing. If a letter contains comments #3, #4, #12,
#13, then #1, #2, #5-#11 exist and were not supplied.

- Count and state coverage explicitly: "N of approximately M comments are answerable
  from the material provided."
- Ask the author for the missing round; do not silently answer only what you can see.
- If it cannot be produced, include one courteous sentence noting those points were
  addressed in the previous revision and inviting the reviewer to flag anything
  outstanding.
- If a previous round's letter was never sent at all, apologise once, briefly, in the
  opening — and never again.

---

### H.4 Session-End Additions

Extends Section 20. Before declaring a Word/figure-based revision complete:

```text
[ ] every reviewer comment quoted verbatim and answered
[ ] every answer carries an explicit manuscript location
[ ] every "we did X" sentence in the letter verified against what ran
[ ] every "Change in manuscript" line verified against the manuscript
[ ] every replaced figure re-measured INSIDE the final container
[ ] no superseded figure survives anywhere in the document
[ ] media parts and relationships consistent; no orphans; file opens
[ ] tables byte-identical to the original unless a change was requested
[ ] every reported value in the original still present and unchanged
[ ] forbidden-term scan run over BOTH documents, every hit read in context
[ ] author-found, out-of-scope defects still present and still logged
[ ] backups exist for every structural edit, and their paths were stated
[ ] outstanding author-side items listed explicitly
    (author names, affiliations, highlight/track-changes decision,
     supplementary files, journal upload checklist)
```

Close by telling the author, in plain language: what changed, what the letter says,
which files to submit, and what remains for them to do. Not a file dump — a summary
they can act on.
