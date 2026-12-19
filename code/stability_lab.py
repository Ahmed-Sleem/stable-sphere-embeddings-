"""Shared engine for the M3 baseline slate and the M4 genetic campaign (CPU proxy).

WHAT THIS IS
  A small, honest stand-in for "train a sphere encoder". A linear map is trained by minibatch gradient
  descent on a data-determined similarity target, with row normalisation as the sphere constraint.
  Three seed-dependent sources sit inside the training loop, as in a real run:
      (1) a seed-dependent initialisation                 (weight/init randomness)
      (2) seed-dependent minibatch sampling every step     (data-order randomness)
      (3) seed-dependent dropout masks every step          (augmentation randomness)
  A method is an intervention on the *training pipeline*, not a post-hoc edit of the output.

WHY THE OBJECTIVE IS A TARGET AND NOT THE ANSWER
  The training target is the row-normalised input cosine restricted to a minibatch. Its optima form a
  manifold: many different weight matrices fit it about equally well while producing different Gram
  matrices. That multiplicity is the phenomenon we study, not a bug in the generator: `train` alone
  reaches loss ~0.057 from three different starting points and the pairwise Gram distance stays ~14.
  So "train longer" is a baseline row, not a solution.

WHY NOT THE M1 GENERATOR
  `m1_two_tests.py` freezes a generator with no optimisation at all. It stays untouched as the ruler for
  metric definitions and the archived anchor; baseline row `B00_m1_anchor` reproduces its numbers.

METRICS  same definitions as M1 (pip, rho, jaccard/overlap@k, second-order cosine, stable core,
  class-NN purity, relative-Frobenius fidelity to the clean reference Gram, effective rank, hubness).

FROZEN HERE
  N=144, d_in=20, d_out=12, 4 classes, data seed 31, eps=0.25, search seeds 100-107,
  holdout seeds 900-907 (never used for selection), batch 64, budget 6 steps, lr 0.55.
"""
from __future__ import annotations

import copy as _copy
from dataclasses import dataclass, field
from typing import Any

import numpy as np

# --------------------------------------------------------------------------------------------- config
N, D_IN, D_OUT, N_CLASSES = 144, 20, 12, 4
DATA_SEED = 31
EPS = 0.25
W_SHARED_SEED = 1000
SEARCH_SEEDS = (100, 101, 102, 103, 104, 105, 106, 107)
HOLDOUT_SEEDS = (900, 901, 902, 903, 904, 905, 906, 907)
FAMILIES = ("G1_mixture", "G2_lowrank", "G3_drift_outliers")
BATCH = 64                  # minibatch size: source (2)
DROPOUT_KEEP = 0.85         # per-coordinate keep probability: source (3)
BUDGET_STEPS = 6            # the fair training budget every method and baseline gets
BASE_LR = 0.55
DATA_NOISE = 0.03           # per-run draw of the data: the one source no mechanism can switch off
WORK_BUDGET = 6             # total gradient passes allowed: steps * aug_views must stay <= this


