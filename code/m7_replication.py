"""Replication of SPEX over twelve independent data draws.

The paper's weakest number is that one of five data draws was worse than the prior-art combination. Five
draws is not enough to say whether that is a 20 % failure rate or a 5 % one, and the headline gain should
be an average, not the best draw. This script runs twelve draws with the method frozen, and reports the
paired distribution rather than one seed's number.

Search seeds only (100-107). The holdout was opened once already and is not re-opened here: this is a
robustness measurement, not a selection.

Writes logs/m7_replication.log · results/csv/m7_replication.csv · results/json/m7_replication.json
"""
from __future__ import annotations

import json
import statistics as st
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
import stability_lab as L  # noqa: E402
from m4_campaign import Tee  # noqa: E402

CSV, JSON, LOGS = ROOT / "results" / "csv", ROOT / "results" / "json", ROOT / "logs"

DRAWS = (31, 37, 41, 43, 47, 51, 53, 59, 61, 67, 71, 73)
BASE = dict(steps=1, heads=6, init="pca", ema=0.8, view_consistency=2.0)
METHODS = {
    "raw": dict(steps=6),
    "prior-art combo": dict(steps=6, init="pca", ema=0.8),
    "6 heads (cycle 1)": BASE,
    "clip 10 only": {**BASE, "gram_clip": 10},
    "SPEX (r=10)": {**BASE, "gram_clip": 10, "spectrum_mode": "frame"},
    "SPEX (r=11)": {**BASE, "gram_clip": 11, "spectrum_mode": "frame"},
    "SPEX (r=9)": {**BASE, "gram_clip": 9, "spectrum_mode": "frame"},
}


def main() -> None:
    tee = Tee(LOGS / "m7_replication.log")
    sys.stdout = tee
    print("=" * 104)
    print("REPLICATION — SPEX frozen, twelve independent data draws, search seeds 100-107")
    print("=" * 104)

    rows = []
    print(f"\n{'draw':<6}" + "".join(f"{k[:14]:>15}" for k in METHODS))
    for ds in DRAWS:
        L.DATA_SEED = ds
        worlds = {f: L.World(f) for f in L.FAMILIES}
        rec = {"draw": ds}
        for name, kw in METHODS.items():
            g = L.Genome(name=f"{name.replace(' ', '_')}@{ds}", **kw)
            s = L.summarise(L.evaluate(g, worlds, seeds=L.SEARCH_SEEDS, floor=True))
            rec[name] = s["pip"]
            rec[name + "_rmin"] = s["rank_min_family"]
            rec[name + "_cnn"] = s["class_nn_purity"]
            rec[name + "_rank"] = s["effective_rank"]
        rows.append(rec)
        print(f"{ds:<6}" + "".join(f"{rec[k]:>15.4f}" for k in METHODS))

    # ---------------------------------------------------------------- paired summary
    print(f"\n{'method':<20}{'mean':>9}{'median':>9}{'min':>9}{'max':>9}{'wins vs combo':>15}"
          f"{'rank ok (of 12)':>17}")
    summary = {}
    for name in METHODS:
        v = [r[name] for r in rows]
        wins = sum(1 for r in rows if r[name] < r["prior-art combo"] - 1e-12)
        rmin_ok = sum(1 for r in rows
                      if r[name + "_rmin"] >= 0.75 * r["raw_rmin"])
        summary[name] = {"mean": st.mean(v), "median": st.median(v), "min": min(v), "max": max(v),
                         "wins_vs_combo": wins, "rank_ok": rmin_ok,
                         "gains": [(r["prior-art combo"] - r[name]) / r["prior-art combo"]
                                   for r in rows]}
        print(f"{name:<20}{st.mean(v):>9.4f}{st.median(v):>9.4f}{min(v):>9.4f}{max(v):>9.4f}"
              f"{wins:>10}/{len(rows):<4}{rmin_ok:>12}/{len(rows):<4}")

    print(f"\nPaired gain vs the prior-art combination, per draw:")
    print(f"{'draw':<6}{'combo':>9}{'SPEX r=10':>11}{'gain':>9}{'SPEX r=11':>11}{'gain':>9}")
    gains10, gains11 = [], []
    for r in rows:
        g10 = (r["prior-art combo"] - r["SPEX (r=10)"]) / r["prior-art combo"]
        g11 = (r["prior-art combo"] - r["SPEX (r=11)"]) / r["prior-art combo"]
        gains10.append(g10)
        gains11.append(g11)
        print(f"{r['draw']:<6}{r['prior-art combo']:>9.4f}{r['SPEX (r=10)']:>11.4f}"
              f"{100 * g10:>8.1f}%{r['SPEX (r=11)']:>11.4f}{100 * g11:>8.1f}%")
    print(f"\nmean gain r=10: {100 * st.mean(gains10):.1f}%  (median {100 * st.median(gains10):.1f}%, "
          f"worst {100 * min(gains10):.1f}%, best {100 * max(gains10):.1f}%)")
    print(f"mean gain r=11: {100 * st.mean(gains11):.1f}%  (median {100 * st.median(gains11):.1f}%, "
          f"worst {100 * min(gains11):.1f}%, best {100 * max(gains11):.1f}%)")
    print(f"draws where SPEX r=10 beats the combination: "
          f"{sum(1 for g in gains10 if g > 0)}/{len(DRAWS)}")
    print(f"draws where SPEX r=11 beats the combination: "
          f"{sum(1 for g in gains11 if g > 0)}/{len(DRAWS)}")

    (JSON / "m7_replication.json").write_text(
        json.dumps({"draws": list(DRAWS), "rows": rows, "summary": summary}, indent=1, default=float),
        encoding="utf-8")
    keys = list(METHODS)
    lines = [",".join(["draw"] + keys)]
    for r in rows:
        lines.append(",".join([str(r["draw"])] + [f"{r[k]:.6g}" for k in keys]))
    (CSV / "m7_replication.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {CSV / 'm7_replication.csv'} · {JSON / 'm7_replication.json'} · "
          f"{LOGS / 'm7_replication.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
