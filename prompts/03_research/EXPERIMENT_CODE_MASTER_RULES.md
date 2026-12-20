# EXPERIMENT CODE MASTER RULES (v2 — merged with `code generation template.txt`)

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

**Scope:** Governs ALL experiment/runnable code the assistant produces for the user —
write-up revisions, new papers, ablation campaigns, benchmarks, or any similar work.
Default execution platform: **Kaggle Notebooks** (user copy-pastes and runs).
Send this file at the start of any task that involves experiment code; it is self-contained.
Companion file for write-up-revision workflow in general: `PAPER_REVISION_MASTER_RULES.md`.

============================================================
## 1. DELIVERY FORMAT — ONE CELL, ONE SHOT
============================================================
1.1 **All code in ONE cell.** The deliverable is a single self-contained script that the user
    pastes into ONE Kaggle notebook cell and runs directly. No multi-file projects, no imports
    of user-side modules, no "run this first, then that".
1.2 **All experiments at once.** Every needed experiment goes into that one cell as a single
    job queue. NEVER deliver "Script 1, Script 2, Script 3…" separately — the user explicitly
    rejected that workflow. If new experiments are added later, deliver a NEW complete one-cell
    file that includes everything (old cached results must remain compatible/skippable).
1.3 **Config block at the top.** All user-tunable knobs (seeds, time budget, enabled
    experiments/phases, dataset choices, sizes) as clearly named constants at the very top,
    each with a one-line comment. The user must be able to trim or reorder work without
    reading the whole file.
1.4 **Self-contained dependencies.** The cell installs its own missing pip packages quietly
    (try-import → install), works with Kaggle's preinstalled stack, and must not require
    manual setup steps beyond: attach datasets (if any) / accelerator / internet toggle.
1.5 **Colab/Jupyter magics (`!pip`, `%cd`) are forbidden** in delivered code — use
    `subprocess`-based installs so the file is valid plain Python.

============================================================
## 2. PLATFORM AWARENESS — RESEARCH KAGGLE FIRST, EVERY TIME
============================================================
2.1 **Before building any Kaggle code, web-search current Kaggle facts** — do NOT rely on
    memory. Verify: available accelerators + VRAM, weekly GPU/TPU quota, per-session runtime
    cap, disk quota, internet policy, dataset-download mechanisms (Kaggle Datasets attach,
    `kaggle datasets download` CLI availability inside notebooks), and preinstalled packages.
2.2 Baseline values last verified 2026-09-15 (re-verify each task):
    - GPUs: 1× P100 (16 GB) or 2× T4 (16 GB each); ~30 GPU-hours/week quota; TPU ~20 h/week.
    - Session cap: ~12 h per notebook run (TPU ~9 h). Interactive sessions die on browser/
      idle issues — design for that (see §3, §4).
    - Disk: ~20 GB persistent-ish per session; `/kaggle/working` is the writable dir.
    - Internet: toggleable ON; HuggingFace/zenodo/openslr/pip downloads work when ON.
    - `kaggle` CLI is pre-authenticated inside Kaggle notebooks → primary dataset route.
2.3 **Design to the platform's real limits**: total campaign time vs weekly quota, per-run
    budget vs session cap, dataset sizes vs disk, model sizes vs VRAM. State these estimates
    explicitly in the handoff message (§8).
2.4 If the platform changes (Colab, local GPU, cloud), adapt the same rules; the run-budget +
    resume + print-everything contract (§3–§5) is platform-independent.

============================================================
## 3. TIME BUDGET — 1–3 H PER RUN, HARD STOP, NEVER OVERRUN
============================================================
3.1 **Target run time: between 1 and 3 hours** (default hard budget ≈ 100 minutes; user may
    raise it toward 3 h). The cell must never plan to exceed the platform session cap.
