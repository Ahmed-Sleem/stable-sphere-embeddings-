## PART P0 — INTAKE AND SETUP

**Goal:** know exactly what you have, what is missing, and what the author wants.

**Steps**

1. Create the folder `paper_work/` and the control files (C.2).
2. Make `00_INPUT_INVENTORY.md`: a table of every file/text block received: `name | what it is | size/lines | complete? | which phase uses it`. Expected items: results (tables/logs/JSON/CSV), code/config (optional but valuable), research plan, background references, draft notes/vision, repository URL, target venue/template, author names, this playbook, and any style/rules files.
3. Ask the author **once** (single message, all questions together):
   - Target venue and template (default: **IEEE two-column**, `IEEEtran`).
   - Variant: **technical** (default: philosophy woven in short links; selective related work; ~10 pages) or **general** (a dedicated roots section; fuller related work).
   - Author names, affiliations, emails; repository URL (appears as a reference if given).
   - Target length and reference count wishes.
   - Anything the author wants emphasized or hidden (scope, what is "future work").
4. Read the **headers/first lines** of every file to confirm it is what the inventory says. Do not deep-read yet.
5. Register missing items in `GAPS.md`.

**GATE P0**
- Inventory complete; venue/variant/authors known or in `GAPS.md`.
- Raw results exist. If not: STOP.
- `STATE.md` filled with the next action = "P1 chunk plan".

---

## PART P1 — READ THE RESULTS, CHUNK BY CHUNK → `01_RESULTS_MAP.md`

**Goal:** a faithful, complete, pointer-rich digest of **all** the raw results. Nothing is selected or dropped yet. Selection happens in P3.

### P1.1 Make the chunk plan first

For each raw file, add a row to the coverage ledger (in `STATE.md` and the top of `01_RESULTS_MAP.md`):
`file | total lines/size | chunking rule | chunks planned | chunks done`.

Chunk rules (use the first that applies):
- **Table/CSV:** about 150 rows per chunk; repeat the header in your notes; never split a row.
- **JSON:** by top-level key, then by array blocks (about 150 lines each). Never split an object in the middle.
- **Logs/console output:** about 250 lines per chunk; split at run boundaries when visible.
- **Markdown/text reports:** by heading; if a section is longer than about 12,000 characters, split at a paragraph boundary.
- **Code/config:** by file; read only for settings (hyperparameters, splits, seeds, metric definitions, baselines).

If the raw material is small (under about 8,000 characters), one chunk is fine, but still follow the loop.

### P1.2 For each chunk (loop R-D-C-X-L from C.1)

**Do:** read the chunk fully. Then write into `01_RESULTS_MAP.md` a block:

```
### CHUNK <file>:<line range>   (chunk k of n)
What this chunk is: (one sentence: e.g., "per-seed test accuracy for method X on dataset Y")
Setup facts seen: dataset, split, seeds, metric definition, units, hardware, hyperparameters (only if shown here)
Observations:
- OBS-001 | <exact value(s), copied exactly> | what it measures | method | dataset | seed/run | pointer: file:line
- OBS-002 | ...
Aggregates already present in the file (if any): (copy exactly, with pointer)
Oddities: (zeros, NaN, missing seeds, outliers, duplicated runs, different settings, anything surprising)
Possible claim seeds: (plain phrases; NOT claims yet)
```

