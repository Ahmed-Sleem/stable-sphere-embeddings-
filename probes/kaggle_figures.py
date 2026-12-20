"""The four Kaggle-encoder figures, regenerated from the committed results (no GPU, no notebook).

Run:  python3 probes/kaggle_figures.py

Inputs  results/tables/kaggle_encoder_pooled.csv, _arms.csv, _ablation.csv, _guardrails.csv
        results/raw/kaggle_encoder_all.json  (run x run PIP matrices)
Outputs results/figures/kaggle_{pip_by_arm,stability_vs_usefulness,pip_matrix,ablations}.png

The scatter uses leader lines into a label column instead of annotating in place: ten arms sit inside a
0.12-wide PIP band, so in-place labels are unreadable at print size.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "results" / "csv"
JS = ROOT / "results" / "json"
FIG = ROOT / "docs" / "write-up" / "figures"
C_SPEX, C_RAW, C_OTHER = "#c0392b", "#7f8c8d", "#2c6fbb"


def colour(arm: str) -> str:
    return C_SPEX if arm.startswith("spex") else (C_RAW if arm == "raw" else C_OTHER)


def fig_pip_by_arm(pool: pd.DataFrame, arms: pd.DataFrame):
    ci = arms.groupby("arm").agg(lo=("ci_lo", "mean"), hi=("ci_hi", "mean")).reindex(pool.index)
    fig, ax = plt.subplots(figsize=(7.2, 4.8))
    y = np.arange(len(pool))
    ax.barh(y, pool["S"], color=[colour(a) for a in pool.index], height=0.72)
    ax.errorbar(pool["S"], y, xerr=[pool["S"] - ci["lo"], ci["hi"] - pool["S"]],
                fmt="none", ecolor="k", lw=0.9, capsize=2.5)
    ax.set_yticks(y)
    ax.set_yticklabels(pool.index, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlabel("cross-seed PIP  (lower = more stable geometry)")
    ax.set_title("Six runs of the same encoder, differing only in seed", fontsize=10, pad=16)
    x_raw = pool.loc["raw", "S"]
    ax.axvline(x_raw, color=C_RAW, ls=":", lw=1, zorder=0)
    ax.text(x_raw, 1.004, " the encoder as it is", transform=ax.get_xaxis_transform(),
            fontsize=7, color=C_RAW, va="bottom")
    fig.tight_layout()
    fig.savefig(FIG / "kaggle_pip_by_arm.png", dpi=200)
    plt.close(fig)


def fig_stability_vs_usefulness(pool: pd.DataFrame):
    """Pareto view: x = PIP (log, so the crowded 0.18-0.47 band opens up), y = nDCG@10.

    Points are **numbered** and identified in a side table, not annotated in place: ten arms sit inside a
    0.13-wide PIP band and in-place labels collide at print size. Arms whose PIP agrees to 4e-3 are drawn as
    one numbered point — that grouping is information, not cosmetics: the five SPEX variants are the same
    number to four decimals, and so are `raw` / `gauge_rot` / `gauge_perm`.
    """
    p = pool.sort_values("S")
    groups: list[dict] = []
    for name, row in p.iterrows():
        for g in groups:
            if abs(row["S"] - g["x"]) <= 4e-3 and abs(row["ndcg10"] - g["y"]) <= 4e-3:
                g["members"].append(name)
                break
        else:
            groups.append({"x": row["S"], "y": row["ndcg10"], "members": [name],
                           "cnn": row["class_nn"]})
    fig = plt.figure(figsize=(9.6, 4.6))
    ax = fig.add_axes([0.075, 0.14, 0.56, 0.72])
    ax.set_xscale("log")
    for i, g in enumerate(groups, 1):
        c = C_SPEX if all(m.startswith("spex") for m in g["members"]) else (
            C_RAW if "raw" in g["members"] else C_OTHER)
        ax.scatter([g["x"]], [g["y"]], c=c, s=130, zorder=3, edgecolor="white", linewidth=0.9)
        ax.annotate(str(i), (g["x"], g["y"]), ha="center", va="center", fontsize=7.2,
                    color="white", fontweight="bold", zorder=4)
    ax.xaxis.set_major_locator(matplotlib.ticker.FixedLocator([0.2, 0.3, 0.5, 0.8, 1.2, 1.6]))
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xlabel("cross-seed PIP  (log scale; lower = more stable geometry)")
    ax.set_ylabel("nDCG@10  (labelled retrieval; higher = more useful)")
    ax.set_title("Stability is worthless if the geometry stops being useful", fontsize=10)
    yr = pool["ndcg10"]
    ax.set_ylim(yr.min() - 0.03, yr.max() + 0.025)
    ax.axhline(pool.loc["raw", "ndcg10"], color=C_RAW, ls=":", lw=1, zorder=0)
    ax.annotate("the encoder as it is", (p["S"].max(), pool.loc["raw", "ndcg10"]),
                xytext=(0, 5), textcoords="offset points", fontsize=7, color=C_RAW, ha="right")
    ax.grid(alpha=0.22, lw=0.6, axis="y")

    ax_t = fig.add_axes([0.665, 0.10, 0.325, 0.80])
    ax_t.axis("off")
    head = f"{'':>2} {'arm':<20}{'PIP':>7}{'class-NN':>10}"
    lines = [head]
    for i, g in enumerate(groups, 1):
        lab = g["members"][0] + (f" ×{len(g['members'])}" if len(g["members"]) > 1 else "")
        lines.append(f"{i:>2} {lab:<20}{g['x']:>7.3f}{g['cnn']:>10.3f}")
    ax_t.text(0, 0.97, "\n".join(lines), va="top", ha="left", fontsize=7.6, family="monospace")
    ax_t.text(0, 0.20,
              "×5: spex_b1/b2/b6/h1/norand, the same number\nto four decimals.  "
              "×3: raw / gauge_rot / gauge_perm.\n\n"
              "whiten is the most stable arm and the least\nuseful on both columns: it flattens the space\n"
              "until all pairs look alike. Without the y-axis\nthis would read as the winner.",
              va="top", ha="left", fontsize=7.4, color="#333333")
    fig.savefig(FIG / "kaggle_stability_vs_usefulness.png", dpi=200)
    plt.close(fig)


def fig_pip_matrix():
    d = json.loads((JS / "kaggle_encoder_all.json").read_text())
    keys = sorted(d["arms"])
    fig, axes = plt.subplots(1, len(keys), figsize=(4.0 * len(keys), 3.3))
    for ax, k in zip(np.atleast_1d(axes), keys):
        pair = []
        for arm in ("raw", "spex_b1"):
            D = np.asarray(d["arms"][k][arm]["stability"]["pip_matrix"], float)
            pair.append(D[np.triu_indices_from(D, 1)].mean())
        D = np.asarray(d["arms"][k]["spex_b1"]["stability"]["pip_matrix"], float)
        Dr = np.asarray(d["arms"][k]["raw"]["stability"]["pip_matrix"], float)
        # one panel per dataset, two half-matrices: raw (upper) vs SPEX (lower)
        M = np.triu(Dr) + np.tril(D, -1)
        im = ax.imshow(M, cmap="magma_r", vmin=0, vmax=max(pair) * 1.05)
        ax.set_title(f"{k.split('|')[0]}\nupper: raw (mean {pair[0]:.3f})   "
                     f"lower: SPEX (mean {pair[1]:.3f})", fontsize=8)
        ax.set_xlabel("run")
        ax.set_ylabel("run")
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    fig.suptitle("run-to-run geometry distance: SPEX is unstable where the encoder is stable", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / "kaggle_pip_matrix.png", dpi=200)
    plt.close(fig)


def fig_ablations(abl: pd.DataFrame):
    t = abl.groupby("row")[["PIP"]].mean()
    keep = [f"keep{k}" for k in (10, 32, 64, 106, 128)]
    keep_per_ds = abl[abl["row"].isin(keep)].pivot_table(index="row", columns="dataset", values="PIP")
    keep_per_ds = keep_per_ds.reindex(keep)
    loo = [r for r in ("no_pca", "no_ema", "no_view", "no_spec", "no_agg_agree") if r in t.index]
    heads = [r for r in ("heads1", "heads2", "heads3", "heads6") if r in t.index]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.4, 4.0), gridspec_kw={"width_ratios": [1, 1.15]})
    ks = [int(r[4:]) for r in keep]
    for ds in keep_per_ds.columns:
        a1.plot(ks, keep_per_ds[ds].values, marker="o", ms=4, label=str(ds).split("|")[0], lw=1.4)
    a1.set_xlabel("rank kept (gram_clip)")
    a1.set_ylabel("cross-seed PIP")
    a1.set_title("the rank clip is the whole story — and it points the wrong way", fontsize=9)
    a1.legend(fontsize=7.5)
    a1.grid(alpha=0.25, lw=0.6)
    rows = heads + loo
    vals = [t.loc[r, "PIP"] for r in rows]
    a2.barh(np.arange(len(rows)), vals,
            color=[C_OTHER] * len(heads) + ["#8e44ad"] * len(loo), height=0.7)
    a2.set_yticks(np.arange(len(rows)))
    a2.set_yticklabels(rows, fontsize=8)
    a2.invert_yaxis()
    a2.axvline(t.loc["keep10", "PIP"], color="k", ls=":", lw=1)
    a2.text(t.loc["keep10", "PIP"], 1.004, "frozen genome", transform=a2.get_xaxis_transform(),
            fontsize=7, ha="center", va="bottom")
    a2.set_xlabel("cross-seed PIP")
    a2.set_title("six heads vs one: no effect.  PCA init: the only atom that acts", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "kaggle_ablations.png", dpi=200)
    plt.close(fig)


def fig_calibration():
    """Local CPU test vs the GPU run, and the 2x2x2 ladder that says the sign is not a data effect."""
    cmp_path = CSV / "realtext_compare_quick.csv"
    lad_path = CSV / "calib_ladder.csv"
    if not (cmp_path.exists() and lad_path.exists()):
        print("  (calibration figure skipped: run probes/realtext_lab.py and probes/calib_ladder.py first)")
        return
    cmp = pd.read_csv(cmp_path).sort_values("gpu_PIP")
    lad = pd.read_csv(lad_path)
    fig = plt.figure(figsize=(11.4, 5.0))
    ax = fig.add_axes([0.105, 0.22, 0.375, 0.62])
    y = np.arange(len(cmp))
    h = 0.38
    ax.barh(y - h / 2, cmp["gpu_PIP"], height=h, color="#e0e0e0", edgecolor="#999", label="GPU (MiniLM, T4)")
    ax.barh(y + h / 2, cmp["local_PIP"], height=h, color=C_OTHER, label="local (real text, CPU)")
    ax.set_yticks(y)
    ax.set_yticklabels(cmp["arm"], fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlabel("cross-seed PIP")
    ax.set_title("the local test reproduces the GPU ordering\n"
                 "Spearman +0.97 (15 arms) · +0.90 without the SPEX variants", fontsize=9)
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, frameon=False)
    ax.grid(alpha=0.2, lw=0.6, axis="x")

    ax2 = fig.add_axes([0.575, 0.22, 0.40, 0.62])
    cells = [r.cell for r in lad.itertuples()]
    vals = lad["delta_spex_minus_raw"].values
    cols = [C_SPEX if v > 0 else C_OTHER for v in vals]
    ax2.bar(np.arange(len(vals)), vals, color=cols, width=0.7)
    ax2.axhline(0, color="k", lw=1)
    ax2.set_xticks(np.arange(len(vals)))
    ax2.set_xticklabels(cells, fontsize=7.2)
    ax2.set_xlabel("cell:  data (0 synthetic / 1 real) · init (0 per-run / 1 shared) · width (0: 12 / 1: 128)",
                   fontsize=7.4)
    ax2.set_ylabel("ΔPIP  (spex − raw; > 0 = spex loses)")
    ax2.set_title("post-hoc SPEX loses in all 8 cells of the ladder\n"
                  "(data × init × width) — so the old verdict was not a data effect", fontsize=9)
    ax2.grid(alpha=0.2, lw=0.6, axis="y")
    fig.savefig(FIG / "calib_local_vs_gpu.png", dpi=200)
    plt.close(fig)


def main():
    pool = pd.read_csv(CSV / "kaggle_encoder_pooled.csv", index_col=0)
    arms = pd.read_csv(CSV / "kaggle_encoder_arms.csv")
    abl = pd.read_csv(CSV / "kaggle_encoder_ablation.csv")
    FIG.mkdir(parents=True, exist_ok=True)
    fig_pip_by_arm(pool, arms)
    fig_stability_vs_usefulness(pool)
    fig_pip_matrix()
    fig_ablations(abl)
    fig_calibration()
    for f in ("kaggle_pip_by_arm", "kaggle_stability_vs_usefulness", "kaggle_pip_matrix",
              "kaggle_ablations", "calib_local_vs_gpu"):
        print("wrote", (FIG / f"{f}.png").relative_to(ROOT))


if __name__ == "__main__":
    main()
