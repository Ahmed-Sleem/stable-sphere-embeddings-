"""Choosing a temperature by score instead of by taste.

The measurement in this repository says something awkward for anyone who wants one good setting: at a fixed
amount of movement (drift), temperature trades *seed-to-seed disagreement* against *quality*, and the exchange
rate is not a constant of nature -- it depends on what you care about. So the honest object to publish is not
"the best temperature" but a score whose maximum is the best temperature *for a stated preference*, plus a rule
that predicts where that maximum sits **without running a sweep**.

Two pieces:

`harmony` -- the score. Two axes, each normalised across the arms of one experiment so they are dimensionless,
one stated exchange rate `lam`:

    H = q_hat - lam * p_hat
    q_hat = (q - q_lo) / (q_hi - q_lo)          quality, 1 = best arm, 0 = worst arm (or "no better than frozen")
    p_hat = (PIP - p_lo) / (p_hi - p_lo)         spread, 0 = best arm, 1 = worst arm

`lam = 1` means "I would trade the experiment's whole quality range for its whole spread range". `lam = 0`
means quality only. Because both axes are normalised inside one experiment, `lam` is comparable between
corpora, which a raw weighted sum of PIP and accuracy is not.

`neff` / `solve_temperature` -- the rule. The effective number of negatives the softmax actually weights,
    neff(T) = mean_rows exp(entropy(softmax(sim / T)))
is scale-free: it depends on the *shape* of the similarity distribution, not its size, so a target `k` means the
same thing on two corpora whose raw similarities differ 4x. It is computable from the frozen encoder in
milliseconds, before any training. The claim this module is built to test is that the harmony optimum sits at a
roughly constant `k` across corpora -- if so, `solve_temperature(sims, k)` is the whole method.

This is deliberately *not* the controller that failed. `T = alpha * median|sim|` chases the scale of the
similarities, which shrinks during a soft run, so it cools itself into a sharper run and pays in spread. `neff`
runs the other way: the distribution sharpening makes neff fall, and the controller responds by *raising* T.
"""

import math

import numpy as np

__all__ = ["neff", "solve_temperature", "harmony", "ladder_harmony", "calibrate_k"]


def neff(sims, T=1.0, exclude_self=True):
    """Effective number of negatives: mean over rows of exp(entropy of the row's softmax at temperature `T`).

    1.0 means the weighting is on one negative (a one-hot softmax, maximum gradient variance across seeds).
    n-1 means every negative counts equally (the most diffuse objective possible for n rows).
    """
    s = np.asarray(sims, dtype=float) / float(T)
    if exclude_self and s.shape[0] == s.shape[1]:
        np.fill_diagonal(s, -np.inf)
    m = s.max(axis=1, keepdims=True)
    m = np.where(np.isfinite(m), m, 0.0)
    e = np.exp(s - m)
    e = np.where(np.isfinite(e), e, 0.0)
    p = e / np.maximum(e.sum(axis=1, keepdims=True), 1e-300)
    ent = -(p * np.log(np.maximum(p, 1e-300))).sum(axis=1)
    return float(np.exp(ent.mean()))


def solve_temperature(sims, k, lo=0.005, hi=4.0, iters=60):
    """The temperature at which `neff` equals `k`. Monotone in T, so bisect in log T.

    Returns (T, achieved_neff, saturated). `saturated` is True when `k` lies outside the range reachable inside
    [lo, hi] -- the answer is then the nearest bound and must not be reported as the method's choice.
    """
    k = float(k)
    n_hi = neff(sims, hi)
    n_lo = neff(sims, lo)
    if k >= n_hi:
        return float(hi), n_hi, True
    if k <= n_lo:
        return float(lo), n_lo, True
    a, b = math.log(lo), math.log(hi)
    for _ in range(iters):
        mid = 0.5 * (a + b)
        if neff(sims, math.exp(mid)) < k:
            a = mid
        else:
            b = mid
        if b - a < 1e-4:
            break
    t = math.exp(0.5 * (a + b))
    return float(t), neff(sims, t), False


def _norm(v, v_lo, v_hi):
    if v_hi <= v_lo:
        return 0.0
    return float((v - v_lo) / (v_hi - v_lo))


def harmony(q, pip, q_lo, q_hi, p_lo, p_hi, lam=1.0):
    """Normalised two-axis score at one point. Higher is better; 0 is a defensible reference."""
    return _norm(q, q_lo, q_hi) - float(lam) * _norm(pip, p_lo, p_hi)


def ladder_harmony(points, lam=1.0, q_floor=None):
    """Score a whole measured ladder and return (argmax entry, table, range metadata).

    `points` is a sequence of dicts with `lever`/`t` (a temperature), `pip` and `cnn`, all measured at the SAME
    drift -- this function is only meaningful at matched drift, and says so by taking no drift argument at all.

    `q_floor` is the frozen-encoder class-NN: pass it to make quality credit "what training bought over not
    training"; leave it as None to normalise over the ladder's own quality range.
    """
    pts = [dict(p) for p in points]
    if len(pts) < 2:
        raise ValueError("need at least two measured arms to score a ladder")
    qs = [p["cnn"] for p in pts]
    ps = [p["pip"] for p in pts]
    q_lo = min(qs) if q_floor is None else min(min(qs), float(q_floor))
    q_hi, p_lo, p_hi = max(qs), min(ps), max(ps)
    if q_hi <= q_lo or p_hi <= p_lo:
        raise ValueError("degenerate ladder: an axis does not move")
    table = []
    for p in pts:
        p["q_hat"] = _norm(p["cnn"], q_lo, q_hi)
        p["p_hat"] = _norm(p["pip"], p_lo, p_hi)
        p["harmony"] = p["q_hat"] - float(lam) * p["p_hat"]
        table.append(p)
    best = max(table, key=lambda r: r["harmony"])
    meta = {"lam": float(lam), "q_lo": q_lo, "q_hi": q_hi, "p_lo": p_lo, "p_hi": p_hi}
    return best, sorted(table, key=lambda r: r["q_hat"]), meta


def calibrate_k(ladders, lams=(0.5, 1.0, 2.0), k_lo=None, k_hi=None):
    """The single constant the method needs: which `neff` the harmony optimum sits at, across ladders.

    `ladders` is a list of (label, points, sims) with points measured at matched drift and `sims` the frozen
    similarity matrix for that corpus. For each ladder this finds the harmony argmax's neff, and returns the
    per-ladder values plus their range. If that range is narrow in neff while the raw temperatures spread over a
    decade, the constant exists and is portable -- which is the whole claim.
    """
    per = {}
    for lam in lams:
        vals = []
        for label, pts, sims in ladders:
            best, _, _ = ladder_harmony(pts, lam=lam)
            t = float(best.get("t", best.get("t0", np.nan)))
            vals.append((label, t, neff(sims, t) if np.isfinite(t) else float("nan")))
        per[float(lam)] = vals
    return per