3.2 **Budget checked between jobs.** The queue is composed of small independent jobs
    (granularity ≈ 1–30 min each). Before starting each job, check elapsed time; if the
    budget is exceeded → print a clear `[BUDGET]` stop message and exit cleanly AFTER
    printing all results so far (§5). One job may overshoot the budget by at most its own
    length — size jobs accordingly (split multi-hour trainings into per-epoch jobs with
    checkpointed model state).
3.3 **Honest ETA printing.** Each completed job prints: time taken, jobs done/total, cache
    count, and estimated remaining time for the whole queue.
3.4 If the full campaign needs more than the weekly quota or too many runs, say so upfront
    (§8) and provide trim knobs (fewer seeds, drop optional phases, smaller data) — but the
    default deliverable includes EVERYTHING requested.

============================================================
## 4. CUMULATIVE CACHE + RESUME — STOP AND CONTINUE ANY NUMBER OF TIMES
============================================================
4.1 **Every completed job is checkpointed immediately** to a JSON cache file
    (e.g. `./<cache_dir>/checkpoint.json`, atomic write via tmp+rename). Cache key = stable
    job id encoding phase/config/seed.
4.2 **Re-running the same cell resumes**: on start, load cache → skip finished jobs →
    continue with pending ones. Works any number of times, across browser closes, within
    session limits. Cached results are never recomputed, never overwritten.
