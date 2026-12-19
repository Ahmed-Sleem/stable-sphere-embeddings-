# Stable Sphere Embeddings

**What this repository is.** The working record of a research project on *unit-norm ("spherical") document
embeddings*, and specifically on one question:

> On the same ordered dataset, the same model/configuration and the same training budget —
> do independently launched "ordinary" sphere-embedding runs produce materially different
> embedding geometry? If so, can a method reduce that run-to-run geometry variation without
> damaging retrieval/neighbourhood quality?

The requested interface (the user's aim) is:

```text
sphere_embeddings(dataset, hyperparameters, seed) -> spherical document embeddings
```

Same dataset + settings + seed + code + runtime should give the same output (ideally bitwise);
different seeds may give different outputs. "Same output" is judged on **geometry** (cosine Gram
matrix, neighbour structure), not on raw coordinates, because a rotation can move every coordinate
while leaving the sphere geometry untouched.

**Current status in one line:** the question is open and un-verified on a real encoder — no neural
encoder exists in this repository, so all evidence here is a **synthetic CPU proxy**, and on that
proxy the honest conclusion is *no method has yet beaten the raw baseline without a trade-off*.

---

## 1. What is actually established here

| Claim | Evidence in this repo | Scope / limit |
|---|---|---|
| A deliberately stochastic toy "encoder" (random linear map + noise, 8 seeds) gives different Gram geometry per seed, but reproduces **exactly** when the seed is replayed | `code/landmark_15_method_screen.py`, `results/json/sphere_stability_cpu_genetic_results.json` (`raw_same_seed_replay`) | Synthetic proxy. Says nothing about a trained transformer. |
| Deterministic post-processing (raw, pivot-Nyström, hybrid, seeded-random landmarks) replays bitwise in fresh processes | `logs/` round 18 → `results/json/replay_a.json` + `results/json/replay_b.json` | NumPy proxy only. An ordinary seeded baseline replays too, so this is **not** a unique advantage. |
| On one fixed toy challenge, most landmark/tether methods *beat* the unstable toy raw (PIP 1.62 → 0.34) | `logs/sphere_stability_proxy_audit.log` | The toy reference geometry is known by construction, so the gain is optimistically biased. |
| On the stronger 4-geometry × 4-drift benchmark (16 cells, held-out seeds), **raw wins**: raw `.33264/.88730/.77039`, best evolved candidate `.33292/.88710/.77019` | `results/json/landmark_genetic_search_results.json`, `logs/landmark_genetic_search.log`, `logs/landmark_genetic_holdout_baselines.log` | Synthetic. Five GA generations converged to near no-ops because the guardrails were strict. |
| One historical real-encoder datum: SciFact same-seed rerun over 512 anchors → Gram ρ `0.9999993396923914`, max abs Gram diff `2.4455785751342773e-4` | `docs/handoff/…HANDOFF.md` §3 | One pair, one configuration, one runtime. Not replicated, not comparative. |

Misleading things **not** supported by this record: "our novel algorithm stabilises embeddings",
"the baseline cannot reproduce its embeddings", "cross-seed clustering ARI proves embedding
repeatability", "different embedding matrices mean different semantic geometry".

## 2. What is blocked

The real generator is missing. The protocol expects an existing sphere-producing encoder plus a
pinned dataset/checkpoint, from the older project archive (`research_journey/paper_work/33_…py`).
Those paths do not exist in this repository. Until the user supplies the encoder code + a runnable
pinned setup (or the archive), the encoder-level experiment cannot start, and no proxy may be
presented as encoder validation.

## 3. Layout

```
README.md                  ← you are here
MAP.md                     ← the map: reading order, rules, prompt routing, report format, precedence
.gitignore                 ← keeps the 64 MB consolidated dossiers out of Git

docs/
  handoff/                 the previous agent's handoff (aim, prior evidence, cautions)
                           README_previous_bundle.md (the older bundle's own README)
  protocol/                sphere_geometry_stability_master_protocol.md  ← SINGLE SOURCE OF TRUTH
                           sphere_stability_master_protocol.md (older master file, now an append target)
                           landmark_genetic_workflow.md (genetic loop mechanics A–F)
  playbooks/               ITERATIVE_CANDIDATE_SEARCH_PLAYBOOK.md — general method-search procedure
  history/                 landmark_algorithm_history.md (rounds 1–20, GA, audits — append-only)
  studies/                 idea memos: seeded-generator screen, 5-method bake-off, 15-method screen
  addenda/                 the five standalone addenda appended to the protocol/history
  audits/                  dated audit notes for this workspace (reorg, replay checks)
  research/                what is already published and what we may compare against
                           PROBLEM_FRAMING.md    the normative framing: problem, R ratio, glossary
                           INSTABILITY_EVIDENCE.md how instability is proven, metric by metric
                           LITERATURE_REVIEW.md  themes + what each source does NOT show
                           SOURCE_LEDGER.md      every source, URL/DOI, maturity tag, exact use
                           BASELINE_CATALOGUE.md candidate baselines/comparators (owner chooses)
                           BENCHMARKS_AND_METRICS.md  datasets, metrics, statistics, env contract
                           GAP_AND_NOVELTY.md    the gap, paper shapes, prior-art overlap score

prompts/                   user-supplied general agent/research library (37k lines) — route, don't
                           bulk-load; its own index is prompts/PROMPT_MAP.md
  00_core/                 failure-avoidance standard, chunking mechanism, agent rules, planning,
                           minimal-code, brainstorming, prompt creator  ← the process backbone
  03_research/             experiment-code master rules, research law, paper lifecycle, figures,
                           peer review, revision
  01_engineering/ 02_design/ 05_business_and_study/ 06_references/ 07_scripts/ 08_personal/
                           not used by this project (kept because the library arrived whole)

_working_docs/             permanent project records required by the research law
  AUDIT_AND_TODO.md        open gaps, risks, conflicts and their owners
  IMPLEMENTATION_LOG.md    what was done, with the commands and their observed output
  CHANGELOG.md             session-level summary

code/                      all experiment scripts, flat so cross-imports still work
  README.md                which script produced which log/result, and how to rerun locally
logs/                      archived stdout of every run (do not edit)
results/json|csv/          machine-readable results and per-seed records (do not edit)

archive/dossier/           two very large consolidated dossiers (64 MB, Git-ignored, read-only)
    ALL_EXPERIMENTS_EVIDENCE_CODE_AND_PREVIOUS_PAPER.md   (52 MB, legacy SPHERECAP program)
    ALL_EXPERIMENT_RESULTS.md                              (14 MB, legacy results ledger)
```

## 4. Where to start

1. `MAP.md` — the map and the rules (read before any work block); §0 lists the mandatory reads.
2. `docs/protocol/sphere_geometry_stability_master_protocol.md` — the current frozen protocol.
3. `docs/history/landmark_algorithm_history.md` — what was already tried and what failed.
4. `_working_docs/AUDIT_AND_TODO.md` — the open gaps (the first one is the missing encoder).
5. `docs/handoff/` — the previous agent's handoff and the older bundle README.
6. `docs/research/` — prior art, the baseline menu, the measurement design. Read
   `LITERATURE_REVIEW.md` §5 before proposing any "new" method: the ingredient space is exhausted.

The two dossiers in `archive/dossier/` belong to the **earlier** programme (LIMIT / contrastive
training-capacity / temperature / clustering). They are background: one historical replay pair is
directly relevant, everything else is context. Do not pool their numbers into this stability study.

## 4b. Two layers of rulebook

- **Project layer** — what is true, what is tested, what is frozen: the protocol, history, workflow.
- **Library layer** — how work is done, verified and reported: `prompts/00_core/`, in particular the
  failure-avoidance playbook (receipts, no self-grading, checks that can fail) and the chunking
  mechanism (understand → plan → chunk → R‑D‑C‑X → whole-work review).

When they disagree, `MAP.md` §11 states which wins. It is not arbitrary: the project protocol governs
science; the library governs process and delivery format.

## 5. Quick start (CPU proxies only)

```bash
pip install numpy scipy                 # the only dependencies of the archived CPU screens
bash code/run_local.sh landmark_15_method_screen     # 15-method fixed-challenge screen
bash code/run_local.sh sphere_stability_cpu_genetic  # unified screen + 5 GA generations
```

`run_local.sh` exists because several scripts hard-code `/home/user/...` paths from the sandbox in
which they were written; it symlinks the scripts there so they run unchanged.
