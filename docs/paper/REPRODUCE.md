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

## What is *not* reproducible here

The paper makes no encoder claim, so nothing in this repository reproduces a real text-embedding result.
Blocker A1 (no encoder access) is recorded in `docs/records/AUDIT_AND_TODO.md`.