# ------------------------------------------------------------------------------------------------ data
def data(family: str) -> tuple[np.ndarray, np.ndarray]:
    """Clean data + labels. Identical construction to `m1_two_tests.base_data`."""
    rng = np.random.default_rng(DATA_SEED)
    labels = np.repeat(np.arange(N_CLASSES), N // N_CLASSES)
    if family == "G1_mixture":
        centres = rng.normal(size=(N_CLASSES, D_IN))
        X = centres[labels] * 1.1 + 0.75 * rng.normal(size=(N, D_IN))
    elif family == "G2_lowrank":
        lc = rng.normal(size=(N_CLASSES, 3)) * 1.6
        latent = lc[labels] + 0.35 * rng.normal(size=(N, 3))
        X = 1.4 * (latent @ rng.normal(size=(3, D_IN))) + 0.25 * rng.normal(size=(N, D_IN))
    elif family == "G3_drift_outliers":
        centres = rng.normal(size=(N_CLASSES, D_IN))
        X = centres[labels] * 1.0 + 0.8 * rng.normal(size=(N, D_IN))
        drift = np.linspace(-1.0, 1.0, D_IN)
        X += 0.9 * drift[None, :] * (labels == 1)[:, None]
        X[:3] = 6.0 * rng.normal(size=(3, D_IN))
    elif family == "G4_heavy_tail":
        # same mixture, Student-t noise (df = 3): a world where the data draw has outliers
        centres = rng.normal(size=(N_CLASSES, D_IN))
        t = rng.standard_t(3, size=(N, D_IN)) / np.sqrt(3.0)
        X = centres[labels] * 1.1 + 0.75 * t
    elif family == "G5_nested":
        # hierarchical: two super-clusters, each split into two classes
        outer = np.array([[-1.0] * D_IN, [1.0] * D_IN])
        inner = rng.normal(size=(N_CLASSES, D_IN)) * 0.35
        X = 1.6 * outer[labels // 2] + inner[labels] + 0.7 * rng.normal(size=(N, D_IN))
    else:
        raise ValueError(family)
    return X / np.linalg.norm(X, axis=1, keepdims=True), labels


def rnorm(A: np.ndarray) -> np.ndarray:
    return A / np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-12)


def noisy_draw(X: np.ndarray, seed: int, eta: float = DATA_NOISE) -> np.ndarray:
    """This run's view of the data: the clean anchors plus a seed-dependent draw.

    This is the source a mechanism cannot eliminate -- in a real run you cannot re-draw the corpus you
    were given. Everything a method can do is make the *geometry* it learns insensitive to it.
    """
    rng = np.random.default_rng(seed + 31_000)
    return rnorm(X + eta * rng.normal(size=X.shape))


def target_similarity(X: np.ndarray) -> np.ndarray:
    """Data-determined training target: row-normalised input cosine. Contains no seed information."""
    return rnorm(X @ X.T)


def data_frame(X: np.ndarray, denoise: float = 0.0) -> np.ndarray:
    """The data's own orthonormal frame (top d_out principal directions). Deterministic.

    `denoise` > 0 removes the noise floor before framing: singular values are shrunk as
    s' = sqrt(max(s^2 - denoise * sigma_hat^2, 0)) with sigma_hat the median of the tail spectrum.
    This is the standard spiked-model shrinkage; here it is the mechanism that tries to see through
    the run's own data draw.
    """
    Xc = X - X.mean(axis=0, keepdims=True)
    U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
    if denoise and S.size > D_OUT:
        tail = S[D_OUT:]
        sigma = float(np.median(tail)) if tail.size else float(S[-1]) * 0.5
        S = np.sqrt(np.maximum(S ** 2 - denoise * sigma ** 2, 0.0))
        Xc = (U * S) @ Vt
        _, _, Vt = np.linalg.svd(Xc, full_matrices=False)
    return Vt[:D_OUT].T


def frame_targets(X: np.ndarray) -> np.ndarray:
    return rnorm(X @ data_frame(X))


def aug_avg_frame(X: np.ndarray, k: int, keep: float = 0.85, seed0: int = 9001) -> np.ndarray:
    """Estimate the data's frame by averaging over k augmented copies of the run's own data.

    Averaging *estimates* (not data) is the one move that attacks the per-run data draw: each copy is a
    different masking of the same corpus, so their frames agree where the structure is real and disagree
    where it is noise. Fixed internal stream: deterministic, no extra seed dependence.
    """
    rng = np.random.default_rng(seed0)
    ref, acc = None, np.zeros((D_IN, D_OUT))
    for _ in range(max(1, k)):
        Xa = rnorm(X * _mask(rng, X.shape, keep))
        F = data_frame(Xa)
        if ref is None:
            ref = F
        else:
            U, _, Vt = np.linalg.svd(F.T @ ref)
            F = F @ (U @ Vt)
        acc += F
    U, _, Vt = np.linalg.svd(acc)
    return U[:, :D_OUT] @ Vt[:D_OUT, :D_OUT]


def aug_avg_target(X: np.ndarray, k: int, keep: float = 0.85, seed0: int = 9001) -> np.ndarray:
    """Average the similarity target over k augmented copies, then re-normalise rows."""
    rng = np.random.default_rng(seed0)
    acc = np.zeros((X.shape[0], X.shape[0]))
    for _ in range(max(1, k)):
        acc += target_similarity(rnorm(X * _mask(rng, X.shape, keep)))
    return rnorm(acc / max(1, k))


def bagged_frame(X: np.ndarray, B: int = 8, frac: float = 0.85) -> np.ndarray:
    """Average the data frame over B bootstrap resamples of the run's own data.

    The per-run data draw is the one instability source nothing can switch off, so the useful move is to
    average the *estimate* of the structure rather than the data: B resamples, one frame each, then the
    nearest orthogonal matrix to their mean (polar decomposition). Deterministic: the resampling indices
    come from a fixed internal stream, not from the run's seed.
    """
    rng = np.random.default_rng(4242)
    m = max(D_OUT, int(frac * X.shape[0]))
    ref = None
    acc = np.zeros((D_IN, D_OUT))
    for _ in range(max(1, B)):
        idx = rng.choice(X.shape[0], m, replace=True)
        F = data_frame(X[idx])
        if ref is None:
            ref = F
        else:
            # frames are only defined up to sign/rotation per column: align before averaging,
            # otherwise the columns cancel and the "average" is noise
            U, _, Vt = np.linalg.svd(F.T @ ref)
            F = F @ (U @ Vt)
        acc += F
    U, _, Vt = np.linalg.svd(acc)
    return U[:, :D_OUT] @ Vt[:D_OUT, :D_OUT]


def anchor_indices(X: np.ndarray, m: int = 8) -> np.ndarray:
    """Deterministic farthest-point anchors on the input. No seed involved."""
    idx = [int(np.argmax(np.linalg.norm(X - X.mean(0), axis=1)))]
    while len(idx) < m:
        d = np.min(np.linalg.norm(X[:, None, :] - X[idx][None, :, :], axis=2), axis=1)
        idx.append(int(np.argmax(d)))
    return np.array(idx)


# -------------------------------------------------------------------------------------------- weights
def init_weights(seed: int, eps: float = EPS, mode: str = "seed", X: np.ndarray | None = None,
                 denoise: float = 0.0) -> np.ndarray:
    base = np.random.default_rng(W_SHARED_SEED).normal(size=(D_IN, D_OUT)) / np.sqrt(D_IN)
    delta = np.random.default_rng(seed).normal(size=(D_IN, D_OUT)) / np.sqrt(D_IN)
    if mode == "pca" and X is not None:
        return data_frame(X, denoise).copy()
    if mode == "denoise" and X is not None:
        return data_frame(X, denoise if denoise else 1.0).copy()
    if mode == "pca_plus" and X is not None:
        return data_frame(X) + eps * delta
    if mode == "bag" and X is not None:
        return bagged_frame(X)
    return base + eps * delta


def quantise(W: np.ndarray, bits: int) -> np.ndarray:
    if bits <= 0:
        return W
    lo, hi = float(W.min()), float(W.max())
    if hi - lo < 1e-15:
        return W
    levels = 2 ** bits - 1
    return lo + (hi - lo) * np.round((W - lo) / (hi - lo) * levels) / levels


# --------------------------------------------------------------------------------------------- genome
@dataclass
class Genome:
    """A method = a training pipeline. Knobs are atoms; `atoms` is the readable label list."""
    name: str
    atoms: list[str] = field(default_factory=list)
    steps: int = BUDGET_STEPS
    lr: float = BASE_LR
    batch: int = BATCH
    init: str = "seed"              # seed | pca | pca_plus
    ema: float = 0.0                # weight averaging (SWA/EMA) over late iterates
    lr_decay: float = 1.0           # per-step multiplicative decay of lr
    grad_accum: int = 1             # microbatches averaged per step (variance reduction)
    quantise_bits: int = 0
    anchor_tying: float = 0.0       # lambda on pinning data-chosen anchors
    view_consistency: float = 0.0   # lambda on ||G(view1) - G(view2)||^2
    self_distill: float = 0.0       # lambda on ||G(W) - G(EMA(W))||^2  (in-run teacher)
    ridge_to_frame: float = 0.0
    orthogonality: float = 0.0      # lambda on ||W^T W - diag||^2
    target_smooth_r: int = 0        # keep top-r eigen-components of the training target (0 = off)
    iso_prior: float = 0.0          # lambda pulling W^T W toward c*I (isometry prior)
    aug_views: int = 1              # augmented copies per step whose gradients are averaged
    bag_frames: int = 0             # B for a bagged data frame (used when init == "bag")
    target_avg: int = 0             # average the training target over k augmented copies
    frame_avg: int = 0              # average the data frame over k augmented copies
    frame_denoise: float = 0.0      # singular-value shrinkage before framing (0 = off)
    target_mix_frame: float = 0.0   # lambda: mix the run's target with the bagged-frame Gram
    spectral_r: int = 0
    whiten: bool = False
    neuron_sort: bool = False
    procrustes_frame: bool = False
    deterministic_dropout: bool = False
    heads: int = 1
    head_agg: str = "mean"          # mean | sign | procrustes | gram_mean | median | trimmed | agree
    head_init: str = "shared"       # shared | independent  (does each head get its own seed?)
    gram_power: float = 1.0         # spectral sharpening of the aggregated Gram (1 = off)
    gram_clip: int = 0              # keep top-r eigen-components of the aggregated Gram (0 = off)
    row_scale: str = "none"         # none | unit | softmax  (how row magnitudes are re-pinned)
    spectrum_mode: str = "native"   # native | frame | blend | flat   (where the eigenvalue profile comes from)
    spectrum_param: float = 0.5     # mix weight for "blend", flattening exponent for "flat"
    eig_soft: float = 0.0           # soft-threshold the spectrum at tau * lambda_1 (0 = off)
    clip_rel: float = 0.0           # adaptive clip: keep components with lambda >= tau * lambda_1
    spectrum_avg: int = 0           # average the frame spectrum over k augmented copies (variance cut)
    spectrum_tail: int = 0          # keep the run's top-m eigenvalues, take the frame's for the tail
    gram_shrink: float = 0.0        # convex mix of the run's averaged Gram with the data frame's Gram
    clip_rule: str = "fixed"        # fixed | frame | probe | random | bottom  (the last two are placebos)
    placebo: str = ""               # "" | "reversed" | "uniform"  (spectrum placebos, for controls only)
    clip_pad: int = 2               # r = round(frame effective rank) + clip_pad when clip_rule == frame
    post: str = "none"              # none | standardise
    note: str = ""

    def copy(self, name: str | None = None, **kw: Any) -> "Genome":
        g = _copy.deepcopy(self)
        if name:
            g.name = name
        for k, v in kw.items():
            setattr(g, k, v)
        return g


# -------------------------------------------------------------------------------------------- training
def _dW_from_Z(dZ: np.ndarray, R: np.ndarray, X: np.ndarray) -> np.ndarray:
    nrm = np.maximum(np.linalg.norm(R, axis=1, keepdims=True), 1e-12)
    Z = R / nrm
    proj = np.sum(dZ * Z, axis=1, keepdims=True)
    return X.T @ ((dZ - Z * proj) / nrm)


def _base_grad(W: np.ndarray, Xb: np.ndarray, Tb: np.ndarray, Xb_alt: np.ndarray | None,
               g: Genome) -> np.ndarray:
    """Gradient of the batch objective (plus the optional two-view consistency term)."""
    nb = Xb.shape[0]
    R = Xb @ W
    Z = rnorm(R)
    G = Z @ Z.T
    dW = _dW_from_Z(2.0 * (((2.0 / nb ** 2) * (G - Tb)) @ Z), R, Xb)
    if g.view_consistency and Xb_alt is not None:
        R2 = Xb_alt @ W
        Z2 = rnorm(R2)
        Pc = (2.0 * g.view_consistency / nb ** 2) * (Z2 @ Z2.T - G)
        dW += _dW_from_Z(-2.0 * (Pc @ Z), R, Xb)
        dW += _dW_from_Z(2.0 * (Pc @ Z2), R2, Xb_alt)
    return dW


def _extra_grad(W: np.ndarray, X: np.ndarray, g: Genome, anchors: np.ndarray,
                anchor_tgt: np.ndarray | None, teacher: np.ndarray | None) -> np.ndarray:
    """Gradient of the state-level regularisers (full data, no batch sampling)."""
    dW = np.zeros_like(W)
    if g.anchor_tying and anchor_tgt is not None:
        R = X[anchors] @ W
        Z = rnorm(R)
        dW += _dW_from_Z(2.0 * g.anchor_tying * (Z - anchor_tgt), R, X[anchors])
    if g.self_distill and teacher is not None:
        R = X @ W
        Z = rnorm(R)
        Rt = X @ teacher
        Zt = rnorm(Rt)
        dW += _dW_from_Z(2.0 * (2.0 * g.self_distill / X.shape[0] ** 2) * ((Z @ Z.T - Zt @ Zt.T) @ Z),
                         R, X)
    if g.ridge_to_frame:
        dW += 2.0 * g.ridge_to_frame * (W - data_frame(X))
    if g.orthogonality:
        M = W.T @ W
        dW += 4.0 * g.orthogonality * (W @ (M - np.diag(np.diag(M))))
    if g.iso_prior:
        M = W.T @ W
        tgt = (np.trace(M) / D_OUT) * np.eye(D_OUT)
        step = 4.0 * g.iso_prior * (W @ (M - tgt))
        lim = 0.5 * (np.linalg.norm(W) + 1e-9)          # clamp: this atom must not diverge
        n = np.linalg.norm(step)
        dW += step * (min(1.0, lim / n) if n > 0 else 1.0)
    return dW


def _smooth_target(T: np.ndarray, r: int) -> np.ndarray:
    """Denoise the training target: keep only its top-r eigen-components, then re-normalise rows."""
    w, V = np.linalg.eigh(T)
    order = np.argsort(-w)
    k = min(r, T.shape[0])
    Tr = V[:, order[:k]] @ np.diag(w[order[:k]]) @ V[:, order[:k]].T
    return rnorm(Tr)


def _mask(rng: np.random.Generator, shape: tuple[int, ...], keep: float,
          dtype: Any = np.float64) -> np.ndarray:
    return ((rng.random(shape) < keep).astype(dtype) / dtype(keep))


def _fixed_mask(X: np.ndarray) -> np.ndarray:
    """Data-determined keep profile: high-variance coordinates kept, low-variance dropped."""
    k = np.clip(X.var(axis=0), 1e-12, None)
    return 0.6 + 0.4 * k / k.max()


def train(family: str, seed: int, g: Genome, X: np.ndarray | None = None,
          T: np.ndarray | None = None, dtype: Any = np.float64,
          X_eval: np.ndarray | None = None) -> np.ndarray:
    """One full run: returns Z (N x d_out, unit rows). Deterministic in (family, seed, genome).

    `dtype` is the numerical path, not a different method: float32 runs the same pipeline with a
    different accumulation width, which is the CPU analogue of a different GPU kernel. It exists to
    measure the replay floor W, never to define a candidate.
    """
    if X is None or T is None:
        X, _ = data(family)
        T = target_similarity(X)
    if dtype is np.float32:
        X = X.astype(np.float32)
        T = T.astype(np.float32)
    if X_eval is None:
        X_eval = X
    if g.target_avg:
        T = aug_avg_target(X, g.target_avg)
    if g.target_mix_frame:
        Gf = gram(rnorm(X @ bagged_frame(X)))
        T = rnorm((1.0 - g.target_mix_frame) * T + g.target_mix_frame * Gf)
    if g.target_smooth_r:
        T = _smooth_target(T, g.target_smooth_r)
    if g.frame_avg and g.init in ("pca", "denoise"):
        W0 = aug_avg_frame(X, g.frame_avg)
    else:
        W0 = init_weights(seed, EPS, g.init, X, g.frame_denoise)
    if dtype is np.float32:
        W0 = W0.astype(np.float32)
    anchors = anchor_indices(X) if g.anchor_tying else np.array([], dtype=int)
    anchor_tgt = frame_targets(X)[anchors] if g.anchor_tying else None
    fixed = _fixed_mask(X) if g.deterministic_dropout else None

    Zs: list[np.ndarray] = []
    for h in range(max(1, g.heads)):
        rng = np.random.default_rng(seed * 7919 + h * 104729)
        if g.head_init == "independent" and h > 0:
            W = init_weights(seed * 31 + h + 1, EPS, g.init, X, g.frame_denoise)
        else:
            W = W0.copy()
        teacher = W.copy()
        W_avg = np.zeros_like(W)
        n_avg = 0
        lr = g.lr
        for _ in range(g.steps):
            dW = np.zeros_like(W)
            passes = max(1, g.grad_accum) * max(1, g.aug_views)
            for _m in range(passes):
                if g.batch and g.batch < X.shape[0]:
                    bidx = rng.choice(X.shape[0], g.batch, replace=False)
                else:
                    bidx = np.arange(X.shape[0])
                Xb = X[bidx]
                Xb = Xb * (fixed if fixed is not None
                           else _mask(rng, Xb.shape, DROPOUT_KEEP, X.dtype.type))
                Xb_alt = None
                if g.view_consistency:
                    Xb_alt = X[bidx] * _mask(rng, Xb.shape, DROPOUT_KEEP, X.dtype.type)
                dW += _base_grad(W, Xb, T[np.ix_(bidx, bidx)], Xb_alt, g)
            dW /= passes
            dW += _extra_grad(W, X, g, anchors, anchor_tgt, teacher if g.self_distill else None)
            W = W - lr * dW
            lr *= g.lr_decay
            if g.self_distill:
                teacher = 0.7 * teacher + 0.3 * W
            if g.ema:
                W_avg = g.ema * W_avg + (1 - g.ema) * W if n_avg else W
                n_avg += 1
        if g.ema and n_avg:
            W = W_avg
        if g.quantise_bits:
            W = quantise(W, g.quantise_bits)
        Zh = rnorm(X_eval @ W).astype(np.float64)
        if g.post == "standardise":
            Zh = _standardise(Zh)
        if g.whiten:
            Zh = _whiten(Zh)
        if g.spectral_r:
            Zh = _spectral_truncate(Zh, g.spectral_r)
        if g.neuron_sort:
            Zh = _neuron_sort(Zh)
        if g.procrustes_frame:
            Zh = _procrustes_to_frame(Zh, X_eval)
        Zs.append(Zh)
    return rnorm(_aggregate_heads(Zs, g, X, seed))


def _embed_gram(G: np.ndarray, d: int | None = None) -> np.ndarray:
    """Turn a similarity matrix back into unit-row embeddings (classical MDS, top-d)."""
    d = D_OUT if d is None else d
    lam, V = np.linalg.eigh((G + G.T) / 2.0)
    order = np.argsort(-lam)[:d]
    lam, V = np.clip(lam[order], 0.0, None), V[:, order]
    return rnorm(V * np.sqrt(lam)[None, :])


def _align_to(Z: np.ndarray, ref: np.ndarray) -> np.ndarray:
    """Nearest orthogonal map taking Z onto ref (Procrustes). The Gram is unchanged by it."""
    U, _, Vt = np.linalg.svd(Z.T @ ref)
    return Z @ (U @ Vt)


def _agg_sign(Zs: list[np.ndarray]) -> np.ndarray:
    """Cheap gauge fix: flip each column's sign to agree with the first head."""
    ref = Zs[0]
    out = [ref]
    for Z in Zs[1:]:
        signs = np.sign(np.sum(Z * ref, axis=0))
        signs[signs == 0] = 1.0
        out.append(Z * signs)
    return np.mean(out, axis=0)


def _agg_procrustes(Zs: list[np.ndarray]) -> np.ndarray:
    """Full gauge fix before averaging: heads differ by a rotation, so average them after aligning."""
    ref = Zs[0]
    return np.mean([ref] + [_align_to(Z, ref) for Z in Zs[1:]], axis=0)


def _agg_agree(Zs: list[np.ndarray], iters: int = 2) -> np.ndarray:
    """Weight heads by how much the others agree with them (iteratively reweighted mean)."""
    Gs = [gram(Z) for Z in Zs]
    w = np.ones(len(Zs)) / len(Zs)
    for _ in range(iters):
        mean_G = sum(wi * G for wi, G in zip(w, Gs))
        sims = np.array([float(np.sum(G * mean_G) / (np.linalg.norm(G) * np.linalg.norm(mean_G)))
                         for G in Gs])
        w = np.clip(sims, 1e-6, None)
        w /= w.sum()
    return _embed_gram(sum(wi * G for wi, G in zip(w, Gs)))


def _frame_lambda(X: np.ndarray, d: int = D_OUT, k: int = 0) -> np.ndarray | None:
    """Eigenvalue profile (length d, descending) of the geometry the *data itself* asks for.

    Computed from the run's own noisy view, so it is available to every method at no extra cost and
    never touches evaluation data.
    """
    if X is None:
        return None
    if k and k > 1:
        # average the *spectrum* over augmented copies of the run's own view: same data, less noise
        acc = np.zeros(d)
        for i in range(k):
            rng = np.random.default_rng(4242 + i)
            Xi = X * _mask(rng, X.shape, DROPOUT_KEEP, X.dtype.type)
            Gf = gram(rnorm(Xi @ data_frame(Xi)))
            acc += np.clip(np.linalg.eigvalsh((Gf + Gf.T) / 2.0)[::-1][:d], 0.0, None)
        lam = acc / k
    else:
        Gf = gram(rnorm(X @ data_frame(X)))
        lam = np.clip(np.linalg.eigvalsh((Gf + Gf.T) / 2.0)[::-1][:d], 0.0, None)
    return lam / max(lam.sum(), 1e-12)


def _rescale_to(lam_new: np.ndarray, lam_ref: np.ndarray) -> np.ndarray:
    """Put `lam_new` on the scale of `lam_ref` (both are compared through the same trace)."""
    return lam_new * (lam_ref.sum() / max(lam_new.sum(), 1e-12))


def _aggregate_heads(Zs: list[np.ndarray], g: "Genome", X: np.ndarray | None = None,
                     seed: int = 0) -> np.ndarray:
    """Collapse the heads into one embedding. This is where most of the arithmetic lives."""
    if len(Zs) == 1:
        Z = Zs[0]
    elif g.head_agg == "sign":
        Z = _agg_sign(Zs)
    elif g.head_agg == "procrustes":
        Z = _agg_procrustes(Zs)
    elif g.head_agg == "gram_mean":
        Z = _embed_gram(np.mean([gram(Z) for Z in Zs], axis=0))
    elif g.head_agg == "median":
        Z = np.median(np.stack([_align_to(Z, Zs[0]) for Z in Zs]), axis=0)
    elif g.head_agg == "trimmed":
        Gs = [gram(Z) for Z in Zs]
        mean_G = np.mean(Gs, axis=0)
        dist = [np.linalg.norm(G - mean_G) for G in Gs]
        keep = np.argsort(dist)[: max(1, len(Gs) - 1)]        # drop the most deviant head
        Z = _embed_gram(np.mean([Gs[i] for i in keep], axis=0))
    elif g.head_agg == "agree":
        Z = _agg_agree(Zs)
    else:
        Z = np.mean(Zs, axis=0)
    # --------------------------------------------- shrinkage toward the data's own geometry (before any
    # spectral surgery): a variance-reduction step, not a rotation
    if g.gram_shrink and X is not None:
        G_run = gram(rnorm(Z))
        G_data = gram(rnorm(X @ data_frame(X)))
        a = float(np.clip(g.gram_shrink, 0.0, 1.0))
        Z = _embed_gram((1.0 - a) * G_run + a * G_data)

    # ---------------------------------------------------------------- Gram-space arithmetic, one pass
    if (g.gram_power != 1.0 or g.gram_clip or g.clip_rel or g.spectrum_mode != "native"
            or g.eig_soft):
        G = gram(rnorm(Z))
        lam, V = np.linalg.eigh((G + G.T) / 2.0)
        order = np.argsort(-lam)
        lam, V = np.clip(lam[order], 0.0, None), V[:, order]
        keep = len(lam)
        lam_f_pre = _frame_lambda(X, len(lam), g.spectrum_avg) if X is not None else None
        if g.clip_rule == "probe" and len(Zs) > 1:
            # the heads are a within-run probe: a direction the heads disagree about is a direction the
            # *data draw* is steering, so it is the one to drop. No magic rank constant.
            Gs_h = [gram(rnorm(Z)) for Z in Zs]
            rel = np.array([np.std([float(V[:, i] @ Gh @ V[:, i]) for Gh in Gs_h]) /
                            max(abs(float(lam[i])), 1e-12) for i in range(len(lam))])
            keep = min(keep, max(2, int(np.sum(rel <= g.clip_rel))))
        if g.clip_rule == "frame" and lam_f_pre is not None:
            pf = lam_f_pre[lam_f_pre > 1e-12]
            frame_rank = float(np.exp(-np.sum(pf * np.log(pf))))
            keep = min(keep, int(round(frame_rank)) + int(g.clip_pad))
        if g.gram_clip:
            keep = min(keep, g.gram_clip)
        if g.clip_rel:
            keep = min(keep, int(np.sum(lam >= g.clip_rel * lam[0])))
        keep = max(2, keep)
        if g.clip_rule == "bottom":
            keep = max(2, keep)
            lam, V = lam[-keep:][::-1], V[:, -keep:][::-1]
        elif g.clip_rule == "random":
            # placebo: same number of directions, chosen at random instead of by support
            Q, _ = np.linalg.qr(np.random.default_rng(seed * 13 + 7).normal(size=(G.shape[0], keep)))
            lam, V = np.full(keep, lam[:keep].sum() / keep), Q
        else:
            lam, V = lam[:keep], V[:, :keep]
        lam = lam ** g.gram_power
        if g.eig_soft:
            lam = np.clip(lam - g.eig_soft * lam[0], 1e-9 * lam[0], None)
        if g.spectrum_mode in ("frame", "blend", "tail", "raise") and X is not None:
            lam_f = lam_f_pre if lam_f_pre is not None else None
            if lam_f is not None:
                lam_f = _rescale_to(lam_f[: len(lam)], lam)
                if g.placebo == "reversed":
                    lam_f = lam_f[::-1]              # placebo: same spectrum, wrong directions
                elif g.placebo == "uniform":
                    lam_f = np.full_like(lam_f, lam_f.mean())
                if g.spectrum_mode == "raise":
                    lam = np.maximum(lam, lam_f)          # the data may only give back what the run lost
                elif g.spectrum_mode == "tail":
                    m = min(len(lam), max(1, int(g.spectrum_tail)))
                    lam = np.concatenate([lam[:m], lam_f[m:]])
                else:
                    beta = 1.0 if g.spectrum_mode == "frame" else float(np.clip(g.spectrum_param, 0, 1))
                    lam = (1.0 - beta) * lam + beta * lam_f
        elif g.spectrum_mode == "flat":
            gam = float(np.clip(g.spectrum_param, 0.05, 1.0))
            lam = _rescale_to(lam ** gam, lam)
        G = (V * lam[None, :]) @ V.T
        Z = _embed_gram(G)
    if g.row_scale == "unit":
        Z = rnorm(Z)
    elif g.row_scale == "softmax":
        Z = rnorm(np.tanh(3.0 * Z / (np.abs(Z).max() + 1e-12)))
    return Z


# --------------------------------------------------------------------------- post-training transforms
def _standardise(Z: np.ndarray) -> np.ndarray:
    Zs = (Z - Z.mean(0, keepdims=True)) / np.maximum(Z.std(0, keepdims=True), 1e-12)
    return rnorm(Zs)


def _whiten(Z: np.ndarray) -> np.ndarray:
    Zc = Z - Z.mean(0, keepdims=True)
    C = np.cov(Zc, rowvar=False) + 1e-8 * np.eye(Z.shape[1])
    evals, evecs = np.linalg.eigh(C)
    Wh = evecs @ np.diag(1.0 / np.sqrt(evals)) @ evecs.T
    return rnorm(Zc @ Wh)


def _spectral_truncate(Z: np.ndarray, r: int) -> np.ndarray:
    Zc = Z - Z.mean(0, keepdims=True)
    U, S, Vt = np.linalg.svd(Zc, full_matrices=False)
    r = min(r, len(S))
    return rnorm(U[:, :r] * S[:r] @ Vt[:r])


def _neuron_sort(Z: np.ndarray) -> np.ndarray:
    return Z[:, np.argsort(-Z.var(axis=0))]


def _procrustes_to_frame(Z: np.ndarray, X: np.ndarray) -> np.ndarray:
    """Rotation gauge fix only: the Gram is invariant to it, so PIP must not move."""
    Tgt = frame_targets(X)
    U, _, Vt = np.linalg.svd(Z.T @ Tgt)
    return rnorm(Z @ (U @ Vt))


# ----------------------------------------------------------------------------------------------- metrics
def gram(Z: np.ndarray) -> np.ndarray:
    return Z @ Z.T


def neighbours(G: np.ndarray, k: int) -> list[set[int]]:
    S = G.copy()
    np.fill_diagonal(S, -np.inf)
    idx = np.argpartition(S, -k, axis=1)[:, -k:]
    return [set(map(int, row)) for row in idx]


def pair_metrics(Za: np.ndarray, Zb: np.ndarray, G_ref: np.ndarray) -> dict:
    """Same definitions as `m1_two_tests.pair_metrics` (kept in sync deliberately)."""
    import warnings
    from scipy.stats import spearmanr
    Ga, Gb = gram(Za), gram(Zb)
    iu = np.triu_indices(Ga.shape[0], 1)
    out = {"pip": float(np.linalg.norm(Ga - Gb, "fro") / np.linalg.norm(G_ref, "fro"))}
    a, b = Ga[iu], Gb[iu]
    if np.std(a) == 0 or np.std(b) == 0:
        out["rho"] = float("nan")
    else:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            out["rho"] = float(spearmanr(a, b).statistic)
    for k in (5, 10, 20, 50):
        Na, Nb = neighbours(Ga, k), neighbours(Gb, k)
        inter = [len(Na[i] & Nb[i]) for i in range(len(Na))]
        union = [len(Na[i] | Nb[i]) for i in range(len(Na))]
        out[f"overlap@{k}"] = float(np.mean([i / k for i in inter]))
        out[f"jaccard@{k}"] = float(np.mean([i / u for i, u in zip(inter, union)]))
        if k == 10:
            out["stable_core@10"] = float(np.mean([i == 10 for i in inter]))
    Na, Nb = neighbours(Ga, 10), neighbours(Gb, 10)
    secs = []
    for i in range(Ga.shape[0]):
        cols = sorted(Na[i] | Nb[i])
        va, vb = Ga[i, cols], Gb[i, cols]
        secs.append(float(np.dot(va, vb) / max(np.linalg.norm(va) * np.linalg.norm(vb), 1e-12)))
    out["second_order_cosine@10"] = float(np.mean(secs))
    return out


def quality(Z: np.ndarray, labels: np.ndarray, G_ref: np.ndarray, k: int = 8) -> dict:
    from scipy.stats import skew
    G = gram(Z)
    S = G.copy()
    np.fill_diagonal(S, -np.inf)
    idx = np.argpartition(S, -k, axis=1)[:, -k:]
    counts = np.zeros(G.shape[0])
    for row in idx:
        for j in row:
            counts[j] += 1
    sing = np.linalg.svd(Z - Z.mean(0, keepdims=True), compute_uv=False) ** 2
    p = sing / max(float(sing.sum()), 1e-12)
    p = p[p > 1e-15]
    return {
        "class_nn_purity": float(np.mean(labels[idx] == labels[:, None])),
        "fidelity": float(np.linalg.norm(G - G_ref, "fro") / np.linalg.norm(G_ref, "fro")),
        "effective_rank": float(np.exp(-np.sum(p * np.log(p)))),
        "hubness_skew@10": float(skew(counts)),
    }


# ------------------------------------------------------------------------------------------ evaluation
class World:
    """Per-family data: a clean anchor set plus one noisy draw per seed (the run's own view)."""

    def __init__(self, family: str, eta: float | None = None):
        self.family = family
        self.eta = DATA_NOISE if eta is None else eta
        self.X, self.labels = data(family)                  # clean anchors: evaluation only
        self.G_ref = gram(frame_targets(self.X))
        self.draws: dict[int, tuple[np.ndarray, np.ndarray]] = {}
        self._cache: dict[tuple, np.ndarray] = {}

    def draw(self, seed: int) -> tuple[np.ndarray, np.ndarray]:
        if seed not in self.draws:
            Xu = noisy_draw(self.X, seed, self.eta)
            self.draws[seed] = (Xu, target_similarity(Xu))
        return self.draws[seed]

    def run(self, seed: int, g: Genome, dtype: Any = np.float64) -> np.ndarray:
        key = (seed, g.name, str(dtype), self.eta)
        if key not in self._cache:
            Xu, Tu = self.draw(seed)
            self._cache[key] = train(self.family, seed, g, Xu, Tu, dtype=dtype, X_eval=self.X)
        return self._cache[key]


def evaluate(g: Genome, worlds: dict[str, World], seeds=SEARCH_SEEDS, floor: bool = True) -> dict:
    """Test 1 + Test 2 + the replay floor for one method on one seed list."""
    rows = []
    for fam, w in worlds.items():
        runs = [w.run(s, g) for s in seeds]
        qs = [quality(Z, w.labels, w.G_ref) for Z in runs]
        pairs = [pair_metrics(runs[i], runs[j], w.G_ref)
                 for i in range(len(runs)) for j in range(i + 1, len(runs))]
        row = {
            "family": fam,
            "pip": float(np.mean([p["pip"] for p in pairs])),
            "rho": float(np.nanmean([p["rho"] for p in pairs])),
            "jaccard@10": float(np.mean([p["jaccard@10"] for p in pairs])),
            "overlap@10": float(np.mean([p["overlap@10"] for p in pairs])),
            "second_order_cosine@10": float(np.mean([p["second_order_cosine@10"] for p in pairs])),
            "stable_core@10": float(np.mean([p["stable_core@10"] for p in pairs])),
            **{k: float(np.mean([q[k] for q in qs])) for k in
               ("class_nn_purity", "fidelity", "effective_rank", "hubness_skew@10")},
            "class_nn_sd": float(np.std([q["class_nn_purity"] for q in qs])),
            "n_pairs": len(pairs),
        }
        if floor:
            # same seed, same code, float32 accumulation: the CPU-analogue kernel change
            row["w_paths"] = pair_metrics(w.run(seeds[0], g),
                                          w.run(seeds[0], g, dtype=np.float32), w.G_ref)["pip"]
        rows.append(row)
    return {"method": g.name, "atoms": list(g.atoms), "steps": g.steps, "rows": rows}


def work(g: Genome) -> int:
    """Gradient passes a method spends, heads included. Every method is held to WORK_BUDGET.

    A second head is a second full training run, so it must be paid for: otherwise "more heads" would
    buy stability with hidden compute and the comparison would be meaningless.
    """
    return int(g.steps * max(1, g.aug_views) * max(1, g.grad_accum) * max(1, g.heads))


def arithmetic_cost(g: Genome) -> str:
    """Post-hoc arithmetic is free in gradient passes but is reported so nobody hides it."""
    bits = [g.head_agg] if g.heads > 1 else []
    if g.gram_power != 1.0:
        bits.append(f"gram^{g.gram_power:g}")
    if g.gram_clip:
        bits.append(f"eig<{g.gram_clip}")
    if g.row_scale != "none":
        bits.append(g.row_scale)
    if g.spectrum_mode != "native":
        bits.append(f"spec={g.spectrum_mode}{g.spectrum_param:g}")
    if g.clip_rule == "probe":
        bits.append(f"probe<={g.clip_rel:g}")
    elif g.clip_rule != "fixed":
        bits.append(f"r=rank{g.clip_pad:+d}")
    if g.clip_rel:
        bits.append(f"eig>={g.clip_rel:g}*l1")
    if g.eig_soft:
        bits.append(f"soft{g.eig_soft:g}")
    if g.gram_shrink:
        bits.append(f"shr{g.gram_shrink:g}")
    if g.clip_rule in ("random", "bottom"):
        bits.append(f"{g.clip_rule}-subspace")
    if g.placebo:
        bits.append(f"spectrum-{g.placebo}")
    return ",".join(bits) or "-"


def summarise(res: dict) -> dict:
    rows = res["rows"]
    out = {"method": res["method"], "atoms": "; ".join(res["atoms"])}
    for k in ("pip", "rho", "jaccard@10", "overlap@10", "second_order_cosine@10", "stable_core@10",
              "class_nn_purity", "fidelity", "effective_rank", "hubness_skew@10", "w_paths"):
        vals = [r[k] for r in rows if k in r and not np.isnan(r[k])]
        out[k] = float(np.mean(vals)) if vals else float("nan")
    out["pip_worst_family"] = float(max(r["pip"] for r in rows))
    out["class_nn_min_family"] = float(min(r["class_nn_purity"] for r in rows))
    out["rank_min_family"] = float(min(r["effective_rank"] for r in rows))
    return out
