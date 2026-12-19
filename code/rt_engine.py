"""Engine for the real-text genetic campaign: one fine-tune recipe, ten training-time mechanisms.

WHY IN-TRAINING
  `docs/records/CALIBRATION_RESULTS.md` §4 showed that the run-to-run variance of a fine-tuned encoder
  cannot be removed from outside it: every post-hoc transformation in the GPU slate either bought nothing
  or bought stability by destroying geometry. PROTOCOL §8 says the same thing from the other side — only
  methods integrated into training may advance to stage 5. So every candidate here is a change to the
  *fine-tune*, and the post-hoc arms are baselines that a candidate has to beat.

THE RUN
  Shared pretrained start (TF-IDF -> SVD(384) features fitted on the training slice only), then 200 Adam
  steps of two-view InfoNCE on a 384->384 map started at the identity. Seeds differ only in batch order
  and dropout masks, exactly as in `code/realtext_lab.py` — the instrument that was calibrated to
  reproduce the GPU verdict (Spearman +0.97).

THE MECHANISMS (each is one field of `Cfg`; `Cfg()` is the plain recipe, `raw`)
  wd_pre   pull the map toward the pretrained identity: grad += wd_pre * (W - I)          trust region
  ema      Polyak-average the weights over the last part of the run                       smoother path
  cov_reg  push the batch second-moment matrix toward the identity (VICReg-style)         decorrelation
  noise    Gaussian feature noise, sigma                                                  augmentation
  keep     dropout keep-rate of each view                                                augmentation
  batch    negatives per step                                                            contrastive sharpness
  temp     InfoNCE temperature                                                          contrastive sharpness
  views    2 (asymmetric) or 3 (symmetric, two extra terms)                               view consistency
  clip_r   project W to its top-r singular directions after every step                    rank constraint
  steps    early stopping                                                                regularisation

  Nothing here reads the other runs, and nothing here is fitted on the anchor or query slices.

METRICS AND ELIGIBILITY  (PROTOCOL §8, threshold re-derived for this instrument — see rt_campaign.py)
  PIP over all run pairs against the frozen (pre-fine-tune) reference Gram; class-NN, nDCG@10,
  Recall@100, MRR through the same linear query extension the GPU run used; effective rank; hubness.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

CORPORA = ("agnews", "reuters", "trec")
SEARCH_SEEDS = (11, 12, 13, 14)
HOLDOUT_SEEDS = (15, 16)
SEARCH_CORPORA = ("agnews", "trec")      # selection
HOLDOUT_CORPORA = ("reuters",)           # never used for selection


@dataclass(frozen=True)
class Cfg:
    """A candidate: the plain recipe plus at most a few mechanisms turned on."""
    steps: int = 200
    batch: int = 32
    lr: float = 4.0e-4
    temp: float = 0.05
    keep: float = 0.90
    wd_pre: float = 0.0
    ema: float = 0.0
    cov_reg: float = 0.0
    noise: float = 0.0
    views: int = 2
    clip_r: int = 0
    sup: int = 0            # 1 = supervised contrastive on the TRAIN labels (test labels never used)
    name: str = "raw"

    def d(self) -> dict:
        return asdict(self)


# ------------------------------------------------------------------------------------- data + features
def load_runner():
    import os
    os.environ.setdefault("SPEX_SKIP_DRIVER", "1")
    spec = importlib.util.spec_from_file_location("spex_kaggle_rt", ROOT / "kaggle" / "spex_kaggle.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def corpus_features(corpus: str):
    """Cached features + labels for one corpus (TF-IDF/SVD is deterministic, so this is a file cache)."""
    import realtext_lab as LZ
    cache = ROOT / "results" / "cache" / f"rt_feat_{corpus}.npz"
    if cache.exists():
        z = np.load(cache, allow_pickle=True)
        return {k: z[k] for k in ("train", "anchor", "query", "ay", "qy", "ty")}
    texts, labels = LZ.load_corpus(corpus)
    sl = LZ.make_slices(texts, labels)
    F, ay, qy = LZ.build_features(sl)
    out = {"train": F["train"], "anchor": F["anchor"], "query": F["query"], "ay": ay, "qy": qy,
           "ty": sl["train"][2]}
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(cache, **out)
    return out


# ----------------------------------------------------------------------------------------- the fine-tune
def _rnorm(A):
    return A / np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-12)


def _clip_map(W: np.ndarray, r: int) -> np.ndarray:
    if r <= 0 or r >= min(W.shape):
        return W
    U, s, Vt = np.linalg.svd(W, full_matrices=False)
    s = s.copy()
    s[r:] = 0.0
    return (U * s) @ Vt


def finetune(F: np.ndarray, seed: int, cfg: Cfg, y: np.ndarray | None = None) -> np.ndarray:
    """One run. Returns the 384-d map W; the caller embeds with `rnorm(X @ W)`."""
    rng = np.random.default_rng(seed)
    n, d = F.shape
    W = np.eye(d)
    b = np.zeros(d)
    mW, vW = np.zeros_like(W), np.zeros_like(W)
    mb, vb = np.zeros_like(b), np.zeros_like(b)
    b1, b2, eps = 0.9, 0.999, 1e-8
    W_ema = W.copy()
    n_ema = 0
    eye = np.eye(d)

    for t in range(1, cfg.steps + 1):
        idx = rng.choice(n, min(cfg.batch, n), replace=False)
        A0 = F[idx]
        if cfg.noise > 0:
            A0 = A0 + cfg.noise * rng.normal(size=A0.shape)
        Va = A0 * (rng.random(A0.shape) < cfg.keep) / cfg.keep
        Vb = A0 * (rng.random(A0.shape) < cfg.keep) / cfg.keep
        views = [(Va, Vb, np.arange(len(idx)), np.arange(len(idx)))]
        if cfg.views >= 3:                       # symmetric: two extra cross terms
            Vc = A0 * (rng.random(A0.shape) < cfg.keep) / cfg.keep
            views += [(Va, Vc, np.arange(len(idx)), np.arange(len(idx))),
                      (Vb, Vc, np.arange(len(idx)), np.arange(len(idx)))]
        gW = np.zeros_like(W)
        gb = np.zeros_like(b)
        yb = y[idx] if (cfg.sup and y is not None) else None
        for (P, Q, _, _) in views:
            Up, Uq = P @ W + b, Q @ W + b
            nup, nuq = np.linalg.norm(Up, axis=1, keepdims=True), np.linalg.norm(Uq, axis=1, keepdims=True)
            Zp, Zq = Up / np.maximum(nup, 1e-12), Uq / np.maximum(nuq, 1e-12)
            S = (Zp @ Zq.T) / cfg.temp
            S = S - S.max(1, keepdims=True)
            Psm = np.exp(S)
            Psm /= Psm.sum(1, keepdims=True)
            m = Psm.shape[0]
            if yb is not None:
                pos = (yb[:, None] == yb[None, :]) & ~np.eye(m, dtype=bool)
                npos = pos.sum(1, keepdims=True)
                tgt = np.where(npos > 0, pos / np.maximum(npos, 1), np.eye(m))
                dS = (Psm - tgt) / m / len(views)
            else:
                dS = Psm.copy()
                dS[np.arange(m), np.arange(m)] -= 1.0
                dS /= m * len(views)
            dZp, dZq = (dS @ Zq) / cfg.temp, (dS.T @ Zp) / cfg.temp
            dUp = (dZp - Zp * np.sum(dZp * Zp, 1, keepdims=True)) / np.maximum(nup, 1e-12)
            dUq = (dZq - Zq * np.sum(dZq * Zq, 1, keepdims=True)) / np.maximum(nuq, 1e-12)
            gW += dUp.T @ P + dUq.T @ Q
            gb += dUp.sum(0) + dUq.sum(0)
        if cfg.cov_reg > 0:
            # pull the batch second-moment of the first view's output toward the identity
            U = Va @ W + b
            Z = _rnorm(U)
            C = (Z.T @ Z) / Z.shape[0]
            dZ = cfg.cov_reg * (4.0 / Z.shape[0]) * (Z @ (C - np.eye(C.shape[0])))
            dU = (dZ - Z * np.sum(dZ * Z, 1, keepdims=True)) / np.maximum(
                np.linalg.norm(U, axis=1, keepdims=True), 1e-12)
            gW += Va.T @ dU
            gb += dU.sum(0)
        if cfg.wd_pre > 0:
            gW += cfg.wd_pre * (W - eye)
        for p, g, mp, vp in ((W, gW, mW, vW), (b, gb, mb, vb)):
            mp *= b1
            mp += (1 - b1) * g
            vp *= b2
            vp += (1 - b2) * g * g
            p -= cfg.lr * (mp / (1 - b1 ** t)) / (np.sqrt(vp / (1 - b2 ** t)) + eps)
        if cfg.clip_r > 0:
            W = _clip_map(W, cfg.clip_r)
        if cfg.ema > 0:
            W_ema = cfg.ema * W_ema + (1 - cfg.ema) * W if n_ema else W
            n_ema += 1
    return (W_ema if (cfg.ema > 0 and n_ema) else W), b


# ---------------------------------------------------------------------------------------- post-hoc arms
def apply_post(Z: np.ndarray, name: str, d: int = 128, seed: int = 0) -> np.ndarray:
    """The post-hoc baselines of the GPU slate, so a candidate has to beat them too."""
    Z = np.asarray(Z, np.float64)
    if name == "raw":
        return _rnorm(Z)
    if name == "standardise":
        Zc = Z - Z.mean(0, keepdims=True)
        return _rnorm(Zc / np.maximum(Zc.std(0, keepdims=True), 1e-9))
    if name == "whiten":
        Zc = Z - Z.mean(0, keepdims=True)
        U, s, Vt = np.linalg.svd(Zc, full_matrices=False)
        return _rnorm(Zc @ (Vt.T / np.maximum(s, 1e-9)) @ Vt)
    if name.startswith("abtt"):                     # all-but-the-top-k directions removed
        k = int(name[4:])
        Zc = Z - Z.mean(0, keepdims=True)
        U, s, Vt = np.linalg.svd(Zc, full_matrices=False)
        keep = Vt[k:]
        return _rnorm(Zc @ keep.T)
    if name.startswith("clip"):                     # rank truncation to r dims
        r = int(name[4:])
        U, s, Vt = np.linalg.svd(Z, full_matrices=False)
        return _rnorm(U[:, :r] * s[:r])


# --------------------------------------------------------------------------------------------- metrics
def embed_runs(F, seeds, cfg: Cfg) -> dict:
    """Anchor and query embeddings for every seed under one configuration."""
    out = {"Xa": [], "Xq": []}
    for seed in seeds:
        W, b = finetune(F["train"], seed, cfg, y=F.get("ty") if isinstance(F, dict) else None)
        out["Xa"].append(_rnorm(F["anchor"] @ W + b))
        out["Xq"].append(_rnorm(F["query"] @ W + b))
    return out


def evaluate(R, Zas, Zqs, F, post: str = "raw") -> dict:
    """PIP + usefulness for one set of runs, after an optional post-hoc baseline.

    A post-hoc arm is an affine map on the anchor embeddings; the same map is applied to the queries by
    fitting the linear extension on the anchors (the GPU runner's own rule), never by refitting on queries.
    """
    ay, qy = F["ay"], F["qy"]
    G_ref = R.gram(F["anchor"])
    Zs, Qs = [], []
    for Za, Zq in zip(Zas, Zqs):
        Zp = apply_post(Za, post)
        Zs.append(Zp)
        if post == "raw":
            Qs.append(Zq)
        else:
            Wf, _, _ = R.fit_linear_extension(_rnorm(Za), Zp)
            Qs.append(_rnorm(np.hstack([_rnorm(Zq), np.ones((Zq.shape[0], 1))]) @ Wf))
    Gs = [R.gram(Z) for Z in Zs]
    D = R.pip_matrix(Gs, G_ref)
    stats = R.arm_pair_stats(Gs, G_ref)
    qs = [R.quality(Z, ay, G_ref) for Z in Zs]
    ret = [R.retrieval_metrics(Zq, Z, qy, ay) for Z, Zq in zip(Zs, Qs)]
    return {
        "S": float(stats["pip_mean"]),
        "rho": float(stats["rho_mean"]),
        "jaccard10": float(stats["jaccard@10_mean"]),
        "class_nn": float(np.mean([q["class_nn_purity"] for q in qs])),
        "eff_rank": float(np.mean([q["effective_rank"] for q in qs])),
        "gram_std": float(np.mean([q["gram_offdiag_std"] for q in qs])),
        "hubness": float(np.mean([q["hubness_skew@10"] for q in qs])),
        "ndcg10": float(np.mean([r["ndcg@10"] for r in ret])),
        "recall100": float(np.mean([r["recall@100"] for r in ret])),
        "mrr": float(np.mean([r["mrr"] for r in ret])),
        "matrix": D.tolist(),
    }
