# code/ — the CPU harness

All scripts are CPU-only, NumPy/SciPy, and operate on **synthetic challenges**. They filter ideas; they
are not encoder evidence. Run everything through `run_local.sh` (the scripts write to hard-coded
`/home/user/*.json|csv`, and the wrapper symlinks them back into `results/`).

```bash
python3 code/m1_two_tests.py                      # the FROZEN two tests (M1) + plain baselines (M2)
bash code/run_local.sh landmark_15_method_screen     # regression test of the harness
bash code/run_local.sh sphere_stability_cpu_genetic  # proxy GA cycle (only when asked)
```

## Live scripts

| Script | What it does | Writes |
|---|---|---|
| **`m1_two_tests.py`** | **The frozen two-test harness.** Test 1 (PIP, Gram-ρ, Jaccard/overlap@5/10/20/50, second-order cosine, stable core, standardised variant, all pairs) · Test 2 (class-NN purity, clean-reference fidelity, effective rank, hubness) · `R = D/F` against two floors (`W_exact`, `W_across_paths`) · controls (duplicate, rotation, noise dose, collapse) · plain baselines (raw, random/central landmarks) · `eps` calibration against the null world. Config is frozen in the header; holdout seeds 900–907 are reserved and unused. Runs from the repo root in ~12 s. | `logs/m1_two_tests.log`, `results/json/m1_two_tests.json`, `results/csv/m1_*.csv` |
| `sphere_stability_cpu_genetic.py` | The proxy harness: metrics (PIP, Gram-ρ, J@10, fidelity, class-NN, effective rank), the seven controls (duplicate, rotation, noise dose, collapse, raw, random, central), a 15-method screen, and a 10→5 GA loop. **The direct ancestor of the stage-1 test code.** | `logs/sphere_stability_cpu_genetic.log`, `results/json/sphere_stability_cpu_genetic_results.json` |
| `landmark_15_method_screen.py` | The 15 fixed-matrix transforms on one fixed 144-point challenge. Reproduces the archived audit log character-for-character; it is the harness's **regression test**. | stdout → compared with `logs/sphere_stability_proxy_audit.log` |
| `seed_stability_cpu_screen.py` | Small seed/anchor screen with a planted reference geometry (`G_ref`); Procrustes and class-neighbour diagnostics. Prototype of the seed-side test. | stdout only |
| `landmark_genetic_holdout_baselines.py` | Prints the holdout baseline table (raw / random-32 / central-32) still cited in `PROTOCOL.md` §10. | `logs/landmark_genetic_holdout_baselines.log`, `results/json/landmark_genetic_holdout_baselines.json` |
| `landmark_genetic_search.py` | Frozen legacy GA that the line above imports. **Do not extend.** | — |
| `spherical_landmark_round10.py`, `spherical_landmark_round14.py` | Imports of the line above (frozen round code). **Do not extend.** | — |
| `run_local.sh` | Runs a script from `code/` with the `/home/user` path shims. | — |

## Not in this folder any more

18 round/consensus/GA scripts and their logs/results were archived on 2026-12-19 because they belong to
method families that never beat the raw sphere (`archive/MANIFEST.md`). They are kept under `archive/legacy/`
(tracked) if a number ever needs re-checking.

## Rules for new code here

1. A metric or control may be **added**, never silently dropped.
2. Any new harness prints the **standardised (z-scored) variant** alongside the raw metrics.
3. Any new harness prints **`R = S/W`** (between-seed spread over replay spread) with a run-level
   bootstrap interval.
4. Controls are wired into the same run as the candidates; a control that cannot fail is not a control.
5. Search seeds and holdout seeds are disjoint, and both lists live at the top of the file.
6. No number is reported without the log line that produced it.
