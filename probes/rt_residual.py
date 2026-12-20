"""Screen every mechanism against the fitted geometry surface, so a candidate has to beat the *confound*.

`rt_confound.py` showed that seed disagreement is almost fully explained by two geometric coordinates —

    log10 PIP = c0 + c1 log10 drift + c2 log10 gram_std      (R² = 0.955 on a no-anneal surface)

— and that the annealing arms, which win the raw PIP ranking, sit *above* that surface: their low PIP is what
their own movement and contrast already imply. So raw PIP is not a legitimate objective. The objective has to
be the residual

    resid = log10 PIP - (c0 + c1 log10 drift + c2 log10 gram_std)

A mechanism is real only if resid is clearly negative — below minus two standard deviations of the surface's
own residual spread — while accuracy and rank are non-inferior. This script measures that for every mechanism
in the engine, at equal compute (6,400 sample-passes), and reports which ones (if any) survive.

USAGE  python3 probes/rt_residual.py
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

OUT = ROOT / "results"
SEEDS = (11, 12, 13)
SEARCH = ("agnews", "trec")

ARMS = [
    E.Cfg(name="base", sup=1),
    E.Cfg(name="ema_99", sup=1, ema=0.99),
    E.Cfg(name="ema_90", sup=1, ema=0.90),
    E.Cfg(name="wd_pre_005", sup=1, wd_pre=0.005),
    E.Cfg(name="wd_pre_020", sup=1, wd_pre=0.020),
    E.Cfg(name="cov_reg_010", sup=1, cov_reg=0.10),
    E.Cfg(name="cov_reg_050", sup=1, cov_reg=0.50),
    E.Cfg(name="noise_002", sup=1, noise=0.02),
    E.Cfg(name="noise_010", sup=1, noise=0.10),
    E.Cfg(name="views_3", sup=1, views=3),
    E.Cfg(name="clip_r_192", sup=1, clip_r=192),
    E.Cfg(name="clip_r_128", sup=1, clip_r=128),
    E.Cfg(name="proto_w_5", sup=1, proto_w=5.0),
    E.Cfg(name="queue_64", sup=1, queue=64),
    E.Cfg(name="gram_w_05", sup=1, gram_w=0.5),
    E.Cfg(name="neg_k_8", sup=1, neg_k=8),
    E.Cfg(name="tta_4", sup=1, tta=4),
    E.Cfg(name="anneal_cos", sup=1, temp=0.30, temp_end=0.005, sched="cos"),
    E.Cfg(name="anneal+ema_99", sup=1, temp=0.30, temp_end=0.005, sched="cos", ema=0.99),
    E.Cfg(name="anneal+wd_pre_005", sup=1, temp=0.30, temp_end=0.005, sched="cos", wd_pre=0.005),
    E.Cfg(name="anneal+proto_w_5", sup=1, temp=0.30, temp_end=0.005, sched="cos", proto_w=5.0),
    E.Cfg(name="anneal+views_3", sup=1, temp=0.30, temp_end=0.005, sched="cos", views=3),
]


def measure(R, feats, cfg) -> dict:
    per, drifts = [], []
    for c in SEARCH:
        F = feats[c]
        runs = E.embed_runs(F, SEEDS, cfg)
        per.append(E.evaluate(R, runs["Xa"], runs["Xq"], F))
        pre = F["anchor"]
        drifts.append(float(1.0 - np.mean([float(np.mean(np.sum(Z * pre, axis=1))) for Z in runs["Xa"]])))
    return {"S": float(np.mean([p["S"] for p in per])), "drift": float(np.mean(drifts)),
            "gram_std": float(np.mean([p["gram_std"] for p in per])),
            "class_nn": float(np.mean([p["class_nn"] for p in per])),
            "ndcg10": float(np.mean([p["ndcg10"] for p in per])),
            "recall100": float(np.mean([p["recall100"] for p in per])),
            "eff_rank": float(np.mean([p["eff_rank"] for p in per]))}


def main() -> int:
    conf = json.loads((OUT / "json" / "rt_confound.json").read_text())
    coef = np.array(conf["fit_drift_contrast"]["coef"], float)
    sd = float(conf["surface_resid_sd"])
    R = E.load_runner()
    feats = {c: E.corpus_features(c) for c in E.CORPORA}
    t0 = time.time()
    rows, lines = [], []

    def say(m):
        print(m, flush=True)
        lines.append(m)

    say(f"RESIDUAL SCREEN · objective: PIP below the geometry surface · coef {np.round(coef, 3).tolist()} "
        f"· surface residual sd {sd:.3f} dex · threshold {-2 * sd:+.3f} dex")
    base = measure(R, feats, E.Cfg(name="base", sup=1))
    for cfg in ARMS:
        m = base if cfg.name == "base" else measure(R, feats, cfg)
        x = np.array([1.0, np.log10(max(m["drift"], 1e-6)), np.log10(max(m["gram_std"], 1e-6))])
        resid = float(np.log10(max(m["S"], 1e-12)) - x @ coef)
        ok = (m["class_nn"] >= base["class_nn"] - 0.03 and m["ndcg10"] >= base["ndcg10"] * 0.99
              and m["eff_rank"] >= 0.75 * base["eff_rank"])
        rows.append({"arm": cfg.name, **m, "resid": resid, "z": resid / sd, "accuracy_ok": ok,
                     "mechanism": ok and resid < -2 * sd, "cfg": cfg.d()})
        say(f"  {cfg.name:20s} PIP {m['S']:.4f} drift {m['drift']:.3f} gramSD {m['gram_std']:.4f} "
            f"resid {resid:+.3f} dex ({resid / sd:+.1f} sd) cNN {m['class_nn']:.3f} nDCG {m['ndcg10']:.3f} "
            f"rank {m['eff_rank']:.0f} {'← MECHANISM' if rows[-1]['mechanism'] else ''}")

    rows.sort(key=lambda r: r["resid"])
    mech = [r["arm"] for r in rows if r["mechanism"]]
    say(f"\nmechanisms that beat the surface with accuracy and rank intact: {mech if mech else 'none'}")
    best = rows[0]
    say(f"most negative residual: {best['arm']} at {best['resid']:+.3f} dex "
        f"({best['z']:+.1f} sd) — {'passes' if best['resid'] < -2 * sd else 'does not reach'} the threshold")

    (OUT / "json" / "rt_residual.json").write_text(json.dumps(
        {"seeds": list(SEEDS), "corpora": list(SEARCH), "coef": coef.tolist(), "surface_sd": sd,
         "threshold_dex": -2 * sd, "base": base, "rows": rows}, indent=1, default=float) + "\n")
    with (OUT / "csv" / "rt_residual.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["arm", "S", "drift", "gram_std", "resid", "z", "class_nn", "ndcg10",
                                          "recall100", "eff_rank", "accuracy_ok", "mechanism"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in w.fieldnames})
    (ROOT / "logs").mkdir(exist_ok=True)
    (ROOT / "logs" / "rt_residual.log").write_text("\n".join(lines) + "\n")
    say(f"\nwrote results/raw/rt_residual.json · results/tables/rt_residual.csv ({time.time() - t0:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
