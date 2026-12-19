# Kaggle runner — SPEX on a real encoder

> **The first real run happened.** 2026-12-19, `quick`, T4 ×2, 6 encoder runs × 3 datasets, all
> guardrails PASS. The frozen SPEX genome is **worse than the untransformed encoder** on all three
> datasets (pooled paired ΔPIP **+0.96** [0.78, 1.08]) with no usefulness gain; coordinate
> standardisation is −0.07 [−0.08, −0.06] and is no less useful. Full evidence and the mechanism:
> **`docs/records/KAGGLE_ENCODER_RESULTS.md`**. The exact code that ran:
> `kaggle/spex_kaggle_T4x2_quick_2026-12-19.ipynb` (identical to `spex_kaggle.py` apart from the
> one-line `embed_texts` device fix made after the run).

`kaggle/spex_kaggle.py` is a single self-contained file that runs the whole A1 encoder study on a Kaggle
T4 ×2 session. It is one cell by design (`# %%` markers are inert comments): paste the file into one
Kaggle cell, set two literals, run.

```python
MODE     = "quick"                                     # "smoke" | "quick" | "full"
DATASETS = ["20ng", "agnews", "emotion"]               # or ["synthetic"] for the offline plumbing test
```

## What it runs

| stage | what it does | cost |
|---|---|---|
| A | 6–8 encoder runs per dataset-regime from one shared checkpoint (identical data, budget and objective; only the seed changes), plus one replay run for the floor `W`. **Both T4s**: one run per GPU, advanced in a single Python loop (no fork, no processes) | ≈ 8 min (full) |
| B | 15 arms on every run: PIP/ρ/J@k/second-order across all run pairs with a run-bootstrap interval, class-NN purity, labelled retrieval (nDCG@10, Recall@100, MRR), fidelity, effective rank, hubness | ≈ 30 min (full) |
| C | ablations: head count, keep-rank sweep, dimension sweep, five leave-one-out rows | ≈ 20 min (full) |
| — | a multi-GPU failure is caught and the remaining jobs finish on GPU 0; `SPEX_GPUS=1` forces one GPU | — |

Everything is checkpointed under `OUT_DIR/state/`, so a dead session loses at most one encoder run.

**Why stage A gets two GPUs and stage B does not.** Stage A is a stream of independent short runs, so one run per GPU overlaps cleanly. Stage B is NumPy, and it was *measured* (2026-12-19): running the arms in 2/3/4 threads made it slower — 0.76× / 0.36× / 0.36× — because OpenBLAS already saturates every core for the SVDs. Parallelising it further would only fight for the same cores.

**Determinism with two GPUs.** Each run seeds *its own device* (`seed_device` → `torch.cuda.default_generators[i]`), never the whole process: `torch.manual_seed` reseeds every device and would let a run starting on GPU 1 change the dropout masks of the run in flight on GPU 0. If a torch build has no per-device handle, the run says so and falls back to one GPU rather than pretending.

## The arms

Six rows train **nothing** and act on the encoder output directly (`raw`, `raw_pca`, `whiten`,
`standardise`, `spectral_r`, and the two gauges `gauge_rot` / `gauge_perm`, which are a rotation and a
coordinate permutation of `raw` — their Gram cannot move, so PIP may not either, and that is asserted).
The trained rows are `combo` (prior art: ensemble + PCA init + MDS), `combo_norand` (the B20 analogue),
`spex_b1` (the frozen CPU genome, 1 step/head), `spex_b2` / `spex_b6` (compute controls), `spex_rel`
(the keep-rank carried over proportionally to `k`), `spex_h1` (no ensemble) and `spex_norand`
(randomness switched off).