4.3 **Determinism across resume**: each job seeds ALL RNGs (python/numpy/torch/cuda) from
    (seed, job-index) at job start — a resumed run must be numerically identical to a
    continuous run. Datasets with generated/split randomness use FIXED data seeds so every
    job sees identical data (unless seed-varying data is the experiment's point).
4.4 The cache file is a **resume aid only, never the record** (§5). If the cache is lost
    (new session), nothing is lost scientifically — all results were printed — but
    computation restarts; warn the user about this in the handoff.
4.5 Long trainings that must span runs: save model/optimizer state inside the cache dir
    between per-epoch jobs; load-if-exists at job start; print whether state was loaded.
4.6 Corrupt/unreadable cache → print warning, start fresh, never crash.

============================================================
## 5. RESULTS — 100% PRINTED, NUMERICAL + TEXT, NO PLOTS, NO FILE DEPENDENCE
============================================================
5.1 **Every result is printed to console. The printout is the deliverable.** The user copies
    the console output back; no downloading files should ever be necessary. **Do NOT save
    experiment results into result files unless the user explicitly asks.** Files may exist
    ONLY for resume caching/checkpointing (§4).
5.2 **Nothing may be missing.** Every run prints the COMPLETE record of all jobs finished so
    far (including jobs from previous runs), even if this run finished zero new jobs:
    - Per job, at completion: one `RESULT_JSON {…}` line — flat, machine-readable, with job
      id, phase, config, seed, ALL metrics, timings, params, device, and any status
      (ERROR/SKIPPED with reason + traceback tail).
    - At the end of every run, numbered sections:
      1. `CACHE_JSON_BEGIN … CACHE_JSON_END` — the entire cache as JSON (100% of jobs).
      2..k. Per-phase human-readable aggregate tables: per-seed values, mean ± SD, 95% CI,
      paired-test p-values, confusion matrices as numbers, decode samples as text, flags
      comparing against previously published values (within-range / OUTSIDE-range).
      k+1. `AGG_JSON_BEGIN … AGG_JSON_END` — machine-readable copy of all aggregates.
      k+2. RUN STATUS: finished/total per phase, errors, skips, budget state, and either
      "RE-RUN THIS CELL to continue" or "ALL JOBS COMPLETE".
5.3 **Numerical + text only. NO plots anywhere.** No matplotlib figures, no images, no PDFs
    generated by the cell. The user wants the flexibility to build any plots later from the
    printed numbers. Raw per-seed/per-run values must therefore ALL be printed (never only
    means), with enough metadata (axis-relevant configs, durations, splits) to reconstruct
    any figure.
5.4 Full precision: floats printed with enough digits (JSON default repr is fine); never
    round away information in the JSON blocks. Human tables may round for readability.
5.5 Print volume is acceptable (thousands of lines). Prefer structured verbosity over
    brevity — a "summary-only" printout is a violation.
5.6 **No author-directed meta-commentary in stdout.** Print clean technical metrics, logs,
    and debug data only — never editorial/promotional lines like "now ready for Q1 write-up".

============================================================
## 6. FIDELITY TO EXISTING/PUBLISHED CODE + EXPERIMENT DESIGN
============================================================
6.1 **Published/original code is embedded VERBATIM** (byte-identical) — e.g. extracted from
    the authors' notebooks. Verify byte-identity programmatically after assembly. If several
    original sources define same-named classes, execute each in an isolated namespace
    (`exec(compile(src,…), NS)`); never merge/rename their internals.
6.2 **Additions only, clearly marked.** New driver/extension code is separated with
    `[REV-ADD]`-style markers. Any unavoidable modification of original lines (e.g. removing
    a colab magic) is commented in place with the reason. Diff-check: deletions from
    original code must be zero (or explicitly justified + logged).
6.3 **Re-runs of published experiments replicate the published protocol exactly** (same
    data generator + data seeds, model config, optimizer, schedule, epochs, eval split,
    metric definitions, timing protocol). Differences (e.g. explicit model seeding) are
    listed in a header comment and in the log.
6.4 **New experiments** (real data, new ablations, baselines): document the protocol in
    comments; measure on proper held-out TEST splits; speaker-disjoint splits for speech;
    fixed split seeds; report label mappings and split sizes in the printed record.
6.5 **Scope discipline: build ONLY what was asked** (by reviewers/advisors/user). Do not add
    self-invented extras, datasets, metrics, or "nice-to-have" experiments. When something
    demanded is impossible (gated data, missing license), print a graceful SKIPPED with the
    reason and propose the closest open alternative to the user first.
6.6 **Scale to compute:** dataset sample sizes, batch sizes, epochs, seeds count must fit
    the platform (§2) and the 1–3 h/run budget (§3). State the sizing rationale in comments.
6.7 **Statistics standard for write-up work:** **3 random seeds minimum; 5 seeds normal when
    time/budget allows** (≥6 if a Wilcoxon signed-rank test explicitly requires it). Always
    report per-seed values, mean ± SD, 95% CI, paired tests (t + Wilcoxon when applicable)
    for contested comparisons, and published-value sanity flags.
6.8 Baselines must be run under a FAIR, documented protocol on the same data/splits/device
    as the proposed model (same timing hardware for RTF-style claims). Hardcoded literature
    numbers are only acceptable when explicitly labeled as such.

============================================================
## 7. ROBUSTNESS + VERIFICATION BEFORE HANDOFF (NON-NEGOTIABLE)
============================================================
7.1 **Every job wrapped in try/except** → failures record `status: ERROR` (with exception +
    traceback tail) and the queue CONTINUES. Optional/network-dependent jobs (dataset
    downloads, external model hubs) degrade to `status: SKIPPED` with reason. The cell must
    never die silently or lose finished work.
7.2 Memory hygiene between jobs: delete models/trainers, `gc.collect()`,
    `torch.cuda.empty_cache()`.
7.3 **Fast startup self-test & SMOKE mode built in** (`SMOKE = False` constant): before the
    main queue starts, run a fast built-in functionality check (imports, device, data shape,
    1 mini-step) so failures surface immediately instead of mid-run. `SMOKE = True` uses tiny
    sizes, 1 epoch, 1–2 seeds, network phases skipped — exercises every code path in minutes.
7.4 **The assistant must manually double-check every chunk before handoff**, and prove it:
    a. `compile()` the whole file — syntax OK.
    b. Verbatim/diff checks on embedded original sources (byte-identity assertions).
    c. Run the SMOKE test end-to-end locally → exit 0, all jobs, 0 unexpected errors,
       all print sections present.
    d. Test the budget stop (tiny budget → clean `[BUDGET]` exit) AND the resume (re-run →
       "cache loaded", pending decreases, completes to 100%).
    e. Inspect smoke outputs for correctness traps: metric key names actually match the
       aggregation code; JSON lines parseable; no `None`/`nan` leaking from mismatched keys.
    f. Keep smoke logs as evidence in the workspace (`*_working_docs/` or `work/` log dir).
7.5 Known trap classes to re-check every time: variable-length tensors need custom collate;
    default collate fails on ragged targets; `hash()` is non-deterministic across sessions
    (never use for seeding/job ids); dataclass defaults bake at class creation (patch
    instances, not classes, after definition); shell magics break plain-Python exec;
    deprecated imports (e.g. `torch.cuda.amp`) — test on the target torch version; sandbox
    packages vanish between assistant sessions — reinstall before local tests.
7.6 Bug found after building → fix, REBUILD, re-run smoke (resume from cache makes this
    cheap), re-verify. Never hand over code that has not passed 7.4 in its final form.

============================================================
## 8. HANDOFF MESSAGE (WHAT THE USER GETS WITH THE CODE)
============================================================
8.1 Concise instructions: platform settings (accelerator, internet ON/OFF, datasets to
    attach if any), paste-and-run, expected first-run behavior.
8.2 **Honest math:** estimated total GPU-hours for the whole campaign, number of re-runs
    needed at the chosen budget, and what each run will approximately cover (phase order =
    reviewer/user priority order — most critical evidence first).
8.3 Trim knobs: exactly which constants to edit to shorten (seeds, phases, sizes), with the
    time saved.
8.4 What to send back: "copy the console output from SECTION 1 onward" (or whole output).
    Minimum acceptable = the CACHE_JSON + AGG_JSON blocks.
8.5 Warnings that matter: session-death ⇒ cache loss (results safe, compute restarts),
    download-dependent phases, quota consumption.

============================================================
## 9. AFTER THE RUN — RESULT INTEGRATION
============================================================
9.1 The assistant verifies returned logs before any number is used: parse RESULT_JSON/
    AGG_JSON blocks; check job counts vs expected; flag ERROR/SKIPPED jobs; sanity-check
    magnitudes against published values; confirm published-value flags.
9.2 Every experiment + outcome is logged in the task's implementation log (what ran, seeds,
    timings, key numbers, file/evidence paths) — per the companion master rules.
