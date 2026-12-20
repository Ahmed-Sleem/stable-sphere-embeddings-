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
  and dropout masks, exactly as in `probes/realtext_lab.py` — the instrument that was calibrated to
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
  gram_w   distill the batch Gram toward the frozen pretrained Gram                        structure anchor
  proto_w  centre loss toward running class prototypes (train labels)                      attractor
  neg_k    keep only the k hardest negatives in the InfoNCE denominator                    harder signal
  queue    memory queue of past embeddings as extra negatives                              more negatives
  tta      average K dropout-masked embeddings at inference                               output averaging
  temp_end anneal the temperature from `temp` to `temp_end`                               annealing
  sched    shape of that annealing ramp: linear | cos | step50 | step75 | hold50            annealing
  adapt    "" | "entropy": feedback controller on the number of effective negatives      adaptive temp
  adapt_eta  controller gain (log-temperature per step)                                   adaptive temp
  neff_start / neff_end  target effective-negatives schedule (as a fraction of the batch)  adaptive temp
  contrast_w  pin the batch Gram's off-diagonal spread to the pretrained value             contrast anchor
  contrast_ref  the value to pin it to (<0 = measured on the first batch)                  contrast anchor
  fixed_order  1 = draw the batch order from a seed-independent stream                     source isolation
  fixed_masks  1 = draw the dropout masks from a seed-independent stream                   source isolation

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
    gram_w: float = 0.0     # distill the batch Gram toward the frozen pretrained Gram (structure anchor)
    proto_w: float = 0.0    # centre loss: pull embeddings toward running class prototypes
    neg_k: int = 0          # >0: keep only the k hardest negatives in the denominator
    queue: int = 0          # >0: memory queue of past embeddings as extra negatives
    tta: int = 1            # >1: average this many dropout-masked embeddings at inference
    temp_end: float = -1.0  # >=0: anneal the temperature from `temp` to `temp_end`
    sched: str = "linear"   # annealing ramp: linear | cos | step50 | step75 | hold50
    adapt: str = ""         # "" | "entropy" | "neff" (bisect to a target) | "scale" (k * batch spread)
    scale_kappa: float = 4.0  # adapt="scale": temperature = kappa * std(batch cross-view similarities)
    adapt_eta: float = 0.15 # controller gain, in log-temperature per step
    neff_start: float = 0.8 # target effective negatives at step 1, as a fraction of the batch
    neff_end: float = 0.06  # ... at the last step
    contrast_w: float = 0.0 # pin the batch Gram's off-diagonal spread to the pretrained value
    contrast_ref: float = -1.0  # <0: measured from the first batch
    fixed_order: int = 0    # 1: batch order from a seed-independent stream (P3 source isolation)
    fixed_masks: int = 0    # 1: dropout masks from a seed-independent stream (P3 source isolation)
    trace: int = 0          # 1: record (step, temp, batch similarity spread) into E.TRACE for diagnostics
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


def temp_at(cfg: Cfg, t: int) -> float:
    """Temperature at step t (0-based). `temp_end < 0` means constant `temp`."""
    if cfg.temp_end < 0:
        return cfg.temp
    f = float(np.clip((t - 1) / max(1, cfg.steps - 1), 0.0, 1.0))
    w = {"cos": 0.5 - 0.5 * np.cos(np.pi * f),
         "step50": 1.0 if f >= 0.50 else 0.0,
         "step75": 1.0 if f >= 0.75 else 0.0,
         "hold50": min(1.0, f / 0.50)}.get(cfg.sched, f)
    return float(cfg.temp + (cfg.temp_end - cfg.temp) * w)


TRACE: list = []        # diagnostic trace, filled by finetune() when cfg.trace is set


