"""What makes the CPU proxy say "SPEX wins" and the GPU run say "SPEX loses"? A factorial ladder.

THE THREE CANDIDATE CAUSES
  The proxy (`code/stability_lab.py`) and the GPU run differ in many ways, but only three plausibly
  change the *verdict*, because they change the variance a stability intervention has to remove:

    DATA   synthetic cluster mixtures (Gaussian, isotropic-ish)   vs   real text (anisotropic, low-rank)
    INIT   every run starts from a different random matrix         vs   every run starts from the same
                                                                       pretrained checkpoint
    WIDTH  the encoder writes 12 dims and the clip keeps 10 (83%)  vs   128 dims and the clip keeps 10 (8%)

  Nothing else in this file varies. The objective (two-view InfoNCE on a linear map, 200 steps), the
  seeds, the anchor count, the arm code (imported from the GPU runner) and the metrics are identical in
  every cell, so a difference between cells is attributable to the flags.

DESIGN
  2 x 2 x 2 = 8 cells, each with the reduced slate {raw, standardise, whiten, spectral_r, spex_b1,
  gauge_rot}: six encoder runs per cell, pooled PIP over the 15 run pairs, and the paired delta
  Delta PIP = PIP(spex) - PIP(raw). The verdict flips where that delta changes sign.

  `spex` is the frozen genome (heads=6, steps=1, init=pca, ema=0.8, view=2.0, gram_clip=10, frame
  spectrum) exactly as carried into the GPU run — no re-tuning in any cell.

USAGE
  python3 probes/calib_ladder.py            # ~4-6 min on 2 vCPU
  python3 probes/calib_ladder.py --cells D1_I1_W1   # one cell
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

import realtext_lab as LZ                                                    # noqa: E402

OUT_JSON = ROOT / "results" / "json"
OUT_CSV = ROOT / "results" / "csv"
SEEDS = (11, 12, 13, 14, 15, 16)
LADDER_ARMS = ("raw", "standardise", "whiten", "spectral_r", "spex_b1", "gauge_rot")
ANCHORS, TRAIN = 350, 900
FT = dict(LZ.FT)                       # same fine-tune as the real-text lab: 200 steps, InfoNCE


# ----------------------------------------------------------------------------------------------- data
def synth_features(seed: int = 31, n_classes: int = 4, dim: int = 384, n: int = None) -> np.ndarray:
    """A cluster mixture at the *same width* as the real features.

    The recipe is `stability_lab.data("G1_mixture")` — centres plus isotropic noise — lifted to 384 dims
    so that the DATA flag can be flipped without also changing the width. Isotropic by construction: that
    is the property under test.
    """
    n = n or (TRAIN + ANCHORS + 120)
    rng = np.random.default_rng(seed)
    labels = np.repeat(np.arange(n_classes), int(np.ceil(n / n_classes)))[:n]
    centres = rng.normal(size=(n_classes, dim))
    X = centres[labels] * 1.1 + 0.75 * rng.normal(size=(n, dim))
    return LZ._rnorm(X)


def real_features(corpus: str = "agnews") -> np.ndarray:
    texts, labels = LZ.load_corpus(corpus)
    sl = LZ.make_slices(texts, labels)
    F, _, _ = LZ.build_features(sl)
    return np.vstack([F["train"], F["anchor"], F["query"]])


# ------------------------------------------------------------------------------------------- the run
def init_map(d_in: int, d_out: int, mode: str, X: np.ndarray, seed: int) -> np.ndarray:
    """`shared` = the deterministic PCA basis every run starts from; `random` = a fresh draw per run."""
    if mode == "shared":
        U, _, _ = np.linalg.svd(X - X.mean(0, keepdims=True), full_matrices=False)
        V = U[:, :d_out] if U.shape[0] >= d_out else np.linalg.qr(
            np.random.default_rng(0).normal(size=(d_in, d_out)))[0]
        return V.T[:, :d_in] if V.shape[0] == d_in else np.linalg.qr(
            np.random.default_rng(0).normal(size=(d_in, d_out)))[0].T
    rng = np.random.default_rng(seed + 77_000)
    return rng.normal(size=(d_out, d_in)) / np.sqrt(d_in)


def finetune_map(F: np.ndarray, W0: np.ndarray, seed: int, cfg: dict) -> tuple[np.ndarray, np.ndarray]:
    """The same two-view InfoNCE as `realtext_lab.finetune`, but from a given starting map."""
    rng = np.random.default_rng(seed)
    n, d_in = F.shape
    d_out = W0.shape[0]
    W, b = W0.copy(), np.zeros(d_out)
    mW, vW = np.zeros_like(W), np.zeros_like(W)
    mb, vb = np.zeros_like(b), np.zeros_like(b)
    b1, b2, eps = 0.9, 0.999, cfg["adam_eps"]
    temp, keep = cfg["temp"], cfg["keep"]
    for t in range(1, cfg["steps"] + 1):
        idx = rng.choice(n, cfg["batch"], replace=False)
        A0 = F[idx]
        A = A0 * (rng.random(A0.shape) < keep) / keep
        B = A0 * (rng.random(A0.shape) < keep) / keep
        Ua, Ub = A @ W.T + b, B @ W.T + b
        na, nb = np.linalg.norm(Ua, axis=1, keepdims=True), np.linalg.norm(Ub, axis=1, keepdims=True)
        Za, Zb = Ua / np.maximum(na, 1e-12), Ub / np.maximum(nb, 1e-12)
        S = np.exp((Za @ Zb.T) / temp - ((Za @ Zb.T) / temp).max(1, keepdims=True))
        P = S / S.sum(1, keepdims=True)
        m = P.shape[0]
        dS = P.copy()
        dS[np.arange(m), np.arange(m)] -= 1.0
        dS /= m
        dZa, dZb = (dS @ Zb) / temp, (dS.T @ Za) / temp
        dUa = (dZa - Za * np.sum(dZa * Za, 1, keepdims=True)) / np.maximum(na, 1e-12)
        dUb = (dZb - Zb * np.sum(dZb * Zb, 1, keepdims=True)) / np.maximum(nb, 1e-12)
        gW = dUa.T @ A + dUb.T @ B + cfg["wd"] * W
        gb = dUa.sum(0) + dUb.sum(0)
        for p, g, mp, vp in ((W, gW, mW, vW), (b, gb, mb, vb)):
            mp *= b1
            mp += (1 - b1) * g
            vp *= b2
            vp += (1 - b2) * g * g
            p -= cfg["lr"] * (mp / (1 - b1 ** t)) / (np.sqrt(vp / (1 - b2 ** t)) + eps)
    return W, b


# ---------------------------------------------------------------------------------------------- cells
def run_cell(R, data_kind: str, init_kind: str, width: int, arms_by_name: dict, corpus="agnews") -> dict:
    Xall = real_features(corpus) if data_kind == "real" else synth_features()
    labels = np.repeat(np.arange(4), int(np.ceil(len(Xall) / 4)))[:len(Xall)] if data_kind == "synth" else None
    if labels is None:
        texts, lab = LZ.load_corpus(corpus)
        sl = LZ.make_slices(texts, lab)
        labels = np.concatenate([sl["train"][2], sl["anchor"][2], sl["query"][2]])
    Ftr, Fa = Xall[:TRAIN], Xall[TRAIN:TRAIN + ANCHORS]
    ay = labels[TRAIN:TRAIN + ANCHORS]
    ngroups = int(ay.max()) + 1
    G_ref = R.gram(Fa)
    G_lab = R.gram(np.eye(ngroups)[ay])

    runs = []
    for seed in SEEDS:
        W0 = init_map(Ftr.shape[1], width, init_kind, Ftr, seed)
        W, b = finetune_map(Ftr, W0, seed, FT)
        runs.append(LZ._rnorm(Fa @ W.T + b))

    out = {"data": data_kind, "init": init_kind, "width": width, "arms": {}}
    for name in LADDER_ARMS:
        Zs = [R.apply_arm(Za, arms_by_name[name], d=width, seed=SEEDS[i]) for i, Za in enumerate(runs)]
        Gs = [R.gram(Z) for Z in Zs]
        D = R.pip_matrix(Gs, G_ref)
        stats = R.arm_pair_stats(Gs, G_ref)
        q = R.quality(Zs[0], ay, G_ref)
        out["arms"][name] = {"S": float(stats["pip_mean"]), "matrix": np.round(D, 6).tolist(),
                             "class_nn": q["class_nn_purity"], "eff_rank": q["effective_rank"]}
    out["delta_spex"] = out["arms"]["spex_b1"]["S"] - out["arms"]["raw"]["S"]
    out["ratio_spex"] = out["arms"]["spex_b1"]["S"] / max(out["arms"]["raw"]["S"], 1e-12)
    out["verdict"] = "spex wins" if out["delta_spex"] < 0 else "spex loses"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", nargs="*", default=None, help="e.g. D1_I1_W0 (1=real/shared/128)")
    ap.add_argument("--corpus", default="agnews")
    args = ap.parse_args(argv)

    R = LZ.load_runner()
    arms_by_name = {a.name: a for a in R.arm_slate()}
    cells = []
    grid = list(itertools.product(("synth", "real"), ("random", "shared"), (12, 128)))
    for d, i, w in grid:
        tag = (f"D{1 if d == 'real' else 0}_I{1 if i == 'shared' else 0}"
               f"_W{1 if w == 128 else 0}")
        if args.cells and tag not in args.cells:
            continue
        cells.append((tag, d, i, w))

    results = {}
    t0 = time.time()
    for tag, d, i, w in cells:
        t = time.time()
        res = run_cell(R, d, i, w, arms_by_name, corpus=args.corpus)
        results[tag] = res
        print(f"{tag}  data={d:5s} init={i:6s} width={w:3d}  "
              f"raw {res['arms']['raw']['S']:.3f}  spex {res['arms']['spex_b1']['S']:.3f}  "
              f"delta {res['delta_spex']:+.3f}  -> {res['verdict']}   ({time.time() - t:.1f}s)", flush=True)
    (OUT_JSON).mkdir(parents=True, exist_ok=True)
    (OUT_JSON / "calib_ladder.json").write_text(json.dumps(
        {"cells": results, "config": dict(FT, seeds=list(SEEDS), train=TRAIN, anchors=ANCHORS,
                                          corpus=args.corpus, arms=list(LADDER_ARMS)),
         "wall_s": round(time.time() - t0, 1)}, indent=1) + "\n")

    import csv as _csv
    OUT_CSV.mkdir(parents=True, exist_ok=True)
    with (OUT_CSV / "calib_ladder.csv").open("w", newline="") as f:
        w = _csv.writer(f)
        w.writerow(["cell", "data", "init", "width"] + [f"{a}_PIP" for a in LADDER_ARMS]
                   + ["delta_spex_minus_raw", "ratio", "verdict"])
        for tag, res in results.items():
            w.writerow([tag, res["data"], res["init"], res["width"]]
                       + [round(res["arms"][a]["S"], 5) for a in LADDER_ARMS]
                       + [round(res["delta_spex"], 5), round(res["ratio_spex"], 4), res["verdict"]])
    print(f"\nwrote results/raw/calib_ladder.json · results/tables/calib_ladder.csv  ({time.time() - t0:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