Rules:
1. **Copy numbers exactly**, including decimals and units. Never round in this phase.
2. **Record everything**, including bad, negative, flat, and surprising results. You are not judging yet.
3. Every `OBS` has a pointer (file and line/key). No pointer, no OBS.
4. Do not compute anything except to note a count of rows/seeds.
5. If a table is huge, record it as a **table block**: header, row count, and pointer, plus the rows that matter later (all rows for the proposed method and each baseline's summary rows). If you compress, say how (e.g., "per-seed rows 1–5 compressed to mean/SD **as printed in the file**").

**Check:** re-open the chunk and verify **5 random OBS** values against the raw lines. Log the 5 results. Any mismatch → re-verify the entire chunk.

### P1.3 After the last chunk

1. **Coverage check:** every ledger row shows `chunks done = chunks planned`. If a file was only partially read, say so in `GAPS.md`.
2. **Contradiction hunt.** Compare across chunks/files: seeds count, split sizes, metric definitions, the same run reported twice, plan vs results vs code. List each in `GAPS.md` with both values and both pointers. Never choose silently.
3. **Setup summary** at the top of the map: datasets, splits, seeds, metrics (with definitions), hardware, hyperparameters, baselines (and whether author-run or copied).
4. **Inventory of result families**: e.g., main comparison, ablations, sensitivity, cost/efficiency, robustness, qualitative. For each: which OBS range.

**GATE P1**
- 100% coverage of raw files (or declared gaps).
- Every OBS has a pointer; random re-checks passed.
- Contradictions listed; any that affect a headline number are **resolved by the author** before P2.
- `STATE.md` updated.

---

## PART P2 — CREATE THE CLAIMS → `02_CLAIMS.md`

**Goal:** a complete list of the claims the write-up can make, each at the **right strength**: not above the evidence (overclaiming), not below it (underclaiming). Written in careful scientific language.

### P2.1 Read

Open `01_RESULTS_MAP.md` **chunk by chunk** (the same chunk discipline: at most one result family at a time). Open raw results only to verify a single item.

### P2.2 Claim types (cover all that the evidence allows)

| Type | Meaning | Example scope words |
|---|---|---|
| Mechanism | The component does what it was designed to do | "in our setting", "under this protocol" |
| Performance | Task quality vs baselines | name the baselines and metric |
| Ablation / necessity | Removing a part changes the result | "in the tested configuration" |
| Efficiency / cost | Time, memory, parameters, FLOPs on stated hardware | name the hardware |
| Robustness / generalization | Only if tested on shifted data/more datasets | name what was varied |
| Sensitivity | How hyperparameters affect results | name the range |
| Negative / limiting | Where it fails or gains nothing | state plainly |

**Claim layers rule:** never jump from "the mechanism works" to "the method is better on the task" to "the method is ready for use". These are separate claims with separate evidence. A proxy metric (loss, perplexity, accuracy on a proxy) does not prove the real task quality.

### P2.3 Strength ladder (every claim gets exactly one level)

| Level | Name | Allowed when | Typical wording |
|---|---|---|---|
| L1 | Observation | Any result | "reached", "was", "measured", "we observe that" |
| L2 | Consistent-with | Single run, or small/noisy gap, or one dataset | "is consistent with", "tends to", "in this setting" |
| L3 | Suggests | ≥3 seeds, mean±SD reported, gap clearly larger than the spread; one dataset | "suggests", "indicates", "points to", "appears to", "an early sign of" |
| L4 | Supports | L3 plus a controlled comparison (ablation/matched baseline) **or** ≥2 datasets/settings in the same direction | "supports", "provides evidence that", "the results show that removing X reduces Y by Z" |
| L5 | Establishes | L4 plus a valid statistical test (named, run, and reported in the files) plus replication across datasets/settings | "demonstrates", "establishes" (rare; most papers have none) |

Decision rules (apply in order):
1. Count seeds, datasets, baselines, and whether a controlled ablation/test exists **in the evidence**. Not what the author intended.
2. Take the **highest level whose "allowed when" is fully met**. That is the **maximum**.
3. **Under-claim check:** if your wording is two levels below the maximum, upgrade it, unless a reason is written in the card (for example, a known caveat).
4. **Over-claim check:** if your wording needs something the evidence lacks (a test, more seeds, another dataset), downgrade it or add the missing scope.
5. Do not use the word "significant" unless a statistical test was run; name the test and quote its value from the files. With 3 seeds say plainly that power is low. Never invent p-values or effect sizes.

### P2.4 Scientific vocabulary (use these on purpose)

| Intention | Use | Rules |
|---|---|---|
| Necessity (from ablation) | "must be present", "is required for … in our configuration", "cannot be removed without …" | Only with an ablation showing a clear drop; always add the scope "in the tested setting". |
| Reasoned design | "we expect", "one reason is", "this suggests that" | Interpretation, never stated as fact unless tested. |
| Early-stage / first evidence | "the start of", "an early indication", "a first step toward", "a promising first result" | Use for L2–L3 claims; say what is still missing. |
| Importance of a step | "an important step", "a central step in the pipeline" | Only about the role of the step **inside the method** (supported by an ablation or cost share). Never about importance to the whole field. |
| Strength | "clearly" only for L4+; "consistently" only if the direction held in all runs; "substantially" only with a stated number | Always follow with the number. |
| Hedge | "may", "can", "appears", "tends" | Do not stack hedges ("may possibly suggest") — one hedge per claim. |

**Banned unless a test supports them:** significant, proves, guarantees, always, never, perfect, optimal, outperforms (without naming what and by how much), generalizes, robust, scalable, real-time, state-of-the-art, first, novel (as decoration), groundbreaking, pivotal.

### P2.5 Claim card (copy this template for every claim)

```
### C-<nn>   Type: <mechanism|performance|ablation|cost|robustness|sensitivity|negative>
Statement (the exact sentence-level claim, with scope): ...
Level: L1..L5   Maximum allowed by evidence: L__   Under/over-claim check: PASS/FIX
Evidence: OBS-___, OBS-___  (later replaced by N-IDs in P3)
Seeds / datasets / baselines behind it: ...
Scope limits (what it does NOT say): ...
Allowed verbs: ...        Forbidden verbs: ...
Why it matters to the write-up (which section will use it): ...
Reviewer risk (what a skeptical reviewer will ask): ...
Needed in the write-up? must-have | supporting | optional
```

### P2.6 Procedure

1. For each result family, draft claims from the "possible claim seeds" and from the data.
2. Fill a card for each. Compute nothing new here: if a claim needs an average or a difference, put it as "needs D-derived value" and compute it in P3/P4.
3. Write **the headline set**: the 3 to 6 claims that carry the write-up. Order them by importance. the write-up's title, abstract, and contributions will come from these.
4. Write **limiting claims** (negative results, narrow scope). These are not optional: they feed the Limitations section and protect credibility.
5. **Whole-set review:** read all claims together. Look for duplicates, contradictions, and claims that depend on each other (a performance claim cannot be stronger than the mechanism claim under it).

**GATE P2**
- Every card has level, maximum, evidence IDs, scope limits, forbidden verbs.
- No card is L5 without a named test in the files.
- Headline set (3–6) chosen; limiting claims present.
- No claim contradicts another.

---

## PART P3 — THE EVIDENCE BOOK (CURATION) → `03_EVIDENCE_BOOK.md`

**Goal:** a ONE-file, organized, shortened version of the results containing **exactly what the write-up needs**: each claim, its raw numbers, its aggregates, and its context. After P3 you never open the raw results again except to spot-check.

### P3.1 The curation principle (read carefully; this is the exact line)

Shortening and selecting results is a normal part of writing a write-up. A write-up reports the results that matter for its question, not every log line. In this playbook, curation is **allowed and expected**. It stays legitimate under these rules.

**You MAY drop (write each drop in the Drop Register, P3.4):**
- duplicate or re-printed results;
- runs that crashed, were debugging runs, or used a setup that was later replaced by the final protocol (state the reason);
- exploratory settings that are not part of the final protocol;
- metrics, columns, or datasets that no claim in `02_CLAIMS.md` uses and that add no needed context;
- per-item/per-sample logs (keep summaries);
- baselines' extra variants that add nothing (keep the strongest and the most standard ones);
- anything the author tells you to leave out, when the write-up's claims stay true without it.

**You MUST NOT:**
1. **Change, round before aggregating, or invent any number.** Numbers are copied exactly. Aggregates are computed from the **full set of runs of the final protocol** (all seeds), never from a chosen subset of seeds.
2. **Drop a run of the final protocol because it was worse.** (Seed picking.) If runs belong to the same protocol, they all stay in every aggregate.
3. **Drop a result that makes a retained claim misleading.** Apply the **misleading test** to every drop: "If a careful reader saw this dropped item next to the retained claim, would the reader feel the claim was unfair or false?" If yes: keep the item, or narrow the claim to what stays true.
4. Drop a baseline that is strictly stronger than the proposed method on the headline metric while the write-up claims superiority. Either keep it, or narrow the claim (for example, "among methods of comparable cost").
5. Drop the information a reader needs to judge the claim: seeds, splits, dataset sizes, metric definition, hardware, hyperparameters.

Why this line: it keeps the write-up strong *and* defensible. Reviewers who receive code or ask for more results will find hidden contradictions, and a narrowed claim costs far less than a retracted one.

### P3.2 Structure of the Evidence Book (use these exact headings)

```
# EVIDENCE BOOK
## 0. Index (list of all claims C-ID → section in this book; list of table/figure sources)
## 1. Experimental context (datasets, splits with sizes, seeds, metrics with definitions, hardware, training config, baselines and whether author-run or reported)
## 2. Claim blocks (one per claim, in headline-first order)
## 3. Baseline and comparison tables (full numbers needed for the main tables)
## 4. Ablations and sensitivity blocks
## 5. Cost / efficiency block
## 6. Limiting and negative results that are KEPT (feed the Limitations section)
## 7. Number Index (every number the write-up may use, with N-ID)
## 8. Drop Register (what was dropped and why; for the author, never for the write-up)
```

**Claim block format (Section 2):**

```
### C-03 (L3, performance)   Statement: ...
Evidence table (raw, exact copies):
| run/seed | metric | value | pointer (file:line) |
Aggregates (arithmetic shown): mean = (a+b+c)/3 = 0.8123 ; SD (sample) = 0.0041 ; n = 3
Comparison: vs baseline B: difference = 0.8123 − 0.7950 = +0.0173 (abs.), +2.18% (rel.)
Context needed in the write-up: dataset, split, seeds, metric definition
Allowed wording (copy from card): ...
Not allowed: ...
Number IDs used: N-011 … N-018
```

### P3.3 Number Index (Section 7)

One row per number the write-up may use: `N-ID | value (exact) | what it measures | method | dataset/split | seeds/n | source (OBS or computation D) | rounding rule`. Rounding rule: pick one for the whole write-up (for example, 2 decimals for percentages, 3 decimals for scores, SD with the same decimals as the mean) and apply it everywhere. Keep unrounded values in the index; round only when writing the write-up.

### P3.4 Drop Register (Section 8)

`Dropped item | where it was (pointer) | reason | misleading test result (PASS) | author may want it? (yes/no)`. This register protects the author: they can reverse any drop.

### P3.5 Procedure (chunked)

1. Build the **empty skeleton** with all headings.
2. Fill Section 1 from the setup summary in `01_RESULTS_MAP.md`.
3. Fill claim blocks **one claim at a time** (headline claims first). Pull exact values by OBS pointers; recompute aggregates and show the arithmetic. Use a script (Python) for sums/means/SD if tools exist; otherwise compute by hand twice.
4. Fill Sections 3–6 in the same way, chunk by chunk.
5. Build the Number Index last, from what is actually in the book.
6. Fill the Drop Register from your decisions.

**Check:**
- **Recompute** 10 random aggregates from raw values. Log.
- Re-open the raw file for 10 random raw numbers. Log. Any mismatch → verify the whole block.
- **Misleading test** on every drop.
- **Coverage:** every claim in `02_CLAIMS.md` marked "must-have" or "supporting" has a block; every `N-ID` used in a block is in the Number Index.

**GATE P3**
- All claims have blocks; every number has a pointer to raw data (OBS) or a recorded computation.
- Drop Register complete; misleading test PASS on all drops.
- Sections 1–8 all present. The Evidence Book is readable on its own.
- Show the author a 10-line summary of what was dropped (optional but recommended when drops are large).

---

