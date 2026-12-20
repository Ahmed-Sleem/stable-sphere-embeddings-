"""Two figures for the real-text campaign: the drift law, and the stability/accuracy frontier."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                             # noqa: E402
import numpy as np                                                          # noqa: E402
import pandas as pd                                                         # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CSV, FIG = ROOT / "results" / "csv", ROOT / "docs" / "write-up" / "figures"
C_OK, C_OUT, C_BASE = "#2c6fbb", "#b0b0b0", "#c0392b"


def fig_drift():
    """PIP against drift, log-log: the relation spans three decades and is a power law."""
    d = pd.read_csv(CSV / "rt_drift.csv")
    rho = json.loads((ROOT / "results" / "json" / "rt_drift.json").read_text())["spearman"]
    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    x, y = d["drift"].values, d["pip"].values
    ax.scatter(x, y, s=44, color=C_OK, edgecolor="white", linewidth=0.6, zorder=3)
    lx, ly = np.log10(x), np.log10(y)
    b, a = np.polyfit(lx, ly, 1)
    xs = np.linspace(lx.min(), lx.max(), 50)
    ax.plot(10 ** xs, 10 ** (a + b * xs), color=C_OK, lw=1, alpha=0.7, zorder=2)
    for name in ("lr_low", "noise_020", "wd_pre_005", "three_views", "clip_map_128", "cov_reg_10"):
        row = d[d["name"].str.startswith(name)]
        if len(row):
            r = row.iloc[0]
            ax.annotate(name, (r["drift"], r["pip"]), xytext=(6, 4), textcoords="offset points",
                        fontsize=7, color="#333")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("drift from the pretrained representation   (1 − mean cos)")
    ax.set_ylabel("cross-seed PIP")
    ax.set_title("every stabiliser is the same stabiliser\n"
                 f"Spearman(PIP, drift) = {rho:+.3f};  log-log slope {b:.2f}", fontsize=10)
    ax.grid(alpha=0.22, lw=0.6, which="both")
    fig.tight_layout()
    fig.savefig(FIG / "rt_drift_law.png", dpi=200)
    plt.close(fig)


def fig_frontier():
    d = pd.read_csv(CSV / "rt_frontier.csv")
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    for recipe, marker, colour in (("unsupervised", "o", C_OUT), ("supervised", "s", C_OK)):
        sub = d[d.recipe == recipe]
        base = sub[sub.method == "base"].iloc[0]
        pts = sub[~sub.method.isin(("base", "no_finetune"))]
        ax.scatter(pts["ndcg10"], pts["S"], marker=marker, s=48, facecolor="none", edgecolor=colour,
                   linewidth=1.1, label=f"{recipe} mechanisms", zorder=3)
        for _, r in pts.iterrows():
            if r["eligible"] and r["recipe"] == "supervised":
                ax.scatter([r["ndcg10"]], [r["S"]], marker=marker, s=90, color=colour, zorder=4)
                ax.annotate("eligible: " + r["method"], (r["ndcg10"], r["S"]), xytext=(-6, -14),
                            textcoords="offset points", fontsize=7, color=colour, ha="right")
        ax.scatter([base["ndcg10"]], [base["S"]], marker=marker, s=110, color=C_BASE, zorder=5)
        ax.annotate(f"{recipe} base", (base["ndcg10"], base["S"]), xytext=(-8, 8),
                    textcoords="offset points", fontsize=7.5, color=C_BASE, ha="right", va="top")
        pre = sub[sub.method == "no_finetune"].iloc[0]
        ax.scatter([pre["ndcg10"]], [pre["S"]], marker="x", s=70, color="#333", zorder=5)
        ax.annotate("no fine-tune", (pre["ndcg10"], pre["S"]), xytext=(6, 6),
                    textcoords="offset points", fontsize=7.5, color="#333")
    ax.axvline(d[d.recipe == "supervised"].query("method=='base'")["ndcg10"].iloc[0] * 0.99,
               color=C_BASE, ls=":", lw=1)
    ax.annotate("1 % non-inferiority floor", (0.99 * d[d.recipe == "supervised"]
                .query("method=='base'")["ndcg10"].iloc[0], 0.05), fontsize=6.8, color=C_BASE,
                rotation=90, va="bottom", ha="right")
    ax.set_xlabel("nDCG@10  (higher = more useful)")
    ax.set_ylabel("cross-seed PIP  (lower = more stable)")
    ax.set_title("a fine-tune that earns its keep makes stability cost accuracy\n"
                 "only one mechanism is admissible, and it is prior art (L2-SP)", fontsize=10)
    ax.set_xlim(0.63, 0.742)
    ax.legend(fontsize=7.5, loc="upper left")
    ax.grid(alpha=0.22, lw=0.6)
    fig.tight_layout()
    fig.savefig(FIG / "rt_frontier.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    fig_drift()
    fig_frontier()
    for f in ("rt_drift_law", "rt_frontier"):
        print("wrote", (FIG / f"{f}.png").relative_to(ROOT))
    sys.exit(0)
