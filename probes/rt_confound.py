"""Is the annealing win a mechanism, or just a position on the geometry surface?

WHAT COULD SPOIL THE CLAIM
  `rt_hunt` selects on PIP, and PIP = ||G_i - G_j|| / ||G_ref|| is a *relational* distance. Two runs can
  agree more for boring reasons: both moved further (drift), or both flattened the contrast of their Gram
  (gram_std). The annealed arms do both — drift 0.42 -> 0.69 and gram_std 0.038 -> 0.016 — so before
  calling annealing a method, the question is whether an *ordinary* run sitting at the same
  (drift, gram_std) would show the same PIP.

THE TEST
  Map the surface with arms that contain no annealing at all — a learning-rate grid, a step-budget grid and
  a batch grid — then fit

      log10 PIP = c0 + c1 log10(drift) + c2 log10(gram_std)          (fit on the no-anneal surface only)

  and ask where the annealing arms land relative to that fit. A mechanism is a negative residual: less
  disagreement than its own movement and contrast predict. A pure confound is a residual of zero.

  The drift-only law from the committed campaign (`rt_drift.py`, Spearman +0.987) is fitted alongside, so the
  measurement strand can say which description of PIP actually holds once an arm changes the contrast.

USAGE  python3 probes/rt_confound.py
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

SURFACE = ([E.Cfg(name=f"lr{lr:g}", sup=1, lr=lr) for lr in (2e-4, 4e-4, 6e-4, 8e-4, 1.2e-3)] +
           [E.Cfg(name=f"steps{s}", sup=1, steps=s) for s in (100, 300, 400, 600)] +
           [E.Cfg(name="bs64", sup=1, batch=64, steps=100),
            E.Cfg(name="bs128", sup=1, batch=128, steps=50),
            E.Cfg(name="sharp_only_T.005", sup=1, temp=0.005),
            E.Cfg(name="soft_only_T.30", sup=1, temp=0.30)])
ANNEAL = [  # the two search winners and the schedule family, none of them in the surface fit
    E.Cfg(name="anneal_lin_T.30->.005", sup=1, temp=0.30, temp_end=0.005),
    E.Cfg(name="anneal_cos_T.30->.005", sup=1, temp=0.30, temp_end=0.005, sched="cos"),
    E.Cfg(name="winner_lr6_T.30->.002", sup=1, lr=6e-4, temp=0.30, temp_end=0.002),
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
            "eff_rank": float(np.mean([p["eff_rank"] for p in per])),
            "recall100": float(np.mean([p["recall100"] for p in per]))}


def fit(X: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, float]:
    A = np.column_stack([np.ones(len(y)), X])
    coef, *_ = np.linalg.lstsq(A, y, rcond=None)
    pred = A @ coef
    ss = float(np.sum((y - pred) ** 2))
    tot = float(np.sum((y - y.mean()) ** 2))
    return coef, 1 - ss / max(tot, 1e-12)


def plot(rows: list[dict], c2: np.ndarray, sd: float, say) -> None:
    """Left: PIP against drift, with the no-anneal surface as the reference. Right: residuals."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as exc:
        say(f"\n(figure skipped: {exc})")
        return
    sur = [r for r in rows if r["group"] == "surface"]
    ann = [r for r in rows if r["group"] == "anneal"]
    FIG.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(1, 2, figsize=(11.0, 4.1))
    cols = {"anneal_lin_T.30->.005": "#1f77b4", "anneal_cos_T.30->.005": "#17becf",
            "winner_lr6_T.30->.002": "#d62728"}
    ax[0].scatter([r["drift"] for r in sur], [r["S"] for r in sur], s=30, c="#8a8a8a",
                  label="no annealing (surface, 13 configs)", zorder=3)
    for r in ann:
        ax[0].scatter([r["drift"]], [r["S"]], s=95, c=cols.get(r["arm"], "k"), edgecolor="k",
                      linewidth=0.4, zorder=4, label=r["arm"].replace("_", " "))
    xs = np.linspace(min(r["drift"] for r in sur) * 0.85, max(r["drift"] for r in ann) * 1.12, 80)
    for g, st in ((np.percentile([r["gram_std"] for r in sur], 10), ":"),
                  (np.median([r["gram_std"] for r in sur]), "-"),
                  (np.percentile([r["gram_std"] for r in sur], 90), ":")):
        ax[0].plot(xs, 10 ** (c2[0] + c2[1] * np.log10(xs) + c2[2] * np.log10(g)), st, c="k", lw=1.0,
                   label=f"surface fit at gramSD {g:.3f}", zorder=2)
    ticks = [0.03, 0.05, 0.1, 0.2, 0.4, 0.6]
    ax[0].set_xscale("log"); ax[0].set_yscale("log")
    ax[0].set_xticks(ticks); ax[0].set_xticklabels([f"{t:g}" for t in ticks]); ax[0].minorticks_off()
    ax[0].set_xlabel("drift  (1 − cos to the pretrained map)")
    ax[0].set_ylabel("PIP  (seed disagreement ÷ ‖G_ref‖)")
    ax[0].set_title("Annealing wins the raw ranking but sits above\nthe no-anneal geometry surface", fontsize=10)
    ax[0].grid(alpha=0.25)
    ax[1].axhline(0, c="k", lw=0.8)
    ax[1].axhline(-2 * sd, c="k", ls="--", lw=0.7)
    ax[1].text(0.088, -2 * sd + 0.006, "mechanism threshold (−2σ)", fontsize=7, ha="right", va="bottom")
    ax[1].scatter([r["gram_std"] for r in sur], [r["resid_2"] for r in sur], s=30, c="#8a8a8a",
                  label="no annealing")
    for r in ann:
        ax[1].scatter([r["gram_std"]], [r["resid_2"]], s=95, c=cols.get(r["arm"], "k"), edgecolor="k",
                      linewidth=0.4, zorder=4, label=r["arm"].replace("_", " "))
    ax[1].set_xlabel("Gram contrast  (off-diagonal sd)")
    ax[1].set_ylabel("residual, log10 PIP  (dex)")
    ax[1].set_title("Residual against the fitted surface\n(negative would mean a real mechanism)", fontsize=10)
    ax[1].grid(alpha=0.25)
    h, lab = ax[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=3, fontsize=7.2, frameon=False)
    fig.tight_layout(rect=(0, 0.11, 1, 1))
    fig.savefig(FIG / "rt_anneal_confound.png", dpi=170)
    say("\nfigure → results/figures/rt_anneal_confound.png")


