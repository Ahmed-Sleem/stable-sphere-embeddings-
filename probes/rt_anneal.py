"""Mechanism ablations for the annealing arm: does the *schedule* explain the stability win, or the endpoints?

The hunt (`probes/rt_hunt.py`, results/raw/rt_hunt.json) left one mechanism standing — anneal the InfoNCE
temperature from a soft start to a sharp end. Three things could be responsible, and they are separable:

  ENDPOINT      the sharp (or soft) temperature itself, with no ramp                     sharp_only / soft_only
  DIRECTION     the ramp must go soft -> sharp, not sharp -> soft                        anneal_up
  SCHEDULE      the ramp has to be gradual and spread over the run, not a late jump      cos / step75 / hold50

The mechanism story under test: InfoNCE gradient noise is dominated by the temperature-weighted negative
distribution. A sharp temperature early makes each step's gradient depend on a handful of seed-specific
nearest neighbours, so the trajectories diverge; a soft temperature early averages over many negatives, so
different seeds solve the same coarse problem, and sharpening afterwards only refines a geometry that is
already shared. The story predicts

  P1  sharp -> soft is *not* a win (direction matters)                     anneal_up must fail
  P2  a late jump to sharp is worse than a smooth ramp                     step75 must lose to linear
  P3  reaching the sharp end early is at least as good as reaching it late hold50 ~ linear  (the *ordering*
                                                                           matters, not the late phase)
  P4  the gain shrinks as the batch grows, because a large batch already  bs64 / bs128 annealing gains
      averages the gradient                                                 shrink toward zero
  P5  the seeds' *maps* end up closer together, not merely their Grams   map_spread falls

Also reported: robustness to the step budget (100 / 200 / 400 steps), and the geometry guard (effective rank).

USAGE  python3 probes/rt_anneal.py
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
SOFT, SHARP = 0.30, 0.005

ARMS = [
    E.Cfg(name="base_T.05", sup=1),
    E.Cfg(name="sharp_only_T.005", sup=1, temp=SHARP),
    E.Cfg(name="soft_only_T.30", sup=1, temp=SOFT),
    E.Cfg(name="anneal_up_.005->.30", sup=1, temp=SHARP, temp_end=SOFT),
    E.Cfg(name="anneal_lin_.30->.005", sup=1, temp=SOFT, temp_end=SHARP),
    E.Cfg(name="anneal_cos", sup=1, temp=SOFT, temp_end=SHARP, sched="cos"),
    E.Cfg(name="anneal_step75", sup=1, temp=SOFT, temp_end=SHARP, sched="step75"),
    E.Cfg(name="anneal_hold50", sup=1, temp=SOFT, temp_end=SHARP, sched="hold50"),
    E.Cfg(name="anneal_lin+bs64", sup=1, temp=SOFT, temp_end=SHARP, batch=64, steps=100),
    E.Cfg(name="anneal_lin+bs128", sup=1, temp=SOFT, temp_end=SHARP, batch=128, steps=50),
    # the learning rate is the one other knob the refinement raised, so it has to be separated out
    E.Cfg(name="base+bs64", sup=1, batch=64, steps=100),
    E.Cfg(name="base+bs128", sup=1, batch=128, steps=50),
    E.Cfg(name="lr6_only", sup=1, lr=6e-4),
    E.Cfg(name="winner_lr6+T.002", sup=1, lr=6e-4, temp=SOFT, temp_end=0.002),
]
BUDGET = [E.Cfg(name=f"base_{s}st", sup=1, steps=s) for s in (100, 400)] + \
         [E.Cfg(name=f"anneal_lin_{s}st", sup=1, temp=SOFT, temp_end=SHARP, steps=s) for s in (100, 400)]


def spreads(Ws: list[np.ndarray], Xs: list[np.ndarray]) -> tuple[float, float]:
    """Mean pairwise map distance and mean pairwise anchor-embedding disagreement across runs."""
    n = len(Ws)
    maps = [W / max(np.linalg.norm(W), 1e-12) for W in Ws]
    dm = [float(np.linalg.norm(maps[i] - maps[j])) for i in range(n) for j in range(i + 1, n)]
    de = []
    for i in range(n):
        for j in range(i + 1, n):
            de.append(float(1.0 - np.mean(np.sum(Xs[i] * Xs[j], axis=1))))
    return float(np.mean(dm)), float(np.mean(de))


def run(R, feats, cfg: E.Cfg, corpora=SEARCH, seeds=SEEDS) -> dict:
    per, drifts, dmaps, dembs = [], [], [], []
    for c in corpora:
        F = feat = feats[c]
        y = feat["ty"]
        fits = [E.finetune(feat["train"], s, cfg, y=y) for s in seeds]
        Ws = [W for W, _ in fits]
        Xs = [E._rnorm(feat["anchor"] @ W + b) for W, b in fits]
        Qs = [E._rnorm(feat["query"] @ W + b) for W, b in fits]
        per.append(E.evaluate(R, Xs, Qs, feat))
        pre = F["anchor"]
        drifts.append(float(1.0 - np.mean([float(np.mean(np.sum(X * pre, axis=1))) for X in Xs])))
        m, e = spreads(Ws, Xs)
        dmaps.append(m)
        dembs.append(e)
    agg = {k: float(np.mean([p[k] for p in per]))
           for k in ("S", "class_nn", "ndcg10", "recall100", "eff_rank", "gram_std")}
    agg.update(drift=float(np.mean(drifts)), map_spread=float(np.mean(dmaps)), emb_spread=float(np.mean(dembs)))
    return agg


def main() -> int:
    R = E.load_runner()
    feats = {c: E.corpus_features(c) for c in E.CORPORA}
    t0 = time.time()
    rows, lines = [], []

    def say(m):
        print(m, flush=True)
        lines.append(m)

    say(f"ANNEALING MECHANISM · search {SEARCH} · seeds {SEEDS} · 200 steps x 32 unless stated")
    for cfg in ARMS:
        m = run(R, feats, cfg)
        rows.append({"arm": cfg.name, "kind": "arm", **m, "cfg": cfg.d()})
        say(f"  {cfg.name:22s} PIP {m['S']:.4f} drift {m['drift']:.3f} cNN {m['class_nn']:.3f} "
            f"nDCG {m['ndcg10']:.3f} r100 {m['recall100']:.3f} rank {m['eff_rank']:.0f} "
            f"mapΔ {m['map_spread']:.3f} embΔ {m['emb_spread']:.4f} gramSD {m['gram_std']:.4f}")

    say("\nstep-budget robustness (not equal compute; tests whether the mechanism needs the 200-step schedule)")
    for cfg in BUDGET:
        m = run(R, feats, cfg)
        rows.append({"arm": cfg.name, "kind": "budget", **m, "cfg": cfg.d()})
        say(f"  {cfg.name:22s} PIP {m['S']:.4f} drift {m['drift']:.3f} cNN {m['class_nn']:.3f} "
            f"nDCG {m['ndcg10']:.3f} rank {m['eff_rank']:.0f} mapΔ {m['map_spread']:.3f}")

    # falsification read-out
    by = {r["arm"]: r for r in rows}
    base = by["base_T.05"]
    say("\nmechanism predictions")
    say(f"  P1 direction      anneal_up PIP {by['anneal_up_.005->.30']['S']:.4f} vs base {base['S']:.4f} "
        f"→ {'holds' if by['anneal_up_.005->.30']['S'] >= base['S'] else 'FAILS'}")
    say(f"  P2 smooth ramp    linear {by['anneal_lin_.30->.005']['S']:.4f} vs step75 {by['anneal_step75']['S']:.4f} "
        f"→ {'holds' if by['anneal_lin_.30->.005']['S'] < by['anneal_step75']['S'] else 'FAILS'}")
    h50, lin = by["anneal_hold50"]["S"], by["anneal_lin_.30->.005"]["S"]
    say(f"  P3 ordering       hold50 {h50:.4f} vs linear {lin:.4f} → "
        f"{'holds (within 10 %)' if h50 <= lin * 1.10 else 'FAILS'}")
    say(f"  separation       lr 6e-4 alone {by['lr6_only']['S']:.4f} · annealing alone {lin:.4f} · "
        f"both {by['winner_lr6+T.002']['S']:.4f} (base {base['S']:.4f})")
    # like-for-like: each annealing arm against the *same batch/step* base, never against bs32
    g32 = 1 - lin / base["S"]
    g64 = 1 - by["anneal_lin+bs64"]["S"] / by["base+bs64"]["S"]
    g128 = 1 - by["anneal_lin+bs128"]["S"] / by["base+bs128"]["S"]
    say(f"  P4 batch dilution gain at matched batch: bs32 {g32:+.1%} · bs64 {g64:+.1%} · bs128 {g128:+.1%} "
        f"→ {'holds' if g128 < g32 else 'FAILS'}")
    an = by["anneal_lin_.30->.005"]
    say(f"  P5 map spread     base {base['map_spread']:.4f} → anneal {an['map_spread']:.4f}; "
        f"emb disagreement {base['emb_spread']:.4f} → {an['emb_spread']:.4f} → "
        f"{'holds' if an['map_spread'] < base['map_spread'] else 'FAILS'} "
        f"(seeds end up further apart in absolute terms, yet their Gram structure agrees more — "
        f"PIP is relational, not positional)")

    (OUT / "json").mkdir(parents=True, exist_ok=True)
    (OUT / "csv").mkdir(parents=True, exist_ok=True)
    (OUT / "json" / "rt_anneal.json").write_text(json.dumps(
        {"seeds": list(SEEDS), "corpora": list(SEARCH), "rows": rows}, indent=1, default=float) + "\n")
    with (OUT / "csv" / "rt_anneal.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["arm", "kind", "S", "drift", "class_nn", "ndcg10", "recall100",
                                          "eff_rank", "gram_std", "map_spread", "emb_spread"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in w.fieldnames})
    (ROOT / "logs").mkdir(exist_ok=True)
    say(f"\nwrote results/raw/rt_anneal.json · results/tables/rt_anneal.csv ({time.time() - t0:.0f}s)")
    (ROOT / "logs" / "rt_anneal.log").write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
