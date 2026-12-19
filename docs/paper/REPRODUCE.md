# Reproducing the paper

```bash
pip install numpy scipy matplotlib          # the only dependencies
bash code/run_all.sh                        # ~10 min, everything
bash code/run_all.sh --fast                # ~5 min, skips the four genetic campaigns
```

`run_all.sh` regenerates every CSV, JSON, log and figure the paper cites. The campaigns are ordered:
each cycle seeds the next from the previous cycle's JSON, so `--fast` reproduces the *method and its
evidence* while reusing the committed campaign files.

## Check these numbers after the run

| where | number | should be |
|---|---|---|
| `results/csv/m8_baseline_ladder.csv` (row 1) | method / PIP | **SPEX / 0.0512**, first of 22 |
| `results/csv/m6_ablation.csv` (`holdout`, `**SPEX**`) | PIP | **0.0512** |
| `results/csv/m6_ablation.csv` (`holdout`, `+ EMA`) | PIP | **0.0702** |
| `results/csv/m6_ablation.csv` (`holdout`, `raw sphere`) | PIP | **0.2424** |
| `results/csv/m7_replication.csv` | mean gain vs combo over 12 draws | **+20.2 %** |
| `results/csv/m7_controls.csv` (`bootstrap`) | 95 % CI | **[15.1 %, 24.0 %]** |
| `results/csv/m8_final_exam.csv` (`eta=0.08`) | gain | **−1.6 %** |
| `results/csv/m8_final_exam.csv` (`G4_heavy_tail`) | SPEX gain | **−8.8 %** |
| `results/csv/m8_final_exam.csv` (`G5_nested`) | SPEX gain | **+66.5 %** |

## Determinism

* Training is bit-deterministic in a fixed environment: the same `(family, seed, genome)` gives the same
  embedding across processes. Verified.
* The **search** is chaotic by nature: many genomes are arithmetically identical, so exact ties exist and a
  1e-16 difference in a BLAS reduction can re-order them and change who survives. The campaign scripts
  therefore break ties on the genome name and give nudged offspring unique names; with those two rules
  `m6_campaign4.py` reproduces byte-for-byte across runs (verified). Cycle 2's log happened to be identical
  before the rule existed; cycles 3's is not and is not claimed to be.
* No bitwise claim is made across machines, BLAS builds or NumPy versions, and none should be inferred.

## The real-encoder leg (Kaggle, GPU)

The CPU numbers above are a proxy. The encoder run is separate because it needs a GPU and network:

```python
# Kaggle notebook, Accelerator GPU T4 x2, Internet on. Paste all of kaggle/spex_kaggle.py into one cell.
MODE = "quick"; DATASETS = ["20ng", "agnews", "emotion"]      # ~15 min
```

| where | number | should be |
|---|---|---|
| `results/csv/kaggle_encoder_pooled.csv` (`raw`, `S`) | PIP | **0.3626** |
| `results/csv/kaggle_encoder_pooled.csv` (`standardise`, `S`) | PIP | **0.2766** |
| `results/csv/kaggle_encoder_pooled.csv` (`spex_b1`, `S`) | PIP | **1.5164** |
| `results/csv/kaggle_encoder_paired_delta.csv` (`spex_b1`, `POOLED`) | ΔPIP vs raw | **+0.9599** [+0.783, +1.084] |
| `results/csv/kaggle_encoder_guardrails.csv` | all rows | **PASS** |

The exact code that produced them is `kaggle/spex_kaggle_T4x2_quick_2026-12-19.ipynb`; `code/kaggle_paired_delta.py`
regenerates the paired table without a GPU. What the numbers mean, including the negative transfer of the
CPU method, is in `docs/records/KAGGLE_ENCODER_RESULTS.md`.

## What is *not* reproducible here

Nothing in this repository reproduces a *published* text-embedding leaderboard: the corpora, the slices and
the 200-step budget are ours. The encoder leg is ours end to end (one checkpoint, one recipe, six seeds) and
is reproducible as a pipeline; GPU kernels are not bit-reproducible across builds, which is why the replay
floor `W` is measured rather than assumed.
