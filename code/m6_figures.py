"""Figures for the SPEX paper. Reads results/csv/m6_*.csv, writes docs/paper/figures/*.png."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "results" / "csv"
FIG = ROOT / "docs" / "paper" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})


def load(name: str) -> list[dict]:
    with open(CSV / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fnum(row: dict, key: str) -> float:
    try:
        return float(row[key])
    except (KeyError, ValueError):
        return float("nan")


def fig_frontier() -> None:
    ab = load("m6_ablation.csv")
    clip, beta = [], []
    for r in ab:
        if r["kind"] == "clip_sweep":
            clip.append((int(r["method"].replace("clip", "")), fnum(r, "holdout_pip"),
                         fnum(r, "rank_min"), fnum(r, "class_nn")))
        if r["kind"] == "beta_sweep":
            beta.append((float(r["method"].replace("beta", "")), fnum(r, "holdout_pip"),
                         fnum(r, "rank_min")))
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.7))
    c = np.array(clip)
    ax[0].plot(c[:, 0], c[:, 1], "o-", color="#1f4e79", label="holdout PIP")
    ax[0].set_xlabel("directions kept ($r$)")
    ax[0].set_ylabel("cross-seed PIP ↓")
    ax[0].invert_xaxis()
    ax0b = ax[0].twinx()
    ax0b.plot(c[:, 0], c[:, 2], "s--", color="#c55a11", label="rank (min family)")
    ax0b.axhline(2.02, color="#c55a11", lw=0.8, ls=":")
    ax0b.set_ylabel("effective rank (min family)", color="#c55a11")
    ax0b.tick_params(axis="y", colors="#c55a11")
    ax[0].set_title("(a) truncation depth")
    b = np.array(beta)
    ax[1].plot(b[:, 2], b[:, 1], "o-", color="#1f4e79")
    for x, y, _t in b:
        ax[1].annotate(f"β={x:g}", (x, y), textcoords="offset points", xytext=(5, -2), fontsize=7)
    ax[1].axvline(2.02, color="#c55a11", lw=0.8, ls=":")
    ax[1].set_xlabel("effective rank (min family) →")
    ax[1].set_ylabel("holdout PIP ↓")
    ax[1].set_title("(b) how much spectrum comes from the data")
    fig.suptitle("SPEX trade-off: stability, rank, and where the guardrail bites", y=1.02, fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / "frontier.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_methods() -> None:
    ab = [r for r in load("m6_ablation.csv") if r["kind"] == "ablation" and r["seeds"] == "holdout"]
    keep = ["raw sphere", "data-frame init", "+ EMA", "6 heads x 1 step", "+ spectrum exchange only",
            "+ clip 10 only", "**SPEX** (clip 10 + exchange)"]
    rows = [r for k in keep for r in ab if r["method"] == k]
    labels = ["raw", "data frame", "+EMA", "6 heads", "exchange", "clip", "SPEX"]
    vals = [fnum(r, "pip") for r in rows]
    ok = [r["guardrails"].strip().lower() in ("1", "true") for r in rows]
    fig, ax = plt.subplots(figsize=(5.6, 3.0))
    colors = ["#8faadc" if o else "#f4b183" for o in ok]
    bars = ax.bar(labels, vals, color=colors, edgecolor="#1f4e79", linewidth=0.6)
    bars[-1].set_color("#1f4e79")
    for b, v, o in zip(bars, vals, ok):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.004, f"{v:.3f}", ha="center", fontsize=7)
    ax.set_ylabel("cross-seed PIP ↓ (holdout 900–907)")
    ax.set_title("Every row costs 6 gradient passes · orange = fails a guardrail", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "methods.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_decomposition() -> None:
    ab = [r for r in load("m6_ablation.csv") if r["kind"] == "decomposition"]
    fams = ["G1_mixture", "G2_lowrank", "G3_drift_outliers"]
    meths = ["raw sphere", "prior-art combo", "6 heads", "SPEX"]
    fig, ax = plt.subplots(figsize=(6.4, 2.8))
    width = 0.2
    for i, m in enumerate(meths):
        rot = [fnum(r, "rotation") for f in fams for r in ab if r["method"] == f"{f}:{m}"]
        spec = [fnum(r, "spectrum") for f in fams for r in ab if r["method"] == f"{f}:{m}"]
        xs = np.arange(len(fams)) + (i - 1.5) * width
        ax.bar(xs - width * 0.0, rot, width * 0.5, label=f"{m} · rotation",
               color=plt.cm.Blues(0.35 + 0.16 * i))
        ax.bar(xs + width * 0.5, spec, width * 0.5, label=f"{m} · spectrum",
               color=plt.cm.Oranges(0.35 + 0.16 * i))
    ax.set_xticks(np.arange(len(fams)))
    ax.set_xticklabels(fams, fontsize=8)
    ax.set_ylabel("mean pairwise Frobenius distance")
    ax.set_title("Where the run-to-run difference lives: rotation dominates the spectrum", fontsize=9)
    ax.legend(fontsize=6, ncol=2, frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "decomposition.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_robustness() -> None:
    mat = load("m6_maturity.csv")
    ds = [r for r in mat if r["test"] == "data_seed"]
    bud = [r for r in mat if r["test"] == "budget"]
    size = [r for r in mat if r["test"] == "size"]
    fig, ax = plt.subplots(1, 3, figsize=(7.6, 2.5))
    x = np.arange(len(ds))
    ax[0].plot(x, [fnum(r, "combo") for r in ds], "s--", color="#666", label="prior-art combo")
    ax[0].plot(x, [fnum(r, "spex") for r in ds], "o-", color="#1f4e79", label="SPEX")
    ax[0].set_xticks(x)
    ax[0].set_xticklabels([r["condition"] for r in ds], fontsize=7)
    ax[0].set_xlabel("data draw")
    ax[0].set_ylabel("PIP ↓")
    ax[0].set_title("(a) five data draws", fontsize=8)
    ax[0].legend(fontsize=6, frameon=False)
    ax[1].plot([fnum(r, "condition") for r in bud], [fnum(r, "combo") for r in bud], "s--",
               color="#666", label="combo")
    ax[1].plot([fnum(r, "condition") for r in bud], [fnum(r, "spex") for r in bud], "o-",
               color="#1f4e79", label="SPEX")
    ax[1].set_xlabel("gradient passes")
    ax[1].set_title("(b) budget", fontsize=8)
    ax[2].scatter([fnum(r, "combo") for r in size], [fnum(r, "spex") for r in size], s=14,
                  color="#1f4e79")
    lim = [0, max(fnum(r, "combo") for r in size) * 1.05]
    ax[2].plot(lim, lim, "--", color="#999", lw=0.8)
    ax[2].set_xlabel("prior-art combo PIP")
    ax[2].set_title("(c) nine sizes (points below the line win)", fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "robustness.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_replication() -> None:
    rows = load("m7_replication.csv")
    draws = [int(r["draw"]) for r in rows]
    combo = [fnum(r, "prior-art combo") for r in rows]
    spex = [fnum(r, "SPEX (r=10)") for r in rows]
    gains = [100 * (c - s) / c for c, s in zip(combo, spex)]
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 2.6))
    x = np.arange(len(draws))
    ax[0].plot(x, combo, "s--", color="#666", label="prior-art combo")
    ax[0].plot(x, spex, "o-", color="#1f4e79", label="SPEX")
    ax[0].set_xticks(x)
    ax[0].set_xticklabels(draws, fontsize=6, rotation=90)
    ax[0].set_xlabel("data draw")
    ax[0].set_ylabel("PIP ↓ (search seeds)")
    ax[0].set_title("(a) twelve independent draws", fontsize=8)
    ax[0].legend(fontsize=6, frameon=False)
    cols = ["#1f4e79" if g > 0 else "#c00000" for g in gains]
    ax[1].bar(x, gains, color=cols)
    ax[1].axhline(0, color="k", lw=0.6)
    ax[1].axhline(np.mean(gains), color="#c55a11", lw=0.9, ls="--")
    ax[1].set_xticks(x)
    ax[1].set_xticklabels(draws, fontsize=6, rotation=90)
    ax[1].set_xlabel("data draw")
    ax[1].set_ylabel("gain vs combo (%)")
    ax[1].set_title(f"(b) mean {np.mean(gains):.1f} %, {sum(g > 0 for g in gains)}/{len(gains)} draws better",
                    fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "replication.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_final_exam() -> None:
    rows = load("m8_final_exam.csv")
    noise = [r for r in rows if r["test"] == "noise"]
    worlds = [r for r in rows if r["test"] == "new_world"]
    dout = [r for r in rows if r["test"] == "d_out"]
    fig, ax = plt.subplots(1, 3, figsize=(7.8, 2.5))
    e = [float(r["condition"].split("=")[1]) for r in noise]
    ax[0].plot(e, [fnum(r, "combo") for r in noise], "s--", color="#666", label="prior-art combo")
    ax[0].plot(e, [fnum(r, "spex") for r in noise], "o-", color="#1f4e79", label="SPEX")
    ax[0].set_xlabel("per-run data noise η")
    ax[0].set_ylabel("PIP ↓")
    ax[0].set_title("(a) the advantage shrinks with draw noise", fontsize=8)
    ax[0].legend(fontsize=6, frameon=False)
    names = ["G4_heavy_tail", "G5_nested"]
    w = 0.26
    for i, m in enumerate(["6 heads", "**SPEX**"]):
        vals = [100 * fnum(next(r for r in worlds if r["condition"] == n and r["method"] == m),
                           "gain_vs_combo") for n in names]
        pos = np.arange(len(names)) + (i - 0.5) * w
        ax[1].bar(pos, vals, w, label=m.replace("**", ""), color=plt.cm.Blues(0.45 + 0.25 * i))
        for x, v in zip(pos, vals):
            ax[1].annotate(f"{v:+.0f}%", (x, v), textcoords="offset points",
                           xytext=(0, 3 if v > 0 else -9), ha="center", fontsize=6)
    ax[1].axhline(0, color="k", lw=0.6)
    ax[1].set_xticks(np.arange(len(names)))
    ax[1].set_xticklabels(["G4 heavy tail", "G5 nested"], fontsize=7)
    ax[1].set_ylabel("gain vs combo (%)")
    ax[1].set_title("(b) two worlds no search saw", fontsize=8)
    ax[1].set_ylim(-22, 80)
    ax[1].legend(fontsize=6, frameon=False, loc="upper left")
    ax[2].plot([int(float(r["condition"].split("=")[1])) for r in dout],
               [100 * fnum(r, "gain_vs_combo") for r in dout], "o-", color="#1f4e79")
    ax[2].set_xlabel("output dimension $d_{out}$")
    ax[2].set_ylabel("gain vs combo (%)")
    ax[2].set_title("(c) truncation scaled with d", fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "final_exam.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    fig_final_exam()
    fig_replication()
    fig_frontier()
    fig_methods()
    fig_decomposition()
    fig_robustness()
    print("wrote", *(str(p.name) for p in sorted(FIG.glob("*.png"))))
