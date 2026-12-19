

## User clarification and history audit (2026-12-19)
User clarified that future notes/constraints about candidate methods apply to **new methods only**; continue the ordinary genetic-search cycles when asked to resume, rather than treating notes as a reason to stop the process. Before every future work block, reread this history and `landmark_genetic_workflow.md`. Current instruction for this turn: do not continue any genetic cycles; audit prior history for potentially excluded methods and retest those if warranted. Reporting tables must include a distinct same-data/run stability column, separate from independent-seed/data robustness and geometry fidelity.

### Audit for prior methods excluded from genetic pool
The five-generation population did not include the strongest prior standalone pipeline exactly: Round 14's joint FPS+pivot order + calibration CV count + calibration spectral-power gate, nor Round 19's guarded pivot+CV+power. These were excluded due to encoding simplification (the genetic candidate vocabulary did not represent the joint selector / exact calibration gate), not because evidence showed them inferior. This is an omission from the evolutionary search, not a historical result to erase.

These archived methods already have prior matched tests and should be included as archived comparators in the next properly designed non-search audit / future search candidate pool:
- Round 14 exact pipeline: 20 seeds per each of 16 morphology×drift cells, own benchmark generation. It improved several mixture means but gate backed off often on vMF/outliers; not a universal safe win.
- Round 19 guarded pivot pipeline: 30 paired seeds per cell against raw and selector baselines; mixture gains but vMF rank/neighborhood/fidelity/class regressions. It was not tested on the genetic-search runner's exact holdout, so do not compare its summary numbers directly to genetic holdout rows.

No new genetic cycle or re-evaluation run was performed during this audit. The existing evidence is sufficient to identify these as omitted candidates requiring inclusion in a future matched comparison; it is not sufficient to assign them an apples-to-apples rank against the genetic holdout.

### Same-data repeatability vs independent-seed robustness
Round 18 tested two fresh processes on identical synthetic inputs/configuration and found matching SHA-256 hashes for raw, pivot, custom hybrid, and fixed-seed random outputs. Thus those implementations replayed deterministically in this NumPy proxy. The raw baseline was **not unstable** on identical data/settings in that test; it was exactly repeatable, like deterministic candidate implementations. This does not answer whether a real stochastic encoder's outputs vary across repeated training runs. Independent-seed results elsewhere measure robustness/consistency across newly generated datasets, not same-input replay. Future tables must report these axes separately and mark “not measured” where applicable; don't use the phrase “baseline not stable” absent repeated stochastic encoder evidence.

### Future table requirement
Add columns: measured rank; method (baseline/candidate); plain-language steps; paired evidence; **same-data/same-settings repeatability** (e.g. exact replay hashes/metric variation); independent-seed/changed-data robustness; evidence scope. Do not equate deterministic replay with geometry advantage. Baselines stay ranked by evidence and must not be forced below candidates.
