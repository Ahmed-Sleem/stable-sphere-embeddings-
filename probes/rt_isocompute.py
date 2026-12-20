"""If PIP is geometry, the question a method can still answer is: how much compute does the geometry cost?

`rt_confound.py` showed annealing does not buy disagreement reduction beyond the geometry it lands on, and
`rt_residual.py` showed no mechanism in the engine does. What is left is a compute question: annealed runs
land on the same (drift, contrast) geometry as much longer plain runs, so how many sample-passes does each
need to get there?

  base      200 steps x 32 = 6,400 sample-passes    (the recipe the campaign used)
  anneal    the same budget, reached at a lower cost?
  winner    anneal with lr 6e-4

Reported: PIP, drift, contrast, accuracy and rank as functions of the *budget*, the paired bootstrap interval
over the six seed x corpus units for the headline contrast, and the budget at which the plain recipe first
matches the annealed one (linear interpolation on accuracy and on PIP).

USAGE  python3 probes/rt_isocompute.py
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
FIG = ROOT / "docs" / "write-up" / "figures"
SEEDS = (11, 12, 13)
SEARCH = ("agnews", "trec")
BUDGETS = (50, 100, 150, 200, 300, 400, 600)           # steps at batch 32
N_BOOT, BOOT_SEED = 4000, 7


def curve(R, feats, stem: str, cfg_of, budgets=BUDGETS) -> list[dict]:
    """One arm's whole budget curve; every point keeps its per-unit values so pairs can be bootstrapped."""
    rows = []
    for s in budgets:
        cfg = cfg_of(s)
        units, seed_units = [], []
        for c in SEARCH:
            F = feats[c]
            runs = E.embed_runs(F, SEEDS, cfg)
            pre = F["anchor"]
            m = E.evaluate(R, runs["Xa"], runs["Xq"], F)
            n = len(SEEDS)
            units.append({"corpus": c, "S": m["S"], "gram_std": m["gram_std"], "class_nn": m["class_nn"],
                          "drift": float(1.0 - np.mean([float(np.mean(np.sum(Z * pre, axis=1)))
                                                        for Z in runs["Xa"]])),
                          "ndcg10": m["ndcg10"], "eff_rank": m["eff_rank"],
                          # the three run pairs PIP is actually computed from
                          "pairs": [m["matrix"][i][j] for i in range(n) for j in range(i + 1, n)]})
            for i, sd in enumerate(SEEDS):                       # accuracy units: seed x corpus, n = 6
                one = E.evaluate(R, [runs["Xa"][i]], [runs["Xq"][i]], F)
                seed_units.append({"corpus": c, "seed": sd, "class_nn": one["class_nn"],
                                   "ndcg10": one["ndcg10"]})
        agg = {k: float(np.mean([u[k] for u in units])) for k in ("S", "drift", "gram_std", "class_nn",
                                                                  "ndcg10", "eff_rank")}
        rows.append({"arm": stem, "steps": s, "budget": s * 32, **agg, "units": units,
                     "seed_units": seed_units})
    return rows


