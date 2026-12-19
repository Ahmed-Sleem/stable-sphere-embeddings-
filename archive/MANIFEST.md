# ARCHIVE MANIFEST

Material removed from the live project on **2026-12-19** during the cleanup that followed the shift to
the new direction (two tests, baselines first, method paper). Nothing was deleted: everything is under
`archive/legacy/`, **tracked in Git** (1.2 MB total — cheap enough to keep, and the only way an archive
actually survives). Originals were moved with `git mv`, so history follows the file.

## Incident (recorded because it changed the design)

The first version of this cleanup put `archive/legacy/` **outside Git** (`.gitignore`), on the reasoning
that the 64 MB dossier is handled the same way. That was wrong: an untracked directory is not part of the
repository state, so when the workspace was recreated for the next session **the archive was gone** — the
manifest pointed at 64 files that no longer existed. They were restored from commit
`4d59e7c774a71b399c7bdc1911957204e475bf01` (where they still lived at their original paths) and are now
tracked. Two lessons, both now rules:

1. **Archive inside Git** when it is small. Size is the only reason to keep anything out, and 1.2 MB is
   not a size problem.
2. **A recovery instruction is a claim.** It was never tested until it failed. The test is now: clone the
   repo fresh and check that every path the manifest names exists.

## Why these files left the live tree

1. They describe **method families that are closed** (landmark/Nyström/spectral post-processing that
   never beat the raw sphere), and keeping them at the top level made the project look like it was still
   about those methods.
2. They **contradicted** the current direction (older protocols ranked post-processing candidates as
   "methods"; the current protocol forbids a post-processing-only candidate from advancing).
3. They were **duplicates or superseded summaries** (three protocol/master files, five addenda, two
   handoff documents, three study memos).

Their content is preserved in condensed, current form:
`docs/history/PRIOR_EVIDENCE.md` (rounds, screens, genetic blocks, closed families),
`docs/records/REPLAY_AUDIT.md` (the reproducibility audit),
`docs/protocol/PROTOCOL.md` (all still-binding rules and numbers).

## docs/ → archive/legacy/docs/

| Moved | Path |
|---|---|
| Rounds 1–20 history, rolling top-5, GA blocks (307 L, append-only original) | `legacy/docs/history/landmark_algorithm_history.md` |
| 3 study memos (seeded-generator screen, 5-method bake-off, 15-method results) | `legacy/docs/studies/` |
| 3 superseded protocol files (`sphere_geometry_stability_master_protocol.md`, `sphere_stability_master_protocol.md`, `landmark_genetic_workflow.md`) | `legacy/docs/protocol/` |
| 2 handoff documents (previous agent handoff, older bundle README) | `legacy/docs/handoff/` |
| 5 addenda | `legacy/docs/addenda/` |
| Reorg + replay audit note | `legacy/docs/audits/2026-12-19_repo_reorg_and_replay_audit.md` |

## code/ → archive/legacy/code/ (18 scripts)

Round 4–7, 9, 11–13, 15–20 scripts · `adaptive_landmark_consensus_test.py` ·
`landmark_consensus_round3.py` · `landmark_algorithm_rounds.py` · `new_method_cpu_bakeoff.py`

**Kept in `code/`** (frozen, reproducibility only, do not extend): `landmark_genetic_search.py`,
`landmark_genetic_holdout_baselines.py`, `spherical_landmark_round10.py`, `spherical_landmark_round14.py`
— they reproduce the holdout table still cited in `PROTOCOL.md` §10.

## logs/ → archive/legacy/logs/ (28 files)

All round logs, the consensus/adaptive logs, the GA log, the duplicate log pairs
(`adaptive_landmark_test_v3/v4`, `landmark_round3`/`round3_2026`, `replay_a`/`replay_b`,
`sphere_stability_cpu_genetic`/`_replay`) and the invalid `spherical_round4.log`.

**Kept**: `sphere_stability_cpu_genetic.log`, `sphere_stability_cpu_genetic_replay.log`,
`sphere_stability_proxy_audit.log`, `landmark_screen.log`, `landmark_genetic_holdout_baselines.log` —
the five logs the surviving code produces or that this project still cites.

## results/ → archive/legacy/results/ (3 files)

`json/landmark_genetic_search_results.json`, `csv/spherical_round15_perseed.csv`,
`csv/spherical_round19_perseed.csv` (closed families).

**Kept**: `json/sphere_stability_cpu_genetic_results.json`, `json/landmark_genetic_holdout_baselines.json`,
`json/replay_a.json`, `json/replay_b.json`.

## How to recover anything

```bash
git log --follow archive/legacy/docs/history/landmark_algorithm_history.md   # full history
cp archive/legacy/<path> <destination>                                       # files are tracked
git show 4d59e7c:<original/path>                                             # the pre-cleanup original
```

If a file is needed back in the live project, it must be **rewritten to the current protocol first** —
restoring it unchanged would re-introduce a family this cleanup closed.