def neff_target(cfg: Cfg, t: int, m: int) -> float:
    """Target number of effective negatives at step t (geometric path from neff_start to neff_end)."""
    f = float(np.clip((t - 1) / max(1, cfg.steps - 1), 0.0, 1.0))
    lo = max(1.02, cfg.neff_end * m)
    hi = max(lo, cfg.neff_start * m)
    return float(hi * (lo / hi) ** f)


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
    queue_bank = None
    protos = None
    eye = np.eye(d)
    log_corr = 0.0                  # adaptive-temperature correction, in log-temperature
    rng_order = np.random.default_rng(90210) if cfg.fixed_order else rng
    rng_mask = np.random.default_rng(90211) if cfg.fixed_masks else rng
    contrast_ref = float(cfg.contrast_ref)

    for t in range(1, cfg.steps + 1):
        idx = rng_order.choice(n, min(cfg.batch, n), replace=False)
        A0 = F[idx]
        if cfg.noise > 0:
            A0 = A0 + cfg.noise * rng.normal(size=A0.shape)
        Va = A0 * (rng_mask.random(A0.shape) < cfg.keep) / cfg.keep
        Vb = A0 * (rng_mask.random(A0.shape) < cfg.keep) / cfg.keep
        temp = temp_at(cfg, t) * float(np.exp(log_corr))
        views = [(Va, Vb, np.arange(len(idx)), np.arange(len(idx)))]
        if cfg.views >= 3:                       # symmetric: two extra cross terms
            Vc = A0 * (rng_mask.random(A0.shape) < cfg.keep) / cfg.keep
            views += [(Va, Vc, np.arange(len(idx)), np.arange(len(idx))),
                      (Vb, Vc, np.arange(len(idx)), np.arange(len(idx)))]
        gW = np.zeros_like(W)
        gb = np.zeros_like(b)
        yb = y[idx] if (cfg.sup and y is not None) else None
        for vi, (P, Q, _, _) in enumerate(views):
            Up, Uq = P @ W + b, Q @ W + b
            nup, nuq = np.linalg.norm(Up, axis=1, keepdims=True), np.linalg.norm(Uq, axis=1, keepdims=True)
            Zp, Zq = Up / np.maximum(nup, 1e-12), Uq / np.maximum(nuq, 1e-12)
            logits = Zp @ Zq.T
            if cfg.queue > 0 and queue_bank is not None and len(queue_bank):
                logits = np.hstack([logits, Zp @ queue_bank.T])
            S = logits / temp
            S = S - S.max(1, keepdims=True)
            Psm = np.exp(S)
            Psm /= Psm.sum(1, keepdims=True)
            m, ncol = Psm.shape
            if cfg.adapt == "scale" and vi == 0:
                # closed form: the temperature that keeps a *fixed* sharpness scales with how spread out the
                # batch's similarities are, so no clock and no bisection -- one multiplication per step
                iu_s = np.triu_indices(m, 1)
                temp = float(np.clip(cfg.scale_kappa * np.std(logits[:, :m][iu_s]), 1e-3, 5.0))
                S = logits / temp
                S = S - S.max(1, keepdims=True)
                Psm = np.exp(S)
                Psm /= Psm.sum(1, keepdims=True)
            if cfg.trace and vi == 0:
                Gs_ = logits[:, :m]
                iu_ = np.triu_indices(m, 1)
                TRACE.append({"t": t, "temp": float(temp), "spread": float(np.std(Gs_[iu_])),
                              "mean_sim": float(np.mean(Gs_[iu_])), "max_sim": float(np.max(Gs_[iu_]))})
            if cfg.adapt == "neff" and vi == 0:
                # stronger controller: bisect the temperature until the entropy of the negative distribution
                # (i.e. the effective number of negatives actually averaged over) matches the schedule
                tgt = np.log(neff_target(cfg, t, m))
                lo_t, hi_t = 1e-3, 5.0
                for _ in range(14):
                    mid = float(np.sqrt(lo_t * hi_t))
                    Sm = (logits[:, :m] / mid)
                    Sm = Sm - Sm.max(1, keepdims=True)
                    Pm = np.exp(Sm)
                    Pm /= Pm.sum(1, keepdims=True)
                    Hm = float(-np.mean(np.sum(Pm * np.log(np.maximum(Pm, 1e-30)), axis=1)))
                    lo_t, hi_t = (mid, hi_t) if Hm < tgt else (lo_t, mid)
                log_corr = float(np.clip(np.log(lo_t) - np.log(max(temp_at(cfg, t), 1e-9)),
                                         -np.log(20.0), np.log(20.0)))
                if cfg.trace:
                    TRACE[-1]["solved_temp"] = float(lo_t)
                temp = float(np.exp(np.log(max(temp_at(cfg, t), 1e-9)) + log_corr))
                S = logits / temp
                S = S - S.max(1, keepdims=True)
                Psm = np.exp(S)
                Psm /= Psm.sum(1, keepdims=True)
            elif cfg.adapt == "entropy" and vi == 0:
                # how many negatives is the denominator actually averaging over?
                H = float(-np.mean(np.sum(Psm[:, :m] * np.log(np.maximum(Psm[:, :m], 1e-30)), axis=1)))
                err = (np.log(neff_target(cfg, t, m)) - H) / max(np.log(neff_target(cfg, t, m)), 1e-6)
                log_corr = float(np.clip(log_corr + cfg.adapt_eta * err, -np.log(3.0), np.log(3.0)))
                temp = temp_at(cfg, t) * float(np.exp(log_corr))
            if yb is not None:
                pos = (yb[:, None] == yb[None, :]) & ~np.eye(m, dtype=bool)
                if ncol > m:                                  # queue entries are negatives only
                    pos = np.hstack([pos, np.zeros((m, ncol - m), bool)])
                neg = ~pos
                neg[:, :m] &= ~np.eye(m, dtype=bool)
                npos = pos.sum(1, keepdims=True)
                tgt = np.where(npos > 0, pos / np.maximum(npos, 1), np.eye(m, ncol))
                Puse = Psm
                if cfg.neg_k > 0:
                    Sc = np.where(neg, S, -np.inf)
                    kk = min(cfg.neg_k, max(1, ncol - 1))
                    thr = np.sort(Sc, axis=1)[:, -kk][:, None]
                    keep = (neg & (Sc >= thr)) | pos | np.eye(m, ncol, dtype=bool)
                    Puse = np.where(keep, np.exp(S), 0.0)
                    Puse /= np.maximum(Puse.sum(1, keepdims=True), 1e-30)
                dS = (Puse - tgt) / m / len(views)
            else:
                dS = Psm.copy()
                dS[np.arange(m), np.arange(m)] -= 1.0
                dS /= m * len(views)
            dZp = (dS[:, :m] @ Zq) / temp
            dZq = (dS[:, :m].T @ Zp) / temp          # queue columns carry no gradient
            dUp = (dZp - Zp * np.sum(dZp * Zp, 1, keepdims=True)) / np.maximum(nup, 1e-12)
            dUq = (dZq - Zq * np.sum(dZq * Zq, 1, keepdims=True)) / np.maximum(nuq, 1e-12)
            gW += dUp.T @ P + dUq.T @ Q
            gb += dUp.sum(0) + dUq.sum(0)
        if cfg.contrast_w > 0:
            # keep the *spread* of the batch Gram at the pretrained level while the temperature anneals
            U = Va @ W + b
            Z = _rnorm(U)
            m2 = Z.shape[0]
            Gz = Z @ Z.T
            iu = np.triu_indices(m2, 1)
            g = Gz[iu]
            s_now = float(np.std(g))
            if contrast_ref < 0:
                Gp0 = A0 @ A0.T
                contrast_ref = float(np.std(Gp0[np.triu_indices(A0.shape[0], 1)]))
            ref = max(contrast_ref, 1e-9)
            e = (s_now - ref) / ref                       # relative error: weight 1 means "as loud as InfoNCE"
            dg = cfg.contrast_w * 2.0 * e * (g - g.mean()) / max(s_now, 1e-12) / len(g)
            Dg = np.zeros((m2, m2))
            Dg[iu] = dg
            Dg = Dg + Dg.T
            dZ = 2.0 * (Dg @ Z)
            dU = (dZ - Z * np.sum(dZ * Z, 1, keepdims=True)) / np.maximum(
                np.linalg.norm(U, axis=1, keepdims=True), 1e-12)
            gW += Va.T @ dU
            gb += dU.sum(0)
        if cfg.gram_w > 0:
            # structure anchor: match the batch Gram of this run's output to the frozen pretrained Gram
            U = Va @ W + b
            Z = _rnorm(U)
            Gz = Z @ Z.T
            Xb = A0
            Gp = Xb @ Xb.T
            Dg = cfg.gram_w * (Gz - Gp) / (Z.shape[0] ** 2)
            dZ = 2.0 * (Dg @ Z)
            dU = (dZ - Z * np.sum(dZ * Z, 1, keepdims=True)) / np.maximum(
                np.linalg.norm(U, axis=1, keepdims=True), 1e-12)
            gW += Va.T @ dU
            gb += dU.sum(0)
        if cfg.proto_w > 0 and yb is not None:
            U = Va @ W + b
            Z = _rnorm(U)
            if protos is None:
                protos = np.zeros((int(yb.max()) + 1, Z.shape[1]))
            tgt_p = protos[yb]
            diff = Z - tgt_p
            dZ = cfg.proto_w * diff / Z.shape[0]
            dU = (dZ - Z * np.sum(dZ * Z, 1, keepdims=True)) / np.maximum(
                np.linalg.norm(U, axis=1, keepdims=True), 1e-12)
            gW += Va.T @ dU
            gb += dU.sum(0)
            for c in np.unique(yb):                 # running prototype update (stop-gradient)
                protos[c] = 0.9 * protos[c] + 0.1 * Z[yb == c].mean(0)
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
        if cfg.queue > 0:
            zq = _rnorm(Vb @ W + b)
            queue_bank = zq if queue_bank is None else np.vstack([queue_bank, zq])
            if len(queue_bank) > cfg.queue:
                queue_bank = queue_bank[-cfg.queue:]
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
    y = F.get("ty") if isinstance(F, dict) else None
    for seed in seeds:
        W, b = finetune(F["train"], seed, cfg, y=y)
        if cfg.tta > 1:
            # average T dropout-masked embeddings: output averaging, not extra training
            rng = np.random.default_rng(seed + 90_000)
            def emb(X):
                acc = np.zeros((X.shape[0], W.shape[1]))
                for _ in range(cfg.tta):
                    Xm = X * (rng.random(X.shape) < cfg.keep) / cfg.keep
                    acc += _rnorm(Xm @ W + b)
                return _rnorm(acc)
            out["Xa"].append(emb(F["anchor"]))
            out["Xq"].append(emb(F["query"]))
        else:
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
