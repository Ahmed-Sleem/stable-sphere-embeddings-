# Code index

All scripts are flat in this folder on purpose: they import each other by bare module name
(`from spherical_landmark_round10 import make, scores, N, NTR`), which stops working in subfolders.

Environment for every archived run: **NumPy + SciPy on CPU, no PyTorch, no neural encoder.**
Everything here is a synthetic proxy. Nothing here trains or evaluates a real sphere embedding model.

## Script → what it produced

| Script | What it does | Output |
|---|---|---|
| `landmark_algorithm_rounds.py` | Rounds 1–2: 20 initial landmark variants, 3 synthetic scenarios | `logs/landmark_screen.log` |
| `landmark_consensus_round3.py` | Round 3: cross-fitted consensus + shrinkage, 5 data seeds | `logs/round3_2026.log` … `round3_2030.log` (`landmark_round3.log` is a duplicate of `round3_2026.log`) |
| `adaptive_landmark_consensus_test.py` | Adaptive/consensus diagnostic — **failed by design** (tautological) | `logs/adaptive_landmark_test*.log` (`v3` and `v4` are identical) |
| `spherical_landmark_round4.py` | Round 4: fixed metric implementation; first log has an invalid Gram-as-vector metric | `logs/spherical_round4_v2.log` is the **valid** one; `spherical_round4.log` is invalid |
| `spherical_landmark_round5.py` … `round20.py` | Rounds 5–20: spectral power, Nyström landmark selectors, calibration gates, stopping rules, paired baselines | `logs/spherical_roundN.log` |
| `spherical_landmark_round10.py` | Also the shared synthetic data generator (`make`) + `scores`, used by every later round | — |
| `spherical_landmark_round15.py` | Round 15 paired selector test | `logs/spherical_round15.log`, `results/csv/spherical_round15_perseed.csv` |
| `spherical_landmark_round18.py` | Round 18 same-seed replay control, two fresh processes | `results/json/replay_a.json`, `replay_b.json` |
| `spherical_landmark_round19.py` | Round 19 held-out paired comparison + bootstrap CIs | `logs/spherical_round19.log`, `results/csv/spherical_round19_perseed.csv` |
| `landmark_15_method_screen.py` | 10 landmark variants + 5 other stabilisers on one fixed 144-point / 8-run toy challenge | `logs/sphere_stability_proxy_audit.log`; numbers also in `docs/studies/landmark_15_method_results.md` |
| `seed_stability_cpu_screen.py` | The 9-mechanism seeded-generator screen (memo) | numbers in `docs/studies/seeded_spherical_stability_research.md` |
| `new_method_cpu_bakeoff.py` | Five-candidate bake-off (SLST, UAAT, LRST, SSRT, IPRG) + controls | numbers in `docs/studies/new_spherical_methods_bakeoff.md` |
| `landmark_genetic_search.py` | Five genetic generations over 4 geometries × 4 drifts, then a fresh-seed holdout | `logs/landmark_genetic_search.log`, `results/json/landmark_genetic_search_results.json` |
| `landmark_genetic_holdout_baselines.py` | Recomputes the three held-out baselines only | `logs/landmark_genetic_holdout_baselines.log`, `results/json/landmark_genetic_holdout_baselines.json` |
| `sphere_stability_cpu_genetic.py` | **Unified runner**: all 15 methods on one challenge, metric-logic controls (duplicate, rotation, collapse, noise dose), raw replay, then 5 GA generations + per-config replay hashes | `logs/sphere_stability_cpu_genetic.log` (`…_replay.log` is an identical fresh-process rerun), `results/json/sphere_stability_cpu_genetic_results.json` |

**Missing / known gaps:** there is no `spherical_landmark_round8.py` (only its log survives);
round 18 produced no log (its two identical JSONs are the record); `_round4.log` must never be cited.

## Running locally

Five scripts hard-code `/home/user/...` paths from the sandbox they were written in
(`sphere_stability_cpu_genetic.py` `runpy`s `/home/user/landmark_15_method_screen.py`, and several
write results to `/home/user/`). Two ways to run them unchanged:

```bash
pip install numpy scipy
bash code/run_local.sh landmark_15_method_screen      # or any script name without .py
```

`run_local.sh` symlinks every script into `/home/user` and runs from there, so results land in
`/home/user/` exactly as the recorded logs expect. Alternatively run from this folder directly
(`python3 landmark_15_method_screen.py`) for the scripts that only print.

**Fresh rerun check in this workspace (2026-12-19, NumPy 2.4.6 / SciPy 1.17.1):**
`landmark_15_method_screen.py` reproduced `logs/sphere_stability_proxy_audit.log` character-for-character.
`sphere_stability_cpu_genetic.py` reproduced every metric to ≤1e-15 and the same ranking, but 6 of 10
per-config `output_sha256` values differ (last-digit float noise from a different NumPy/LAPACK build).
Interpretation: geometry is reproducible across environments, **bitwise identity is not** — it is
pinned to the exact library build, which is exactly the caveat the protocol requires us to state.
Details: `docs/audits/2026-12-19_repo_reorg_and_replay_audit.md`.