9.3 write-up-revision tasks: published numbers are append-only — re-runs may ADD mean±SD
    context/new tables but never silently alter a published value; deviations (e.g. a
    published value outside the new seed range) are reported honestly to the user first,
    then handled per the reviewer-response plan.
9.4 Numbers enter a manuscript only from verified run logs (this file's printouts), never
    from memory or estimates.

============================================================
## 10. QUICK CHECKLIST (paste into every build session)
============================================================
[ ] Searched current Kaggle limits/resources (§2.1)
[ ] ONE cell, ALL experiments, config block on top (§1)
[ ] Job queue = small jobs, budget 1–3 h/run, clean stop + ETA prints (§3)
[ ] Cumulative JSON cache, resume-safe, deterministic seeds (§4)
[ ] 100% results printed (no result files unless asked; no meta-commentary): RESULT_JSON + full CACHE_JSON + aggregates + AGG_JSON +
    STATUS; per-seed raw values included; NO plots (§5)
[ ] Original code verbatim + isolated namespaces + marked additions only (§6.1–6.2)
[ ] Only requested experiments; fair baselines; proper test splits; 3 seeds min / 5 normal (§6.7)
[ ] try/except per job; fast startup self-test + SMOKE mode; memory hygiene (§7.1–7.3)
[ ] Verified: compile → verbatim diff → smoke exit 0 → budget-stop test → resume test →
    output inspection (§7.4)
[ ] Handoff: instructions + honest hours/runs math + trim knobs + what to send back (§8)
[ ] Logged everything; results verified before use in write-up (§9)
