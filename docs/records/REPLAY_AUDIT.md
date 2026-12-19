# REPLAY AUDIT — what reproduces, and what does not

Consolidated from the reorg/replay audit note, original at
`archive/legacy/docs/audits/2026-12-19_repo_reorg_and_replay_audit.md`.
Two scripts were re-run in a **new** environment (NumPy 2.4.6 / SciPy 1.17.1) against logs produced in
an **older** one (NumPy 2.3.5 / SciPy 1.17.0). This is the project's only direct measurement of its own
numerical noise floor, and it is why bitwise claims are forbidden.

| Script | Result |
|---|---|
| `landmark_15_method_screen.py` | output **character-for-character identical** to `logs/sphere_stability_proxy_audit.log`, including raw baseline PIP `1.6215926835684429`, ρ `0.2894328536836247`, J@10 `0.1709821428571429` |
| `sphere_stability_cpu_genetic.py` | **every metric reproduced to ≤ 1e-15**, same eligibility/utility ranking, same G5 survivors — but **6 of 10 per-config `output_sha256` values differ** |

## The conclusion that became a protocol rule

> Geometry reproduces across library builds; **bitwise hashes do not**.

Consequences now binding (`PROTOCOL.md` §2, `BENCHMARKS_AND_METRICS.md` §7):
1. Bitwise equality is claimed only inside one pinned environment, and only with the environment block.
2. Cross-seed / replay claims are made on the metric level (T1: statistical replay against the measured
   floor), never on hashes alone.
3. Any future "exact replay" claim must state the interpreter, NumPy/SciPy/BLAS build and hardware.

## What this audit did **not** establish

- It says nothing about a trained encoder — both scripts are CPU synthetic post-processing.
- It does not measure the same-seed noise floor of a GPU run (unreachable until A1 is closed).
- The historical SciFact pair (ρ `0.9999993396923914`, max |ΔGram| `2.4455785751342773e-4`) is a single
  same-seed configuration and is not a floor estimate.
