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

This is the runner that decides whether anything from the local (CPU) campaign reaches the paper. One cell, same
paste-and-run shape as above, same two-GPU trick (one run per GPU, advanced in one Python loop, each run seeding
only its own device).

```python
MODE     = "quick"                 # "smoke" (3 min, synthetic) | "quick" (~25 min, 2 T4s) | "full"
DATASETS = ["agnews", "emotion", "20ng"]   # selection on the first two, holdout the last
```

| arm | batch order | dropout masks | temperature | role |
|---|---|---|---|---|
| `base` | seed-dependent | seed-dependent | 0.05 | the standard recipe |
| `order` | **fixed** | seed-dependent | 0.05 | component 1 alone |
| `masks` | seed-dependent | **fixed** | 0.05 | component 2 alone — the dropout contribution |
| `both` | **fixed** | **fixed** | 0.05 | determinism control; PIP must reach ≈ 0, never a result |
| `anneal` | seed-dependent | seed-dependent | cosine .30 → .010 | fixed ramp ablation |
| `adapt` | seed-dependent | seed-dependent | bisection → N_eff .8B → .06B | adaptive alone |
| `anneal+order` | **fixed** | seed-dependent | cosine .30 → .010 | two components |
| **`adapt+order`** | **fixed** | seed-dependent | **bisection → N_eff schedule** | **the method of record** |

Equal budget for every arm: 200 steps × batch 32 (6,400 sample-passes), same data, same six seeds, same lr.

**The three things the output has to settle** (each printed at the end, all in `spexv2_out/results_all.{json,csv}`):

1. does `order` drop PIP with accuracy non-inferior — i.e. does the source decomposition reproduce on a real
   encoder (local: −66.8 %, accuracy up)?
2. does `adapt+order` beat `anneal+order` and `adapt` — i.e. does the adaptive controller earn its place
   (local: −89.1 % vs −63.5 %/−52.0 %)?
3. does the rank guard hold (effective rank ≥ 0.75 × `base`) — the local winner failed it once at lr 6e-4,
   which is why the shared step size is 1e-5 here.

**Untested part, stated plainly:** the development sandbox has no GPU, so the transformer forward pass in this
file has never executed. Everything else in it is checked by `kaggle/selftest_v2.py` (21 checks, no GPU, ~5 s:
metric identities, the two schedules, the bisection arithmetic, the guard logic, the CSV writer). Run the
self-test first, then `MODE="smoke"`, then `MODE="quick"`.

**Resume.** Every per-seed embedding pair is cached under `spexv2_out/state/`; rerunning the cell skips finished
runs instead of repeating them, so a dead session costs at most one run per arm.