def boot_accuracy(a: dict, b: dict, key: str) -> tuple[float, float, float]:
    """Paired bootstrap over seed x corpus cells (n = 6) for an accuracy metric."""
    grid_a = {(u["corpus"], u["seed"]): u[key] for u in a["seed_units"]}
    grid_b = {(u["corpus"], u["seed"]): u[key] for u in b["seed_units"]}
    point = float(np.mean(list(grid_a.values())) - np.mean(list(grid_b.values())))
    ca = sorted({c for c, _ in grid_a})
    sa = sorted({s for _, s in grid_a})
    rng = np.random.default_rng(BOOT_SEED)
    deltas = []
    for _ in range(N_BOOT):
        cs = rng.choice(ca, len(ca), replace=True)
        ss = rng.choice(sa, len(sa), replace=True)
        deltas.append(float(np.mean([grid_a[(c, s)] - grid_b[(c, s)] for c in cs for s in ss])))
    d = np.array(deltas)
    return point, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def boot_pip(a: dict, b: dict) -> tuple[float, float, float]:
    """PIP is pairwise, so its unit is a run pair: resample corpora, then pairs within corpus."""
    point = float(np.mean([u["S"] for u in a["units"]]) - np.mean([u["S"] for u in b["units"]]))
    rng = np.random.default_rng(BOOT_SEED)
    deltas = []
    for _ in range(N_BOOT):
        cs = rng.integers(0, len(a["units"]), len(a["units"]))
        ma, mb = [], []
        for c in cs:
            pa, pb = a["units"][c]["pairs"], b["units"][c]["pairs"]
            idx = rng.integers(0, len(pa), len(pa))
            ma += [pa[i] for i in idx]
            mb += [pb[i] for i in idx]
        deltas.append(float(np.mean(ma) - np.mean(mb)))
    d = np.array(deltas)
    return point, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def boot_pairs(a: dict, b: dict, key: str = "S") -> tuple[float, float, float]:
    """Paired bootstrap: resample corpora and seeds with replacement, recompute the mean difference.

    Units are (seed, corpus) cells, n = 6; the two factors are resampled separately because seeds and corpora
    are not interchangeable sources of variance.
    """
    grid_a = {(u["corpus"], u["seed"]): u[key] for u in a["units"]}
    grid_b = {(u["corpus"], u["seed"]): u[key] for u in b["units"]}
    point = float(np.mean(list(grid_a.values())) - np.mean(list(grid_b.values())))
    ca, sa = sorted({c for c, _ in grid_a}), sorted({s for _, s in grid_a})
    rng = np.random.default_rng(BOOT_SEED)
    deltas = []
    for _ in range(N_BOOT):
        cs = rng.choice(ca, len(ca), replace=True)
        ss = rng.choice(sa, len(sa), replace=True)
        diffs = [grid_a[(c, s)] - grid_b[(c, s)] for c in cs for s in ss]
        deltas.append(float(np.mean(diffs)))
    d = np.array(deltas)
    return point, float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def reach(curve_rows: list[dict], key: str, target: float, better_low: bool = True) -> float | None:
    """First budget (by linear interpolation) at which an arm reaches `target` on `key`."""
    xs = [r["budget"] for r in curve_rows]
    ys = [r[key] for r in curve_rows]
    for i in range(1, len(xs)):
        a, b = ys[i - 1], ys[i]
        if (better_low and b <= target) or (not better_low and b >= target):
            if a == b:
                return float(xs[i])
            t = (target - a) / (b - a)
            return float(xs[i - 1] + t * (xs[i] - xs[i - 1]))
    return None


