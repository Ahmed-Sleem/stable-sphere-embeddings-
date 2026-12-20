"""Is the campaign's gain a mechanism, or is it just "move less"? One measurement per candidate.

WHY
  Every eligible candidate in `rt_campaign.py` reduces PIP, and they have little in common as ideas. If
  PIP is (almost) a function of how far the fine-tune drifts from the pretrained representation, then the
  ranking is one-dimensional and the "mechanisms" are different ways of writing the same knob. That is a
  measurement, not an opinion:

      drift(cfg) = mean over runs and anchors of  (1 - cos( Z_run , X_pretrained ))
      PIP(cfg)   = cross-seed geometry distance (the campaign's objective)

  A high correlation is the finding "the only thing that matters here is how much you move"; a low one
  means some mechanism buys stability that is not explained by drift, i.e. there is something to build on.

USAGE
  python3 probes/rt_drift.py            # reads results/raw/rt_campaign.json, uses corpus agnews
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

CORPUS = "agnews"
SEEDS = E.SEARCH_SEEDS


def drift_of(runs: dict, F: dict) -> float:
    pre = F["anchor"]
    cos = [float(np.mean(np.sum(Z * pre, axis=1))) for Z in runs["Xa"]]
    return float(1.0 - np.mean(cos))


def main() -> int:
    camp = json.loads((ROOT / "results" / "json" / "rt_campaign.json").read_text())
    cfgs = [E.Cfg(**c) for c in camp["config"]["population"]]
    seen = {c.name for c in cfgs}
    for f in camp["finalists"]:
        if f["name"] not in seen:
            cfgs.append(E.Cfg(**f["cfg"]))
            seen.add(f["name"])

    R = E.load_runner()
    F = E.corpus_features(CORPUS)
    rows = []
    for cfg in cfgs:
        runs = E.embed_runs(F, SEEDS, cfg)
        ev = E.evaluate(R, runs["Xa"], runs["Xq"], F)
        rows.append({"name": cfg.name, "cfg": json.dumps(cfg.d(), sort_keys=True),
                     "pip": ev["S"], "drift": drift_of(runs, F),
                     "class_nn": ev["class_nn"], "ndcg10": ev["ndcg10"]})
        print(f"  {cfg.name:52s} PIP {ev['S']:.4f}  drift {rows[-1]['drift']:.4f}", flush=True)

    from scipy.stats import spearmanr
    rho = float(spearmanr([r["pip"] for r in rows], [r["drift"] for r in rows]).statistic)
    r = float(np.corrcoef([r["pip"] for r in rows], [r["drift"] for r in rows])[0, 1])
    print(f"\nSpearman(PIP, drift) = {rho:+.3f}   Pearson = {r:+.3f}   over {len(rows)} configurations")
    print("drift 0 = untouched pretrained representation; 1 = orthogonal to it")

    out = ROOT / "results" / "csv" / "rt_drift.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["name", "pip", "drift", "class_nn", "ndcg10", "cfg"])
        w.writeheader()
        for row in sorted(rows, key=lambda x: x["pip"]):
            w.writerow({k: row[k] for k in w.fieldnames})
    (ROOT / "results" / "json" / "rt_drift.json").write_text(
        json.dumps({"corpus": CORPUS, "seeds": list(SEEDS), "spearman": rho, "pearson": r,
                    "rows": rows}, indent=1) + "\n")
    print(f"wrote {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
