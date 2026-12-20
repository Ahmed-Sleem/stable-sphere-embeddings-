"""The measurements, as plain numpy -- no torch, no GPU, importable anywhere.

All of these were used unchanged to produce every number in `spex.data`; `tests/test_metrics.py` pins their
behaviour on cases with known answers.
"""
import numpy as np


def _unit(z):
    z = np.asarray(z, dtype=float)
    return z / np.clip(np.linalg.norm(z, axis=-1, keepdims=True), 1e-12, None)


def gram(z):
    """Cosine Gram matrix: the quotient geometry, invariant to rotation, reflection and unit permutation."""
    return _unit(z) @ _unit(z).T


def pip(g_a, g_b):
    """Pairwise inconsistency between two Gram matrices, normalised by the reference's norm.

    0.0 means the two runs computed the same relative geometry. This is the quantity the whole repository
    is about; it is *not* a distance between weight vectors and not a seed-to-seed loss difference.
    """
    ga, gb = np.asarray(g_a, float), np.asarray(g_b, float)
    return float(np.linalg.norm(ga - gb) / max(np.linalg.norm(gb), 1e-12))


def pip_matrix(grams, g_ref):
    """Every pairwise PIP among a family of runs, against a fixed reference norm (the pretrained Gram)."""
    n = len(grams)
    nrm = max(np.linalg.norm(g_ref), 1e-12)
    d = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            d[i, j] = d[j, i] = np.linalg.norm(np.asarray(grams[i]) - np.asarray(grams[j])) / nrm
    return d


def spread(grams, g_ref):
    """Mean pairwise PIP: 'how much do these runs disagree', one number. This is the y-axis of the frontier."""
    d = pip_matrix(grams, g_ref)
    iu = np.triu_indices(len(grams), 1)
    return float(d[iu].mean()) if len(iu[0]) else 0.0


def drift(z, z_ref):
    """Mean 1 - cos(z, z_ref): how far the run moved the points, on average, from the frozen encoder.

    One number per run, no pairs. Every claim about 'at matched drift' is a claim about this quantity.
    """
    z, z_ref = _unit(z), _unit(z_ref)
    return float(1.0 - np.mean(np.sum(z * z_ref, axis=-1)))


def class_nn(z, y, k=10):
    """k-NN purity on the anchors (leave-one-out by construction: a point is never its own neighbour)."""
    s = gram(z).copy()
    np.fill_diagonal(s, -np.inf)
    k = int(min(k, len(s) - 1))
    nn = np.argpartition(s, -k, axis=1)[:, -k:]
    y = np.asarray(y)
    return float(np.mean(y[nn] == y[:, None]))


def ndcg_at_k(z_query, z_anchor, y_query, y_anchor, k=10):
    """Labelled retrieval quality: the ranking metric that a collapsed embedding cannot fake."""
    order = np.argsort(-(_unit(z_query) @ _unit(z_anchor).T), axis=1)
    y_anchor, y_query = np.asarray(y_anchor), np.asarray(y_query)
    top = order[:, :k]
    rel = y_anchor[top] == y_query[:, None]
    disc = 1.0 / np.log2(np.arange(2, k + 2))
    dcg = (rel * disc).sum(1)
    ideal = np.array([sum(disc[:min(k, int((y_anchor == yq).sum()))]) for yq in y_query])
    return float(np.mean(dcg / np.maximum(ideal, 1e-9)))


def recall_at_k(z_query, z_anchor, y_query, y_anchor, k=100):
    """Share of a query's same-label anchors that land in the top k."""
    order = np.argsort(-(_unit(z_query) @ _unit(z_anchor).T), axis=1)
    y_anchor, y_query = np.asarray(y_anchor), np.asarray(y_query)
    k = int(min(k, len(y_anchor)))
    hit = (y_anchor[order[:, :k]] == y_query[:, None]).sum(1)
    return float(np.mean(hit / np.maximum((y_anchor[None, :] == y_query[:, None]).sum(1), 1)))


def effective_rank(z):
    """exp(entropy of the normalised spectrum). 1.0 is collapse; this is the guard against winning PIP by dying."""
    z = np.asarray(z, float)
    sing = np.linalg.svd(z - z.mean(0, keepdims=True), compute_uv=False) ** 2
    p = sing / max(sing.sum(), 1e-12)
    p = p[p > 1e-15]
    return float(np.exp(-np.sum(p * np.log(p))))


def hubness(z, k=10):
    """Skewness of k-occurrence: high values mean a few points are everyone's neighbour."""
    s = gram(z).copy()
    np.fill_diagonal(s, -np.inf)
    k = int(min(k, len(s) - 1))
    idx = np.argpartition(s, -k, axis=1)[:, -k:]
    occ = np.bincount(idx.ravel(), minlength=len(s)).astype(float)
    sd = occ.std()
    return float(((occ - occ.mean()) ** 3).mean() / sd ** 3) if sd > 0 else 0.0


def matched(rows, key="pip", ref="t050", n_points=3):
    """Compare levers at MATCHED drift, inside the drift range all of them actually cover.

    Returns {lever: (dpip_rel_to_ref, dclass_nn_vs_ref, n_targets)} or {} when the windows do not overlap.
    Interpolation only: nothing is extrapolated outside a lever's own measured drift range.
    """
    by = {}
    for r in rows:
        by.setdefault(r["lever"], []).append(r)
    if ref not in by:
        return {}
    lo = max(min(x["drift"] for x in rs) for rs in by.values())
    hi = min(max(x["drift"] for x in rs) for rs in by.values())
    if hi <= lo:
        return {}
    targets = [lo + (hi - lo) * (i + 1) / (n_points + 1) for i in range(n_points)]

    def at(rs, k, t):
        xs = sorted(rs, key=lambda r: r["drift"])
        x = [r["drift"] for r in xs]
        y = [r[k] for r in xs]
        return float(np.interp(t, x, y)) if x[0] <= t <= x[-1] else None

    out = {}
    for lev, rs in by.items():
        if lev == ref:
            continue
        dp, dq = [], []
        for t in targets:
            a, b = at(rs, key, t), at(by[ref], key, t)
            qa, qb = at(rs, "class_nn", t), at(by[ref], "class_nn", t)
            if None in (a, b, qa, qb):
                continue
            dp.append((a - b) / max(b, 1e-9))
            dq.append(qa - qb)
        if dp:
            out[lev] = (float(np.median(dp)), float(np.median(dq)), len(dp))
    return out
