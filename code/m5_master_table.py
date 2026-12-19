"""One table, every number, both seed sets — the deliverable table for cycle 2.

Evaluates a fixed list of rows (baselines, cycle-1 winners, cycle-2 winners) on the search seeds and on
the holdout, and reports guardrail status on each. Nothing here selects anything: the rows are fixed by
name so the table cannot be tuned after the fact.

Writes results/csv/m5_master_table.csv · results/json/m5_master_table.json · logs/m5_master_table.log
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
import stability_lab as L  # noqa: E402
from m4_campaign import Tee  # noqa: E402

CSV, JSON, LOGS = ROOT / "results" / "csv", ROOT / "results" / "json", ROOT / "logs"

ROWS = [
    # (label, kind, genome kwargs, note)
    ("raw sphere", "baseline", {}, "6 steps, 1 head, nothing else"),
    ("data-frame init", "baseline", {"init": "pca"}, "prior art"),
    ("data-frame init + EMA", "baseline", {"init": "pca", "ema": 0.8}, "prior-art combination (the bar)"),
    ("+ two-view consistency", "cycle-1", {"init": "pca", "ema": 0.8, "view_consistency": 2.0},
     "same compute, one head"),
    ("6 heads x 1 step", "cycle-1", {"init": "pca", "ema": 0.8, "view_consistency": 2.0,
                                     "heads": 6, "steps": 1}, "cycle-1 winner family"),
    ("6 heads + gram-mean agg", "cycle-2", {"init": "pca", "ema": 0.8, "view_consistency": 2.0,
                                            "heads": 6, "steps": 1, "head_agg": "gram_mean"},
     "average the Grams, re-embed by MDS"),
    ("6 heads + eigen-clip 11", "cycle-2", {"init": "pca", "ema": 0.8, "view_consistency": 2.0,
                                            "heads": 6, "steps": 1, "gram_clip": 11},
     "cycle-2 winner"),
    ("6 heads + eigen-clip 10", "cycle-2", {"init": "pca", "ema": 0.8, "view_consistency": 2.0,
                                            "heads": 6, "steps": 1, "gram_clip": 10},
     "stronger clip"),
    ("1 head x 6 steps + clip 11", "cycle-2-safe",
     {"init": "pca", "ema": 0.8, "view_consistency": 2.0, "gram_clip": 11},
     "keeps effective rank: the conservative variant"),
    ("every seed source removed", "floor", {"init": "pca", "batch": 144, "deterministic_dropout": True},
     "reference ceiling of the world"),
]


def main() -> None:
    tee = Tee(LOGS / "m5_master_table.log")
    sys.stdout = tee
    print("=" * 118)
    print("MASTER TABLE — all numbers on one screen. CPU proxy, not encoder evidence.")
    print("=" * 118)

    out = []
    for seeds_name, seeds in (("search", L.SEARCH_SEEDS), ("holdout", L.HOLDOUT_SEEDS)):
        worlds = {f: L.World(f) for f in L.FAMILIES}
        raw_res = L.evaluate(L.Genome(name="raw@%s" % seeds_name), worlds, seeds=seeds, floor=False)
        raw = L.summarise(raw_res)
        raw_by_family = {r["family"]: r for r in raw_res["rows"]}
        for label, kind, kw, note in ROWS:
            g = L.Genome(name=f"{label}@{seeds_name}".replace(" ", "_").replace("+", ""), **kw)
            res = L.evaluate(g, worlds, seeds=seeds, floor=True)
            s = L.summarise(res)
            checks = {"rank": True, "class_nn": True, "fidelity": True, "rho": True, "hubness": True}
            for r in res["rows"]:
                b = raw_by_family[r["family"]]
                checks["rank"] &= r["effective_rank"] >= 0.75 * b["effective_rank"]
                checks["class_nn"] &= r["class_nn_purity"] >= b["class_nn_purity"] - 0.03
                checks["fidelity"] &= r["fidelity"] <= b["fidelity"] + 0.05
                checks["rho"] &= r["rho"] >= b["rho"] - 0.01
                checks["hubness"] &= r["hubness_skew@10"] <= b["hubness_skew@10"] + 0.15
            out.append({"seeds": seeds_name, "method": label, "kind": kind, "work": L.work(g),
                        "pip": s["pip"], "rho": s["rho"], "jaccard10": s["jaccard@10"],
                        "class_nn": s["class_nn_purity"], "fidelity": s["fidelity"],
                        "rank": s["effective_rank"], "rank_min": s["rank_min_family"],
                        "hubness": s["hubness_skew@10"], "w_paths": s.get("w_paths", float("nan")),
                        "gain_vs_raw": (raw["pip"] - s["pip"]) / raw["pip"],
                        "guardrails": all(checks.values()),
                        "failed": [k for k, v in checks.items() if not v], "note": note})

    for seeds_name in ("search", "holdout"):
        rows = [r for r in out if r["seeds"] == seeds_name]
        base = next(r for r in rows if r["method"] == "raw sphere")["pip"]
        combo = next(r for r in rows if r["method"] == "data-frame init + EMA")["pip"]
        print(f"\n--- {seeds_name.upper()} seeds · raw {base:.4f} · prior-art combo {combo:.4f}")
        print(f"{'method':<28}{'wk':>4}{'PIP':>8}{'vs raw':>9}{'vs combo':>10}{'rho':>8}{'J@10':>8}"
              f"{'classNN':>9}{'fid':>7}{'rank':>6}{'rmin':>6}{'guard':>6}")
        for r in rows:
            print(f"{r['method']:<28}{r['work']:>4}{r['pip']:>8.4f}"
                  f"{100 * (base - r['pip']) / base:>8.1f}%{100 * (combo - r['pip']) / combo:>9.1f}%"
                  f"{r['rho']:>8.4f}{r['jaccard10']:>8.4f}{r['class_nn']:>9.4f}{r['fidelity']:>7.3f}"
                  f"{r['rank']:>6.2f}{r['rank_min']:>6.2f}"
                  f"{('ok' if r['guardrails'] else 'FAIL:' + ','.join(r['failed'])):>6}")

    (JSON / "m5_master_table.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    cols = ["seeds", "method", "kind", "work", "pip", "rho", "jaccard10", "class_nn", "fidelity",
            "rank", "rank_min", "hubness", "w_paths", "gain_vs_raw", "guardrails", "failed", "note"]
    lines = [",".join(cols)]
    for r in out:
        lines.append(",".join([f"\"{r['seeds']}\"", f"\"{r['method']}\"", f"\"{r['kind']}\"", str(r["work"])] +
                              [f"{r[c]:.6g}" for c in cols[4:13]] +
                              [f"{r['gain_vs_raw']:.4g}", str(r["guardrails"]),
                               f"\"{'|'.join(r['failed'])}\"", f"\"{r['note']}\""]))
    (CSV / "m5_master_table.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {CSV / 'm5_master_table.csv'} · {JSON / 'm5_master_table.json'} · "
          f"{LOGS / 'm5_master_table.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
