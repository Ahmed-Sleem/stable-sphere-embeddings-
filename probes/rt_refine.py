"""Fit the annealing arm *inside* the rank guard. Fixed budget, fixed tests, no new mechanisms.

WHY
  `rt_leaderboard.py` put ours_anneal_lr6 (lr 6e-4, T .30 -> .002) on top of the whole slate on the search
  corpora — PIP 0.0543 vs the best catalogue row's 0.1809, class-NN +0.047, nDCG +0.045 — but on the holdout
  corpus it reached effective rank 74 against the base's 102, i.e. **0.73 x**, just under the protocol's
  0.75 x floor. A row that fails a guard on the holdout is not a winner, so the two knobs that caused it are
  swept with everything else held fixed:

      lr        in {4e-4, 5e-4, 6e-4}            (6e-4 was the refinement's own addition)
      temp_end  in {.005, .010, .020, .040}      (.002 was past the useful end)

  Budget, corpora, seeds, metric path and thresholds are identical to `rt_leaderboard.py`: 6,400
  sample-passes per encoder, search = agnews + trec / seeds 11-13, holdout = reuters / seeds 15-16.

SELECTION (declared before the run)
  On the search corpora: sound (class-NN within .03, nDCG within 1 %, rank >= 0.90 x base — stricter than the
  protocol's 0.75 because the point is to survive a second corpus), then lowest PIP. The top three go to the
  holdout, where the protocol guard (0.75 x rank) is applied and reported; a setting that fails there is
  reported as failed.

USAGE  python3 probes/rt_refine.py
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
RANK_TIGHT = 0.90                      # search-stage rank floor (protocol floor is 0.75; see docstring)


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


def sound(row, ref, rank_floor=RANK_TIGHT) -> tuple[bool, list[str]]:
    bad = []
    if ref["class_nn"] - row["class_nn"] > C.THRESH["max_classnn_drop"]:
        bad.append(f"class-NN {row['class_nn']:.3f} vs {ref['class_nn']:.3f}")
    if row["ndcg10"] < ref["ndcg10"] * (1 - C.THRESH["max_rel_ndcg_drop"]):
        bad.append(f"nDCG {row['ndcg10']:.3f} vs {ref['ndcg10']:.3f}")
    if row["eff_rank"] < rank_floor * ref["eff_rank"]:
        bad.append(f"rank {row['eff_rank']:.0f} vs {ref['eff_rank']:.0f} = {row['eff_rank'] / ref['eff_rank']:.2f}x")
    return (not bad), bad


def main() -> int:
    R = E.load_runner()
    feats = {c: E.corpus_features(c) for c in E.CORPORA}
    lines, rows = [], []
    t0 = time.time()

    def say(m):
        print(m, flush=True)
        lines.append(m)

    base_cfg = E.Cfg(name="base", sup=1)
    base = measure(R, feats, base_cfg, SEARCH_C, SEARCH_S)
    say(f"REFINE · budget 6,400 sample-passes · search {SEARCH_C} seeds {SEARCH_S} · rank floor {RANK_TIGHT:.2f}x")
    say(f"  base (T .05 const, lr 4e-4)  PIP {base['S']:.4f} drift {base['drift']:.3f} "
        f"class-NN {base['class_nn']:.3f} nDCG {base['ndcg10']:.3f} rank {base['eff_rank']:.0f}")
    rows.append({"stage": "search", "name": "base", "lr": 4e-4, "temp_end": None, **base,
                 "sound": True, "why": ""})

    grid = [E.Cfg(name=f"lr{lr:g}_Te{te:g}", sup=1, lr=lr, temp=0.30, temp_end=te, sched="cos")
            for lr in (4e-4, 5e-4, 6e-4) for te in (0.005, 0.010, 0.020, 0.040)]
    say("\n  lr      temp_end   PIP     gain    class-NN  nDCG    rank  rank×   status")
    for cfg in grid:
        m = measure(R, feats, cfg, SEARCH_C, SEARCH_S)
        ok, why = sound(m, base)
        d = cfg.d()
        rows.append({"stage": "search", "name": cfg.name, "lr": d["lr"], "temp_end": d["temp_end"], **m,
                     "sound": ok, "why": "; ".join(why),
                     "rank_ratio": m["eff_rank"] / base["eff_rank"], "gain": 1 - m["S"] / base["S"]})
        say(f"  {d['lr']:6.1e}  {d['temp_end']:8.3f}  {m['S']:.4f}  {1 - m['S'] / base['S']:+6.1%}  "
            f"{m['class_nn']:.3f}    {m['ndcg10']:.3f}  {m['eff_rank']:4.0f}  "
            f"{m['eff_rank'] / base['eff_rank']:5.2f}   {'sound' if ok else 'out: ' + '; '.join(why)}")

    cand = [r for r in rows if r["stage"] == "search" and r["sound"]]
    cand.sort(key=lambda r: r["S"])
    finalists = cand[:3]
    say(f"\n  finalists by the declared rule: {[r['name'] for r in finalists]}")

    say(f"\n  holdout {HOLD_C} seeds {HOLD_S} (protocol floor 0.75x)")
    hbase = measure(R, feats, base_cfg, HOLD_C, HOLD_S)
    say(f"  base                         PIP {hbase['S']:.4f}  class-NN {hbase['class_nn']:.3f} "
        f"nDCG {hbase['ndcg10']:.3f}  rank {hbase['eff_rank']:.0f}")
    hold = []
    for r in finalists:
        cfg = E.Cfg(name=r["name"], sup=1, lr=r["lr"], temp=0.30, temp_end=r["temp_end"], sched="cos")
        m = measure(R, feats, cfg, HOLD_C, HOLD_S)
        ok, why = sound(m, hbase, C.THRESH["min_rank_frac"])
        hold.append({"stage": "holdout", "name": r["name"], "lr": r["lr"], "temp_end": r["temp_end"], **m,
                     "sound": ok, "why": "; ".join(why),
                     "rank_ratio": m["eff_rank"] / hbase["eff_rank"], "gain": 1 - m["S"] / hbase["S"]})
        say(f"  {r['name']:18s}         PIP {m['S']:.4f}  gain {1 - m['S'] / hbase['S']:+6.1%}  "
            f"class-NN {m['class_nn']:.3f}  nDCG {m['ndcg10']:.3f}  rank {m['eff_rank']:4.0f} "
            f"({m['eff_rank'] / hbase['eff_rank']:.2f}x)  {'sound' if ok else 'UNSOUND: ' + '; '.join(why)}")

    survivors = [h for h in hold if h["sound"]]
    say("\n  verdict")
    if survivors:
        best = min(survivors, key=lambda h: h["S"])
        say(f"  passes both corpora: {best['name']} — holdout PIP {best['S']:.4f} "
            f"({best['gain']:+.1%}), rank {best['rank_ratio']:.2f}x, class-NN {best['class_nn']:.3f}, "
            f"nDCG {best['ndcg10']:.3f}")
    else:
        say("  none of the finalists passes the guard on the holdout — the arm is not yet a candidate")

    # ---- does the survivor still win once the catalogue's second-stage rows are applied? -----------------
    second = None
    if survivors:
        import rt_leaderboard as LB
        best = min(survivors, key=lambda h: h["S"])
        cfg = E.Cfg(name=best["name"], sup=1, lr=best["lr"], temp=0.30, temp_end=best["temp_end"], sched="cos")
        arms = LB.POST + [(a, a) for a in LB.PUBLISHED_ARMS]
        say("\n  second-stage slate on the survivor (same rows as rt_leaderboard.py)")
        mine = LB.measure_encoder(R, feats, SEARCH_C, SEARCH_S, best["name"], cfg, arms)["rows"]
        cache = ROOT / "results" / "cache" / "rt_leaderboard_search.json"
        base_rows = json.loads(cache.read_text())["B00_sup_plain"]["rows"] if cache.exists() else {}
        second, wins = {}, 0
        for arm in arms:
            key = arm[0]
            m, b = mine[key], base_rows.get(key)
            second[key] = {"ours": m, "base": b}
            if b:
                wins += int(m["S"] < b["S"])
                say(f"    {key:15s} ours {m['S']:.4f} vs base {b['S']:.4f}  Δ {m['S'] - b['S']:+.4f}  "
                    f"class-NN {m['cnn'] - b['cnn']:+.3f}  nDCG {m['ndcg'] - b['ndcg']:+.3f}")
        say(f"    → lower PIP in {wins}/{len([k for k, v in second.items() if v['base']])} rows")

    (OUT / "json").mkdir(parents=True, exist_ok=True)
    (OUT / "csv").mkdir(parents=True, exist_ok=True)
    (OUT / "json" / "rt_refine.json").write_text(json.dumps(
        {"search_corpora": list(SEARCH_C), "search_seeds": list(SEARCH_S),
         "holdout_corpora": list(HOLD_C), "holdout_seeds": list(HOLD_S),
         "rank_floor_search": RANK_TIGHT, "rank_floor_holdout": C.THRESH["min_rank_frac"],
         "base_search": base, "base_holdout": hbase, "rows": rows, "holdout": hold,
         "survivors": [s["name"] for s in survivors], "second_stage": second},
        indent=1, default=float) + "\n")
    with (OUT / "csv" / "rt_refine.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["stage", "name", "lr", "temp_end", "S", "drift", "gram_std",
                                          "class_nn", "ndcg10", "recall100", "eff_rank", "rank_ratio",
                                          "gain", "sound", "why"])
        w.writeheader()
        for r in rows + hold:
            w.writerow({k: r.get(k) for k in w.fieldnames})
    (ROOT / "logs").mkdir(exist_ok=True)
    (ROOT / "logs" / "rt_refine.log").write_text("\n".join(lines) + "\n")
    say(f"\nwrote results/raw/rt_refine.json · results/tables/rt_refine.csv ({time.time() - t0:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
