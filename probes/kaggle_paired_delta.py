"""Paired run-bootstrap of the Kaggle encoder run (2026-12-19, `quick`, MiniLM, 3 datasets).

WHY PAIRED
  Every arm is evaluated on the *same* six encoder runs, so the arms are not independent samples. The
  honest test of "arm X differs from raw" resamples runs once and evaluates both arms on the same
  resample, then looks at the distribution of the difference. Comparing two marginal confidence
  intervals is the wrong test and is deliberately not what this script does.

WHAT IT WRITES
  results/tables/kaggle_encoder_paired_delta.csv  — per dataset and pooled Δ = PIP(arm) − PIP(raw).
  Δ < 0 means the arm is *more* stable than the fine-tuned encoder as it is.

INPUT
  results/raw/kaggle_encoder_all.json  (the `pip_matrix` of every arm, per dataset).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "results" / "json" / "kaggle_encoder_all.json"
OUT = ROOT / "results" / "csv" / "kaggle_encoder_paired_delta.csv"
N_BOOT, SEED = 5000, 20260101
BASELINE = "raw"


def load():
    d = json.loads(SRC.read_text())
    keys = sorted(d["arms"])
    mats = {k: {a: np.asarray(v["stability"]["pip_matrix"], float) for a, v in d["arms"][k].items()}
            for k in keys}
    return d, keys, mats


def tri(D, idx):
    """Upper-triangle pair values of the submatrix induced by the resampled run list `idx`."""
    return D[np.ix_(idx, idx)][np.triu_indices(len(idx), 1)]


def boot_delta(Da, Db, n=N_BOOT, seed=SEED):
    """Resample runs once, score both arms on the same resample, return the mean Δ and its 95 % CI."""
    N = Da.shape[0]
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n):
        idx = rng.choice(N, N, replace=True)
        if len(set(idx.tolist())) < 2:
            continue
        vals.append(float(tri(Da, idx).mean() - tri(Db, idx).mean()))
    v = np.asarray(vals)
    return float(v.mean()), float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))


def main():
    d, keys, mats = load()
    arms = [a for a in d["arms"][keys[0]] if a != BASELINE]
    rows, rng = [], np.random.default_rng(SEED + 1)
    for arm in arms:
        per_ds = {k: boot_delta(mats[k][arm], mats[k][BASELINE]) for k in keys}
        pooled_point = float(np.mean([v[0] for v in per_ds.values()]))
        # pooled interval: resample runs inside each dataset independently, average the three deltas
        draws = []
        for _ in range(1000):
            ds_draws = []
            for k in keys:
                Da, Db = mats[k][arm], mats[k][BASELINE]
                N = Da.shape[0]
                idx = rng.choice(N, N, replace=True)
                if len(set(idx.tolist())) < 2:
                    continue
                ds_draws.append(float(tri(Da, idx).mean() - tri(Db, idx).mean()))
            if ds_draws:
                draws.append(float(np.mean(ds_draws)))
        lo, hi = float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))
        for k in keys:
            m, a, b = per_ds[k]
            rows.append({"dataset": k.split("|")[0], "arm": arm, "delta_pip": round(m, 5),
                         "ci_lo": round(a, 5), "ci_hi": round(b, 5),
                         "pip_arm": round(float(mats[k][arm][np.triu_indices(6, 1)].mean()), 5),
                         "pip_raw": round(float(mats[k][BASELINE][np.triu_indices(6, 1)].mean()), 5)})
        rows.append({"dataset": "POOLED", "arm": arm, "delta_pip": round(pooled_point, 5),
                     "ci_lo": round(lo, 5), "ci_hi": round(hi, 5),
                     "pip_arm": round(float(np.mean([np.mean(mats[k][arm][np.triu_indices(6, 1)])
                                                     for k in keys])), 5),
                     "pip_raw": round(float(np.mean([np.mean(mats[k][BASELINE][np.triu_indices(6, 1)])
                                                      for k in keys])), 5)})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    import csv
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{'arm':14s} {'pooled Δ':>9s}  {'95 % CI':>20s}   per dataset Δ")
    for arm in arms:
        r = [x for x in rows if x["arm"] == arm]
        pool = [x for x in r if x["dataset"] == "POOLED"][0]
        per = " ".join(f"{x['dataset']} {x['delta_pip']:+.3f}" for x in r if x["dataset"] != "POOLED")
        print(f"{arm:14s} {pool['delta_pip']:+.4f}  [{pool['ci_lo']:+.3f}, {pool['ci_hi']:+.3f}]"
              f"   {per}")
    print(f"\nwritten: {OUT.relative_to(ROOT)}  ({len(rows)} rows)")


if __name__ == "__main__":
    main()
