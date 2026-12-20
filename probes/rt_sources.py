"""SIDE EXPERIMENTS — temperature range, adaptive control, contrast pinning, and which randomness matters.

Five questions the owner asked, each answered by a fixed-budget run instead of an argument. Every arm here
pays the same 6,400 sample-passes, on the same corpora and seeds, through the same metric path.

  Q1  What if the temperature starts higher, or ends lower? Do the extremes help?
        -> a grid over (temp start, temp end), including the constant-temperature corners.
  Q2  Can the temperature adapt to something instead of following a clock?
        -> `adapt="neff"`: bisect the temperature every step so that the *effective number of negatives*
           (exp of the negative-distribution entropy) follows a soft-to-sharp schedule. The temperature is an
           output of the controller, not an input.
  Q3  Does pinning the Gram contrast to the pretrained level help (`contrast_w`)?
        -> the annealed run's Gram is flatter than the pretrained one; this arm forces it back.
  Q4  Which randomness is actually producing the disagreement? (P3 source isolation, catalogue B35)
        -> fixed batch order, fixed dropout masks, and both. Seeds then differ only in what is left.
  Q5  Does the best combination survive the holdout and the rank guard?

USAGE  python3 probes/rt_sources.py
"""
from __future__ import annotations

import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

import rt_engine as E                                                          # noqa: E402
import rt_campaign as C                                                        # noqa: E402

OUT = ROOT / "results"
SEARCH_C, SEARCH_S = ("agnews", "trec"), (11, 12, 13)
HOLD_C, HOLD_S = ("reuters",), (15, 16)
ANN = dict(temp=0.30, temp_end=0.010, sched="cos")

ARMS = [
    # --- Q1 temperature range -------------------------------------------------------------------------
    E.Cfg(name="T_start_0.05_end_0.01", sup=1, temp=0.05, temp_end=0.010, sched="cos"),
    E.Cfg(name="T_start_0.30_end_0.01", sup=1, **ANN),               # the candidate of record
    E.Cfg(name="T_start_1.00_end_0.01", sup=1, temp=1.00, temp_end=0.010, sched="cos"),
    E.Cfg(name="T_start_2.00_end_0.01", sup=1, temp=2.00, temp_end=0.010, sched="cos"),
    E.Cfg(name="T_start_0.30_end_0.002", sup=1, temp=0.30, temp_end=0.002, sched="cos"),
    E.Cfg(name="T_start_0.30_end_0.050", sup=1, temp=0.30, temp_end=0.050, sched="cos"),
    # --- Q2 adaptive ----------------------------------------------------------------------------------
    E.Cfg(name="neff_adapt", sup=1, adapt="neff"),
    E.Cfg(name="neff_adapt_T0.3", sup=1, adapt="neff", temp=0.30),
    # --- Q3 contrast pin ------------------------------------------------------------------------------
    E.Cfg(name="contrast_w_1", sup=1, contrast_w=1.0),
    E.Cfg(name="anneal+contrast_w_1", sup=1, contrast_w=1.0, **ANN),
    # --- Q4 source isolation --------------------------------------------------------------------------
    E.Cfg(name="fixed_order", sup=1, fixed_order=1),
    E.Cfg(name="fixed_masks", sup=1, fixed_masks=1),
    E.Cfg(name="fixed_both", sup=1, fixed_order=1, fixed_masks=1),
    E.Cfg(name="anneal+fixed_order", sup=1, fixed_order=1, **ANN),
]


def measure(R, feats, cfg, corpora, seeds) -> dict:
    per, drifts = [], []
    for c in corpora:
        F = feats[c]
        runs = E.embed_runs(F, seeds, cfg)
        per.append(E.evaluate(R, runs["Xa"], runs["Xq"], F))
        pre = F["anchor"]
        drifts.append(float(1.0 - np.mean([float(np.mean(np.sum(Z * pre, axis=1))) for Z in runs["Xa"]])))
    return {"S": float(np.mean([p["S"] for p in per])),
            "class_nn": float(np.mean([p["class_nn"] for p in per])),
            "ndcg10": float(np.mean([p["ndcg10"] for p in per])),
            "recall100": float(np.mean([p["recall100"] for p in per])),
            "eff_rank": float(np.mean([p["eff_rank"] for p in per])),
            "gram_std": float(np.mean([p["gram_std"] for p in per])),
            "drift": float(np.mean(drifts))}


def sound(row, ref, rank_floor=C.THRESH["min_rank_frac"]) -> tuple[bool, list[str]]:
    bad = []
    if ref["class_nn"] - row["class_nn"] > C.THRESH["max_classnn_drop"]:
        bad.append(f"class-NN {row['class_nn']:.3f} vs {ref['class_nn']:.3f}")
    if row["ndcg10"] < ref["ndcg10"] * (1 - C.THRESH["max_rel_ndcg_drop"]):
        bad.append(f"nDCG {row['ndcg10']:.3f} vs {ref['ndcg10']:.3f}")
    if row["eff_rank"] < rank_floor * ref["eff_rank"]:
        bad.append(f"rank {row['eff_rank']:.0f} vs {ref['eff_rank']:.0f} "
                   f"= {row['eff_rank'] / ref['eff_rank']:.2f}x")
    return (not bad), bad