def main() -> int:
    if "--plot-only" in sys.argv:                      # redraw from the committed JSON, no recompute
        conf = json.loads((OUT / "json" / "rt_confound.json").read_text())
        plot(conf["rows"], np.array(conf["fit_drift_contrast"]["coef"], float),
             float(conf["surface_resid_sd"]), print)
        return 0
    R = E.load_runner()
    feats = {c: E.corpus_features(c) for c in E.CORPORA}
    t0 = time.time()
    rows, lines = [], []

    def say(m):
        print(m, flush=True)
        lines.append(m)

    say(f"CONFOUND TEST · surface = no annealing at all · {SEARCH} · seeds {SEEDS}")
    for group, cfgs in (("surface", SURFACE), ("anneal", ANNEAL)):
        for cfg in cfgs:
            m = measure(R, feats, cfg)
            rows.append({"group": group, "arm": cfg.name, **m, "cfg": cfg.d()})
            say(f"  [{group:7s}] {cfg.name:22s} PIP {m['S']:.4f} drift {m['drift']:.3f} "
                f"gramSD {m['gram_std']:.4f} cNN {m['class_nn']:.3f} nDCG {m['ndcg10']:.3f} "
                f"rank {m['eff_rank']:.0f}")

    sur = [r for r in rows if r["group"] == "surface"]
    ann = [r for r in rows if r["group"] == "anneal"]
    ly = np.log10([r["S"] for r in sur])
    ld = np.log10([r["drift"] for r in sur])
    lg = np.log10([r["gram_std"] for r in sur])

    c2, r2_2 = fit(np.column_stack([ld, lg]), ly)
    c1, r2_1 = fit(ld[:, None], ly)
    say(f"\ndrift-only    log10 PIP = {c1[0]:+.3f} {c1[1]:+.3f}·log10 drift            R² = {r2_1:.3f}")
    say(f"drift+contrast log10 PIP = {c2[0]:+.3f} {c2[1]:+.3f}·log10 drift "
        f"{c2[2]:+.3f}·log10 gram_std   R² = {r2_2:.3f}")

    say("\nresiduals (negative = less disagreement than its own geometry predicts)")
    for r in ann:
        x = np.array([1.0, np.log10(r["drift"]), np.log10(r["gram_std"])])
        res = float(np.log10(r["S"]) - x @ c2)
        x1 = np.array([1.0, np.log10(r["drift"])])
        res1 = float(np.log10(r["S"]) - x1 @ c1)
        r["resid_2"] = res
        r["resid_1"] = res1
        say(f"  {r['arm']:22s} observed {r['S']:.4f} · predicted {10 ** (x @ c2):.4f} "
            f"→ {10 ** res:.2f}× the geometry's expectation ({res:+.3f} dex) · drift-only {res1:+.3f} dex")
    for r in sur:
        x = np.array([1.0, np.log10(r["drift"]), np.log10(r["gram_std"])])
        r["resid_2"] = float(np.log10(r["S"]) - x @ c2)
        r["resid_1"] = float(np.log10(r["S"]) - np.array([1.0, np.log10(r["drift"])]) @ c1)
    sd = float(np.std([r["resid_2"] for r in sur], ddof=2))
    say(f"\nno-anneal surface residual sd: {sd:.3f} dex — an annealing residual has to beat that to be a mechanism")

    say("\nequal-compute, matched-drift check (best no-anneal point at similar drift)")
    for r in ann:
        near = min(sur, key=lambda s: abs(s["drift"] - r["drift"]))
        say(f"  {r['arm']:22s} drift {r['drift']:.3f} PIP {r['S']:.4f} cNN {r['class_nn']:.3f} "
            f"| nearest no-anneal {near['arm']:14s} drift {near['drift']:.3f} PIP {near['S']:.4f} "
            f"cNN {near['class_nn']:.3f}")

    (OUT / "json").mkdir(parents=True, exist_ok=True)
    (OUT / "csv").mkdir(parents=True, exist_ok=True)
    (OUT / "json" / "rt_confound.json").write_text(json.dumps(
        {"seeds": list(SEEDS), "corpora": list(SEARCH), "rows": rows,
         "fit_drift_only": {"coef": c1.tolist(), "r2": r2_1},
         "fit_drift_contrast": {"coef": c2.tolist(), "r2": r2_2},
         "surface_resid_sd": sd}, indent=1, default=float) + "\n")
    with (OUT / "csv" / "rt_confound.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["group", "arm", "S", "drift", "gram_std", "class_nn", "ndcg10",
                                          "eff_rank", "recall100", "resid_1", "resid_2"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in w.fieldnames})

    plot(rows, c2, sd, say)

    say(f"wrote results/raw/rt_confound.json · results/tables/rt_confound.csv ({time.time() - t0:.0f}s)")
    (ROOT / "logs").mkdir(exist_ok=True)
    (ROOT / "logs" / "rt_confound.log").write_text("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
