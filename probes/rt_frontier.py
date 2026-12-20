"""The stability/accuracy frontier: the same ten mechanisms under both fine-tune objectives.

WHY TWO RECIPES
  The GPU run (and the campaign's main run) fine-tunes with an *unsupervised* two-view InfoNCE. On that
  objective the fine-tune buys no quality at all — the pretrained features are already as good, and 200
  steps only move them (measured: class-NN 0.552 -> 0.550, nDCG 0.573 -> 0.571). Stability there is
  therefore free and meaningless: any mechanism that shrinks the movement "wins", and `rt_drift.py`
  shows the ranking is one-dimensional (Spearman(PIP, drift) = +0.99).

  Give the same fine-tune a real signal — supervised contrastive on the **train** labels (the arm definition:
  reference data is train/validation only; test labels are never used, and the anchor/query slices are
  untouched) — and quality actually rises (+0.06 class-NN, +0.05 nDCG@10). Now stabilising costs
  something, and the mechanisms can be ranked on a real trade-off.

WHAT IT WRITES
  results/tables/rt_frontier.csv   one row per (recipe, method): PIP, gain vs its own baseline, class-NN,
                                nDCG@10, Recall@100, effective rank, eligible or the reason it is not.

USAGE
  python3 probes/rt_frontier.py
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

import rt_engine as E                                                          # noqa: E402
import rt_campaign as C                                                        # noqa: E402

CORPORA = E.SEARCH_CORPORA
SEEDS = E.SEARCH_SEEDS
KEYS = ("S", "class_nn", "ndcg10", "recall100", "eff_rank")


def main() -> int:
    R = E.load_runner()
    feats = {c: E.corpus_features(c) for c in CORPORA}

    def measure(cfg: E.Cfg) -> dict:
        per = []
        for c in CORPORA:
            runs = E.embed_runs(feats[c], SEEDS, cfg)
            per.append(E.evaluate(R, runs["Xa"], runs["Xq"], feats[c]))
        agg = {k: float(np.mean([p[k] for p in per])) for k in KEYS}
        agg["per_corpus"] = {c: round(per[i]["S"], 5) for i, c in enumerate(CORPORA)}
        return agg

    rows = []
    for recipe, sup in (("unsupervised", 0), ("supervised", 1)):
        base_cfg = E.Cfg(sup=sup, name=f"{recipe}_base")
        base = measure(base_cfg)
        pre = measure(E.Cfg(steps=0, sup=sup, name=f"{recipe}_no_finetune"))
        rows.append(dict(recipe=recipe, method="no_finetune", cfg=json.dumps(pre and base_cfg.d(), sort_keys=True),
                         **{k: pre[k] for k in KEYS}, gain=float("nan"), eligible=True, why="reference"))
        rows.append(dict(recipe=recipe, method="base", cfg=json.dumps(base_cfg.d(), sort_keys=True),
                         **{k: base[k] for k in KEYS}, gain=0.0, eligible=False, why="baseline"))
        print(f"\n{recipe}: base PIP {base['S']:.4f}  class-NN {base['class_nn']:.3f}  nDCG {base['ndcg10']:.3f}"
              f"  |  no-fine-tune class-NN {pre['class_nn']:.3f}  nDCG {pre['ndcg10']:.3f}", flush=True)
        for cand in C.POPULATION:
            cfg = E.Cfg(**{**cand.d(), "sup": sup, "name": cand.name})
            a = measure(cfg)
            gain = (base["S"] - a["S"]) / base["S"]
            ok, why = C.eligible({"agg": a}, {"agg": base}, C.THRESH)
            rows.append(dict(recipe=recipe, method=cand.name, cfg=json.dumps(cfg.d(), sort_keys=True),
                             **{k: a[k] for k in KEYS}, gain=gain, eligible=ok, why="; ".join(why)))
            print(f"  {cand.name:14s} PIP {a['S']:.4f}  gain {gain:+6.1%}  class-NN {a['class_nn']:.3f}"
                  f"  nDCG {a['ndcg10']:.3f}  r100 {a['recall100']:.3f}"
                  f"  {'ELIGIBLE' if ok else 'out: ' + '; '.join(why)}", flush=True)

    out = ROOT / "results" / "csv" / "rt_frontier.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["recipe", "method", "S", "gain", "class_nn", "ndcg10",
                                          "recall100", "eff_rank", "eligible", "why", "cfg"])
        w.writeheader()
        for r in rows:
            w.writerow({**{k: r[k] for k in w.fieldnames if k != "cfg"},
                        "cfg": r["cfg"]})
    (ROOT / "results" / "json" / "rt_frontier.json").write_text(json.dumps(
        {"corpora": list(CORPORA), "seeds": list(SEEDS), "thresholds": C.THRESH,
         "rows": [{k: (float(v) if isinstance(v, (int, float, np.floating)) else v) for k, v in r.items()}
                  for r in rows]}, indent=1) + "\n")
    print(f"\nwrote {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
