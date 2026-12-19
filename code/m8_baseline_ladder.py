"""The full baseline ladder on the holdout: all 21 catalogue rows plus SPEX, ranked.

The paper's headline comparison is against the single strongest baseline (B19, the prior-art combination).
A reviewer is entitled to ask about the other twenty. This puts every one of them on the same seed set, the
same budget and the same guardrails, and inserts the method into the ranking.

Writes logs/m8_baseline_ladder.log · results/csv/m8_baseline_ladder.csv ·
       results/json/m8_baseline_ladder.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
import stability_lab as L  # noqa: E402
from m3_baselines import baseline_slate, landmark, m1_anchor  # noqa: E402
from m4_campaign import Tee  # noqa: E402

CSV, JSON, LOGS = ROOT / "results" / "csv", ROOT / "results" / "json", ROOT / "logs"

SPEX = dict(steps=1, heads=6, init="pca", ema=0.8, view_consistency=2.0,
            gram_clip=10, spectrum_mode="frame")


def main() -> None:
    tee = Tee(LOGS / "m8_baseline_ladder.log")
    sys.stdout = tee
    print("=" * 108)
    print("BASELINE LADDER — all 21 catalogue rows and SPEX, holdout seeds 900-907, budget 6")
    print("=" * 108)

    seeds = L.HOLDOUT_SEEDS
    worlds = {f: L.World(f) for f in L.FAMILIES}
    base_raw = L.Genome(name="B01_raw")
    rows_out = []

    def add(name, note, rows):
        s = {k: float(np.mean([r[k] for r in rows])) for k in rows[0] if k != "family"}
        s["method"] = name
        s["note"] = note
        s["rank_min_family"] = float(min(r["effective_rank"] for r in rows))
        rows_out.append(s)

    for name, g, note in baseline_slate():
        if name == "B00_m1_anchor":
            res = m1_anchor(worlds)
            keys = ("pip", "rho", "jaccard@10", "overlap@10", "second_order_cosine@10",
                    "stable_core@10", "class_nn_purity", "fidelity", "effective_rank",
                    "hubness_skew@10")
            rows = [{**{k: r[k] for k in keys if k in r}, "family": r["family"],
                     "effective_rank": r["effective_rank"]} for r in res["rows"]]
        elif name.startswith(("B06", "B07")):
            how = "random" if name.startswith("B06") else "central"
            rows = []
            for fam, w in worlds.items():
                runs = [landmark(w.run(s, base_raw), how, seed=0) for s in seeds]
                pairs = [L.pair_metrics(runs[i], runs[j], w.G_ref)
                         for i in range(len(runs)) for j in range(i + 1, len(runs))]
                qs = [L.quality(Z, w.labels, w.G_ref) for Z in runs]
                rows.append({"family": fam,
                             **{k: float(np.mean([p[k] for p in pairs]))
                                for k in ("pip", "rho", "jaccard@10", "overlap@10",
                                          "second_order_cosine@10", "stable_core@10")},
                             **{k: float(np.mean([q[k] for q in qs]))
                                for k in ("class_nn_purity", "fidelity", "effective_rank",
                                          "hubness_skew@10")}})
        else:
            rows = L.evaluate(g, worlds, seeds=seeds, floor=False)["rows"]
        add(name, note, rows)

    add("**SPEX**", "the method under test", L.evaluate(L.Genome(name="SPEX", **SPEX),
                                                       worlds, seeds=seeds, floor=False)["rows"])

    raw = next(r for r in rows_out if r["method"] == "B01_raw")
    rows_out.sort(key=lambda r: r["pip"])
    print(f"\n{'rk':<4}{'method':<24}{'PIP':>8}{'vs raw':>8}{'rho':>8}{'J@10':>8}{'classNN':>9}"
          f"{'fid':>7}{'rank':>6}{'rmin':>6}")
    for i, r in enumerate(rows_out, 1):
        print(f"{i:<4}{r['method']:<24}{r['pip']:>8.4f}{100 * (raw['pip'] - r['pip']) / raw['pip']:>7.1f}%"
              f"{r['rho']:>8.4f}{r['jaccard@10']:>8.4f}{r['class_nn_purity']:>9.4f}"
              f"{r['fidelity']:>7.3f}{r['effective_rank']:>6.2f}{r['rank_min_family']:>6.2f}")

    pos = next(i for i, r in enumerate(rows_out, 1) if r["method"] == "**SPEX**")
    print(f"\nSPEX is rank {pos} of {len(rows_out)}; "
          f"{len(rows_out) - pos} baselines are worse, {pos - 1} better.")
    (JSON / "m8_baseline_ladder.json").write_text(json.dumps(rows_out, indent=1, default=float),
                                                 encoding="utf-8")
    keys = ["method", "pip", "rho", "jaccard@10", "class_nn_purity", "fidelity", "effective_rank",
            "rank_min_family", "note"]
    lines = [",".join(keys)]
    for r in rows_out:
        lines.append(",".join([f"\"{r['method']}\""] +
                              [f"{r.get(k, float('nan')):.6g}" for k in keys[1:-1]] +
                              [f"\"{r.get('note', '')}\""]))
    (CSV / "m8_baseline_ladder.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {CSV / 'm8_baseline_ladder.csv'} · {JSON / 'm8_baseline_ladder.json'} · "
          f"{LOGS / 'm8_baseline_ladder.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
