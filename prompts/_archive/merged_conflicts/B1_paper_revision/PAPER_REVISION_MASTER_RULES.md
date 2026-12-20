# write-up Revision Master Rules — v1 (2026-09-14)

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
2. **The single exception:** if a reviewer or the editor *explicitly* asks to
   fix a published number, one value may be corrected, or the two values may
   be relabelled as two runs — whichever the author chooses. Before applying
   it, run a **cascade check**: changing that number must not contradict any
   other reviewer statement or any other table; if it does, say so and prefer
   the explanation route.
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

1. **All changes render in green** (or the colour the author chooses) through
   a single macro with a global switch, e.g.
   `\newif\ifrevcolor \revcolortrue` + `\newcommand{\rev}[1]{...}` and a
   `\revcoloron` companion for whole floats (tables/figures).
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
- **Policy paragraph:** what was *not* changed and why (published numbers
  untouched), naming the exact exceptions the reviewers requested; and the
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
