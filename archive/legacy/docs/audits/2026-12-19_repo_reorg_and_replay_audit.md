# Audit — repository reorganisation, archive unpacking and replay re-check

**Date:** 2026-12-19 · **Scope:** housekeeping + verification only. No protocol rule was changed, no
new experiment was designed, no genetic cycle was started, no historical number was edited.

## 1. What was unpacked and deleted

The upload arrived as `Archive.zip` (14,254,948 B) containing three real files plus macOS junk, and
one of those three was itself a nested archive with a misleading `.md.zip` suffix:

```
Archive.zip
├── SEEDED_SPHERE_EMBEDDINGS_AGENT_HANDOFF.md       20,921 B
├── ALL_EXPERIMENT_RESULTS.md                      14,135,437 B
├── ALL_EXPERIMENTS_EVIDENCE_CODE_AND_PREVIOUS_PAPER.md.zip   12,130,467 B
│   └── ALL_EXPERIMENTS_EVIDENCE_CODE_AND_PREVIOUS_PAPER.md   52,492,400 B
└── __MACOSX/…                                       (resource forks, discarded)
```

Both archives were unpacked, `__MACOSX/` was discarded, the nested `.md.zip` was unpacked to its
`.md` payload, and **both original zip files were deleted** as instructed. The `project_files/`
folder (77 loose files) was re-organised into `docs/`, `code/`, `logs/`, `results/`.

Nothing was lost: the eight sub-collections now hold 13 docs, 27 scripts (26 experiment scripts +
this folder's `run_local.sh`), 33 logs, 7 result files and the 2 dossiers.

## 2. Where things went

| Was | Now |
|---|---|
| `project_files/*.md` protocol/history/studies/addenda | `docs/protocol`, `docs/history`, `docs/studies`, `docs/addenda` |
| `project_files/*.py` (26) | `code/` (kept flat — modules import each other by bare name) |
| `project_files/*.log` (33) | `logs/` (archived stdout, untouched) |
| `project_files/*.json`, `*.csv` | `results/json`, `results/csv` |
| `Archive.zip → SEEDED_…_HANDOFF.md` | `docs/handoff/` |
| `Archive.zip →` the two consolidated dossiers | `archive/dossier/` (64 MB, Git-ignored by size) |
| `Archive.zip`, nested `.md.zip` | deleted |

SHA-256 of the two dossiers, recorded here so their integrity survives the deleted zips:

- `ALL_EXPERIMENTS_EVIDENCE_CODE_AND_PREVIOUS_PAPER.md` — `a3d914cd1b0c005f40c337ba5319e440ecd83b95aaeaf4f914ab092101266b82`
- `ALL_EXPERIMENT_RESULTS.md` — `51a0142b643eedbb9221355bdf134e650233f0bbd6608138190e0c9fc8657a61`
- `SEEDED_SPHERE_EMBEDDINGS_AGENT_HANDOFF.md` — `04f2a22f71a4cfa6f4662e1521da4c0dcde617361dff227bab7a42b56b44b214`

Duplicates found and deliberately **kept** (they are evidence, not clutter):
`adaptive_landmark_test_v3.log` ≡ `v4.log`; `landmark_round3.log` ≡ `round3_2026.log`;
`replay_a.json` ≡ `replay_b.json` (round 18's two fresh processes agreeing);
`sphere_stability_cpu_genetic.log` ≡ `sphere_stability_cpu_genetic_replay.log`.

## 3. Replay re-check performed in this workspace

Environment differs from the archived runs: archived NumPy 2.3.5 / SciPy 1.17.0 → here NumPy 2.4.6 /
SciPy 1.17.1 (no PyTorch, as before).

1. **`landmark_15_method_screen.py`** re-run from `code/`: output is **character-for-character
   identical** to `logs/sphere_stability_proxy_audit.log`, including the raw baseline
   `PIP 1.6215926835684429`, `ρ 0.2894328536836247`, `J@10 0.1709821428571429`. Confirms the
   archived 15-method table and `docs/studies/landmark_15_method_results.md` are reproducible.
2. **`sphere_stability_cpu_genetic.py`** re-run: identical metric-logic controls, identical raw
   baseline, identical eligible/utility ranking in every generation, identical G5 survivors, all
   metric values agreeing with the archived JSON to ≤1e-15. **However 6 of the 10 per-config
   `output_sha256` values differ** (e.g. `init_population_exact_replay[2]`,
   `gen5_survivors_exact_replay[0,3,4]`), because last-digit float differences from a different
   NumPy/LAPACK build propagate into the hashed bytes.

   Interpretation (consistent with the protocol's own caveat, not a contradiction of it): the
   *same-process / same-environment* `exact_array_match` claims in the archived JSON still hold and
   are unaffected — they were computed within one process. What this re-run adds is the missing
   cross-environment datum: **geometry reproduces to ~1e-15 across library builds, bitwise hashes do
   not.** Any future claim of bitwise replay must therefore pin the exact wheel/LAPACK build, exactly
   as `docs/protocol/sphere_geometry_stability_master_protocol.md` §2.4 already demands.

No files under `logs/` or `results/` were modified; the re-runs wrote only to `/home/user/` (outside
this repository), which is where the scripts have always written.

## 4. Files created (navigation only, no evidence)

- `README.md` — what the project is, what is established, what is blocked, layout.
- `MAP.md` — the map + rulebook: reading ritual, content map, the five arms, fixed metrics, honesty
  rules, report table, genetic loop, prompt library, skills, do-not list.
- `code/README.md` — script → log/result index, known gaps, how to run.
- `code/run_local.sh` — run an archived script unchanged despite its hard-coded `/home/user` paths.
- `.gitignore` — keeps the 64 MB dossiers and Python caches out of Git.
- this note.

## 5. Not done (deliberately)

- No encoder code was invented, and no proxy was promoted to "encoder evidence".
- No genetic cycle, no new candidate, no re-ranking of the active top five.
- No edit to `docs/history/landmark_algorithm_history.md`, any protocol rule, any log or any result.
  The protocol received exactly one appended, dated status block (its own established convention)
  that points here; no existing sentence in it was changed.