SPEX's frozen genome is `heads=6, steps=1, init=pca, ema=0.8, view_consistency=2.0, gram_clip=10,
spectrum_mode="frame"`. Nothing is re-tuned on this data: `gram_clip=10` was chosen at width 12 in the
CPU phase, so this notebook reports it verbatim (`spex_b1`) next to the proportionally transported
constant (`spex_rel`, r = 10/12·k) and a full keep sweep, and lets the numbers decide.

## The 2026-12-19 run

| | |
|---|---|
| Output | `results/kaggle_encoder_run_report.md`, `results/csv/kaggle_encoder_*.csv`, `results/json/kaggle_encoder_all.json`, `docs/paper/figures/kaggle_*.png` |
| Analysis | `code/kaggle_paired_delta.py` → `results/csv/kaggle_encoder_paired_delta.csv` (paired run-bootstrap, the test that counts) |
| Record | `docs/records/KAGGLE_ENCODER_RESULTS.md` |
| Known failure | the two-GPU stage died on the first dataset (`index is on cuda:0 … on cuda:1`) because `embed_texts` used the global `DEVICE`; it fell back to GPU 0 and cost ~2.5 min. Fixed in this file; the notebook record still shows the fallback. |

## What it writes

`run_report.md` (all tables + guardrails) · `guardrails.csv` · `arms_summary.csv` · `pooled_summary.csv` · `ablation_summary.csv` ·
`all_results.json` · `figures/{pip_by_arm, stability_vs_usefulness, pip_matrix, ablations}.png` ·
`state/*.npz` (one file per encoder run) · `spex_out.zip` via `pack()`.

## Guardrails are part of the output

Section F of `run_report.md` is a pass/fail list, and if anything fails the report opens with
**NOT REPORTABLE**: real pretrained encoder, not the smoke preset, ≥ 6 runs, ≥ 500 anchors, finite and
unit-norm outputs, both gauge controls unmoved, the two independent rank-k truncation paths in agreement,
a faithful query extension, and every requested dataset loaded. A dataset that fails to download is
dropped and **named** rather than killing the run.

## Rules it obeys

* `R = S/W` with `W` **measured** (NumPy float32/float64 path and a deterministic-kernel encoder
  replay), never assumed. GPU kernels are not bit-reproducible; `W` is a floor, not a guarantee.
* Every arm gets the same encoder budget; SPEX's head budget is one step, i.e. the cheapest trained arm.
* Stability is never reported without usefulness: class-NN purity, nDCG@10, Recall@100 and MRR sit
  beside every PIP number.
* No bitwise-reproducibility claim across builds. CPU numbers are proxies. The holdout was untouched.

## The engine is a port, and the port is tested

The NumPy engine is a faithful port of `code/stability_lab.py`. Checked cell-by-cell against the frozen
harness on 2026-12-19 (`G1_mixture`, 20 arm configurations): 19 of 20 reproduce the harness Gram matrix
exactly (relative Frobenius `0.0` – `3e-15`), and one atom (`target_smooth_r`) differs at `7e-4`
because the port symmetrises the target before `eigh` and the harness does not — that atom is used by no
reported arm. The single numerical change is that every `n × n` Gram eigen-decomposition is evaluated on
the `n × d` factor (identical top-`d` eigenpairs, no 3,000 × 3,000 `eigh`).

---

# `spex_v2_kaggle.py` — the method of record, on two T4s

One cell. Paste it into a Kaggle notebook, set the accelerator to **GPU T4 ×2**, turn Internet on, run.
Everything else (data, encoder, cache, report) is inside the cell.

```python
MODE = "quick"        # DEFAULT — the numbers: 12 arms × 6 seeds × 200 steps × 3 real corpora, ~45-60 min on 2 T4s
MODE = "full"         # final: 400 steps, larger splits, ~2.5 h
MODE = "smoke"        # real encoder + real data, 8 steps, ~6 min — if the data load looks wrong
MODE = "selftest"     # offline unit test: synthetic data, tiny encoder, 28 assertions — debugging the code
```

Two optional extras, both off by default and both in their own cache namespace so an interrupted run is never
invalidated: `SPEXV2_DIAG=1` adds `const_sharp` (T=0.010) and `const_soft` (T=0.30) — the two arms that say whether
a quality change comes from the *schedule* or from *training at all* — and `SPEXV2_FAST_TOK=1` tokenises each
corpus once instead of every step (the tokeniser, not the GPU, dominates the step time: 73 s per run measured).

A **preflight** runs automatically before the table: three real steps of the base arm on the first corpus
(encoder loaded? weights moving? embeddings finite?), ~30 s. `SPEXV2_PREFLIGHT=0` skips it.

| arm | batch order | dropout masks | temperature | role |
|---|---|---|---|---|
| `base` | seed-dependent | seed-dependent | 0.05 | the standard recipe |
| `order` | **fixed** | seed-dependent | 0.05 | component 1 alone |
| `masks` | seed-dependent | **fixed** | 0.05 | component 2 alone — the dropout contribution |
| `both` | **fixed** | **fixed** | 0.05 | determinism control; must fall to the replay floor, never a result |
| `anneal` | seed-dependent | seed-dependent | cosine .30 → .010 | hand-tuned ramp ablation |
| `adapt` | seed-dependent | seed-dependent | bisection → N_eff .8B → .06B | controller alone |
| `anneal+order` | **fixed** | seed-dependent | cosine .30 → .010 | both fixes, hand schedule |
| **`adapt+order`** | **fixed** | seed-dependent | **bisection → N_eff path** | **the method** |
| `b31_relation` | seed-dependent | seed-dependent | 0.05 | catalogue baseline: relational distillation to the frozen Gram (0.5) |
| `b32_vicreg` | seed-dependent | seed-dependent | 0.05 | catalogue baseline: VICReg variance/covariance (0.5) |
| `b34_ema` | seed-dependent | seed-dependent | 0.05 | catalogue baseline: Polyak weight averaging (0.99) |

Twelve arms (`SPEXV2_CONTROLS=0` / `SPEXV2_BASELINES=0` trim to 10 / 9). Two catalogue baselines are
deliberately not carried over and the run prints why: **B30** constrained a linear map that a transformer
fine-tune does not have (its batch-level analogue is a silent no-op at batch 64, and it lost to base on the CPU
anyway), and **B38 REZE** was never implemented. A table from this cell therefore does not yet clear the
GAP_AND_NOVELTY bar.

Equal budget for every arm: same seeds (6), same steps × batch (200 × 32 = 6,400 sample-passes), same data,
one shared step size (3e-5, the frozen regime of the 2026-12-19 record). Selection on `agnews` + `emotion`,
holdout `20ng`. PIP is reported beside the quality guards, a paired per-seed Δ, and the replay floor `W`.

**Fixed after the first GPU attempt:** `embed_texts` moved the attention mask inline and then pooled with the
CPU copy of it — invisible on CPU, a hard cross-device error on CUDA. Every tensor is now moved *and rebound*,
with device assertions in both the embedding path and the training step. The self-test also asserts that each
baseline penalty moves the weights, because a penalty that silently does nothing is this project's recurring
failure mode.

**What the self-test covers** (`MODE="selftest"`, no GPU, no internet): disjoint splits; the ordering streams
(fixed-order runs share a batch sequence, seed runs do not); the bisection realising its target or declaring a
bound; the calibrated cap; the model provably moving (a dead optimiser step would fail); two seeds disagreeing
above the floor; arms not being silently identical (the no-op detector); the replay floor being exactly 0 on a
deterministic device; cache/resume; the two-runs-in-one-loop path that gives Kaggle its second GPU; the CSV,
JSON and SUMMARY writers.

**Guards against mistaking a pipeline check for a result:** a run whose spread is below 1e-4, or whose weights
barely moved, prints `NO SIGNAL` and *withholds every percentage*; a missing pretrained encoder is a hard stop
rather than a silent random-weight run; a wall-clock budget stops the run before a session dies mid-table.

**Known untested surface:** the transformer forward/backward on CUDA has never executed in the development
sandbox (no GPU). The self-test executes the same training loop on CPU with a tiny random encoder, which is why
`MODE="selftest"` is the mandatory first run. If the scripts disagree with the GPU, the difference is the
encoder or the device, not the pipeline.

**Outputs** in `spexv2_out/`: `results_all.json`, `results_all.csv`, `SUMMARY.txt` (the table to paste back),
per-seed embeddings under `state/` (rerun = resume, not restart).