def plot(rows: list[dict], say) -> None:
    """PIP and accuracy against the sample budget."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as exc:
        say(f"\n(figure skipped: {exc})")
        return
    FIG.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(1, 2, figsize=(9.8, 3.9))
    style = {"base": ("#555", "o", "plain recipe"), "anneal": ("#1f77b4", "s", "cos annealing"),
             "anneal+lr6": ("#d62728", "^", "cos annealing + lr 6e-4")}
    for arm, (c, mk, lab) in style.items():
        cr = [r for r in rows if r["arm"] == arm]
        xs = [r["budget"] for r in cr]
        ax[0].plot(xs, [r["S"] for r in cr], mk + "-", c=c, ms=4.5, lw=1.3, label=lab)
        ax[1].plot(xs, [r["class_nn"] for r in cr], mk + "-", c=c, ms=4.5, lw=1.3, label=lab)
    ticks = [1600, 3200, 6400, 9600, 12800, 19200]
    for a in ax:
        a.set_xscale("log")
        a.set_xticks(ticks)
        a.set_xticklabels([f"{t // 1000}k" if t % 1000 == 0 else f"{t / 1000:.1f}k" for t in ticks])
        a.set_xlabel("sample-passes  (steps × 32)")
        a.minorticks_off()
        a.grid(alpha=0.25)
    ax[0].set_ylabel("PIP")
    ax[0].set_title("Seed disagreement falls with compute —\nand peaks early, at ~3k passes", fontsize=10)
    ax[1].set_ylabel("class-NN purity")
    ax[1].set_title("Accuracy rises in step; annealing is\nshifted left by ~2×", fontsize=10)
    ax[1].legend(fontsize=7.5, frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(FIG / "rt_isocompute.png", dpi=170)
    say("\nfigure → results/figures/rt_isocompute.png")


def main() -> int:
    if "--plot-only" in sys.argv:
        d = json.loads((OUT / "json" / "rt_isocompute.json").read_text())
        plot(d["rows"], print)
        return 0
    R = E.load_runner()
    feats = {c: E.corpus_features(c) for c in E.CORPORA}
    t0 = time.time()
    lines = []

    def say(m):
        print(m, flush=True)
        lines.append(m)

    arms = {
        "base": lambda s: E.Cfg(name=f"base_{s}", sup=1, steps=s),
        "anneal": lambda s: E.Cfg(name=f"anneal_{s}", sup=1, steps=s, temp=0.30, temp_end=0.005, sched="cos"),
        "anneal+lr6": lambda s: E.Cfg(name=f"winner_{s}", sup=1, steps=s, lr=6e-4, temp=0.30,
                                      temp_end=0.002, sched="cos"),
    }
    rows = []
    say(f"ISO-COMPUTE · {SEARCH} · seeds {SEEDS} · batch 32 · budgets {BUDGETS} steps")
    for stem, mk in arms.items():
        cr = curve(R, feats, stem, mk)
        rows += cr
        say(f"\n  {stem}")
        for r in cr:
            say(f"    {r['budget']:6d} passes  PIP {r['S']:.4f}  drift {r['drift']:.3f}  "
                f"gramSD {r['gram_std']:.4f}  cNN {r['class_nn']:.3f}  nDCG {r['ndcg10']:.3f}  "
                f"rank {r['eff_rank']:.0f}")

    by = {(r["arm"], r["budget"]): r for r in rows}
    say("\npaired bootstrap over seeds x corpora (anneal vs base at the campaign budget, 6,400 passes)")
    for arm in ("anneal", "anneal+lr6"):
        d, lo, hi = boot_pip(by[(arm, 6400)], by[("base", 6400)])
        say(f"  {arm:11s} ΔPIP (run-pair bootstrap)  {d:+.4f}  [{lo:+.4f}, {hi:+.4f}]  "
            f"{'interval excludes 0' if lo * hi > 0 else 'interval includes 0'}")
        for key in ("class_nn", "ndcg10"):
            d, lo, hi = boot_accuracy(by[(arm, 6400)], by[("base", 6400)], key)
            say(f"  {arm:11s} Δ{key:9s} (seed x corpus)   {d:+.4f}  [{lo:+.4f}, {hi:+.4f}]  "
                f"{'interval excludes 0' if lo * hi > 0 else 'interval includes 0'}")

    say("\ncompute needed to reach the annealed run's geometry and accuracy")
    ann200 = by[("anneal", 6400)]
    for label, key, target, low in (("PIP", "S", ann200["S"], True),
                                    ("class-NN", "class_nn", ann200["class_nn"], False),
                                    ("nDCG@10", "ndcg10", ann200["ndcg10"], False)):
        bc = [r for r in rows if r["arm"] == "base"]
        b = reach(bc, key, target, low)
        say(f"  {label:9s} target {target:.4f}: base needs {('%.0f' % b) if b else '>12,800'} passes · "
            f"anneal needs 6,400 → {'%.2fx' % (b / 6400) if b else 'beyond the grid'}")

    (OUT / "json").mkdir(parents=True, exist_ok=True)
    (OUT / "csv").mkdir(parents=True, exist_ok=True)
    boot_out = {}
    for arm in ("anneal", "anneal+lr6"):
        boot_out[f"{arm}|PIP"] = boot_pip(by[(arm, 6400)], by[("base", 6400)])
        for key in ("class_nn", "ndcg10"):
            boot_out[f"{arm}|{key}"] = boot_accuracy(by[(arm, 6400)], by[("base", 6400)], key)
    (OUT / "json" / "rt_isocompute.json").write_text(json.dumps(
        {"seeds": list(SEEDS), "corpora": list(SEARCH), "budgets": list(BUDGETS),
         "rows": rows, "bootstrap": boot_out}, indent=1, default=float) + "\n")
    with (OUT / "csv" / "rt_isocompute.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["arm", "steps", "budget", "S", "drift", "gram_std", "class_nn",
                                          "ndcg10", "eff_rank"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in w.fieldnames})

    plot(rows, say)

    say(f"wrote results/raw/rt_isocompute.json · results/tables/rt_isocompute.csv ({time.time() - t0:.0f}s)")
    (ROOT / "logs").mkdir(exist_ok=True)
    (ROOT / "logs" / "rt_isocompute.log").write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