def main() -> int:
    R = E.load_runner()
    feats = {c: E.corpus_features(c) for c in E.CORPORA}
    lines, rows = [], []
    t0 = time.time()

    def say(m):
        print(m, flush=True)
        lines.append(m)

    base = measure(R, feats, E.Cfg(name="base", sup=1), SEARCH_C, SEARCH_S)
    say(f"SIDE EXPERIMENTS · 6,400 sample-passes each · search {SEARCH_C} seeds {SEARCH_S}")
    say(f"  base (T .05 const)  PIP {base['S']:.4f}  class-NN {base['class_nn']:.3f}  "
        f"nDCG {base['ndcg10']:.3f}  rank {base['eff_rank']:.0f}  gramSD {base['gram_std']:.4f}  "
        f"drift {base['drift']:.3f}")
    rows.append({"group": "reference", "name": "base", **base, "sound": True, "why": ""})

    say("\n  arm                        PIP     gain    class-NN  nDCG    rank   gramSD  status")
    for cfg in ARMS:
        m = measure(R, feats, cfg, SEARCH_C, SEARCH_S)
        ok, why = sound(m, base)
        rows.append({"group": cfg.name.split("_")[0], "name": cfg.name, **m, "sound": ok,
                     "why": "; ".join(why), "gain": 1 - m["S"] / base["S"],
                     "cfg": cfg.d()})
        say(f"  {cfg.name:26s} {m['S']:.4f}  {1 - m['S'] / base['S']:+6.1%}  "
            f"{m['class_nn']:.3f}    {m['ndcg10']:.3f}  {m['eff_rank']:4.0f}   "
            f"{m['gram_std']:.4f}  {'sound' if ok else 'out: ' + '; '.join(why)}")

    # --- Q4 read-out: how much of the disagreement each source owns ------------------------------------
    by = {r["name"]: r for r in rows}
    say("\n  source isolation (share of the base disagreement left once a source is made seed-independent)")
    for n in ("fixed_order", "fixed_masks", "fixed_both"):
        if n in by:
            say(f"    {n:14s} PIP {by[n]['S']:.4f}  = {by[n]['S'] / base['S']:.1%} of base  "
                f"(class-NN {by[n]['class_nn']:.3f}, rank {by[n]['eff_rank']:.0f})")

    # --- leaders to the holdout ------------------------------------------------------------------------
    cand = [r for r in rows if r["group"] != "reference" and r["sound"]]
    cand.sort(key=lambda r: r["S"])
    finalists = cand[:3]
    say(f"\n  holdout {HOLD_C} seeds {HOLD_S} on the top three by the guard rule")
    hbase = measure(R, feats, E.Cfg(name="base", sup=1), HOLD_C, HOLD_S)
    say(f"  base                        PIP {hbase['S']:.4f}  class-NN {hbase['class_nn']:.3f}  "
        f"nDCG {hbase['ndcg10']:.3f}  rank {hbase['eff_rank']:.0f}")
    hold = []
    for r in finalists:
        cfg = E.Cfg(**r["cfg"])
        m = measure(R, feats, cfg, HOLD_C, HOLD_S)
        ok, why = sound(m, hbase)
        hold.append({"name": r["name"], **m, "sound": ok, "why": "; ".join(why),
                     "gain": 1 - m["S"] / hbase["S"]})
        say(f"  {r['name']:26s} PIP {m['S']:.4f}  gain {1 - m['S'] / hbase['S']:+6.1%}  "
            f"class-NN {m['class_nn']:.3f}  nDCG {m['ndcg10']:.3f}  rank {m['eff_rank']:4.0f}  "
            f"{'sound' if ok else 'UNSOUND: ' + '; '.join(why)}")

    (OUT / "json").mkdir(parents=True, exist_ok=True)
    (OUT / "csv").mkdir(parents=True, exist_ok=True)
    (OUT / "json" / "rt_sources.json").write_text(json.dumps(
        {"search_corpora": list(SEARCH_C), "search_seeds": list(SEARCH_S),
         "holdout_corpora": list(HOLD_C), "holdout_seeds": list(HOLD_S),
         "base_search": base, "base_holdout": hbase, "rows": rows, "holdout": hold},
        indent=1, default=float) + "\n")
    with (OUT / "csv" / "rt_sources.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["group", "name", "S", "gain", "drift", "gram_std", "class_nn",
                                          "ndcg10", "recall100", "eff_rank", "sound", "why"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in w.fieldnames})
    (ROOT / "logs").mkdir(exist_ok=True)
    (ROOT / "logs" / "rt_sources.log").write_text("\n".join(lines) + "\n")
    say(f"\nwrote results/raw/rt_sources.json · results/tables/rt_sources.csv ({time.time() - t0:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
