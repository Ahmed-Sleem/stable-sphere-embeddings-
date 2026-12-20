"""Choosing a contrastive temperature: one free model, one measured number per step.

This is the method that survived four failed attempts, and it is deliberately shaped like Lloyd's algorithm rather
than like a formula: a cheap model of the part that can be computed, a repeated measurement of the part that cannot,
and a fixed-point update between them. It is not optimal. It is near-optimal, it converges, it needs two parameters
neither of which is tuned per corpus, and it says so when the answer is at the edge of what it can see.

## What is free, and what has to be measured

At matched drift the spread axis is a power law in the effective number of negatives (measured: exponent 0.36 on
agnews with R^2 0.98, 0.41 on bbc-news with R^2 1.00; five points each, one corpus for development and one for
test):

    PIP(T) ~ c * neff(T) ** -beta,      beta = 0.4

`neff` comes from the frozen encoder in milliseconds, so the whole *shape* of the spread axis is free. Normalised to
[0, 1] with the batch ceiling C = B-1 as the saturated end and 1 as the sharp end:

    p_hat(T) = (neff(T)**-beta - C**-beta) / (1 - C**-beta)         1 = as unstable as possible, 0 = floor

The quality axis is *not* free and is not globally linear -- it falls with temperature on large corpora and rises on
small ones (0.669 -> 0.810 on 980 rows). So it is measured locally, two arms at a time, and only its slope is used:

    m(T) = d class_NN / d log T

## The update

Harmony is H = q_hat - lam * p_hat (see `spex.harmony`). Its derivative in log T is

    dH/dlogT = m(T) - lam * dp_hat/dlogT

with the second term in closed form from the frozen encoder. So one measured slope gives the direction, and the
step is accelerated while the sign holds and halved when it flips -- the same enough-times-a-direction trick that
makes a line search cheap. It stops when the step falls below `tol` in log T.

Two facts make this work when a closed form would not:

- Quality is convex in log T (flat, then plunging). A global slope across the whole band is meaningless -- on
  bbc-news a global fit says quality *falls* with temperature while the local behaviour at the operating point
  rises. The iteration only ever uses a local slope.
- `p_hat` is steep only in the knee and flat at the floor, so the update automatically spends its steps where
  softening still buys something and stops where it does not.

## What it costs and what it does not promise

Each iteration is two arms (one seed each, the *difference* is what is used) at equal budget, so three or four
iterations cost roughly what two full sweep temperatures cost. It returns `edge=True` when the answer sits on the
band boundary, which means the optimum is outside what was searched -- on bbc-news that is the honest answer, since
quality rose monotonically to the last measured temperature.

Validated offline against the two measured ladders in this repository (agnews: picks 0.36 against a measured argmax
of 0.30; bbc-news: climbs to the band edge, where the measured argmax also sits). That is n = 2 and one of them is
the corpus beta was read from. A live confirmation is the outstanding experiment, and until it exists this module is
a hypothesis with a test, not a result.
"""

import numpy as np

from .harmony import neff

__all__ = ["PIP_BETA", "model_from_sims", "model_from_table", "spread_cost", "dspread_dlogt",
           "start_temperature", "next_temperature", "select"]

PIP_BETA = 0.4      # measured 0.36 (agnews) and 0.41 (bbc), five ladder points each
_BAND = (0.005, 2.0)


def model_from_sims(sims, ceiling=None, beta=PIP_BETA):
    """The free half of the method: everything the frozen encoder can tell us about the spread axis."""
    ce = int(ceiling or (np.asarray(sims).shape[0] - 1))
    S = np.asarray(sims, dtype=float)
    return dict(neff=lambda T: neff(S, T), ceiling=ce, beta=float(beta),
                dphi=lambda T: dspread_dlogt(S, T, beta=beta))


def model_from_table(temps, neffs, ceiling, beta=PIP_BETA):
    """Same, from a measured (T, neff) curve. Used to check the method offline against ladders we already ran."""
    lt, ln = np.log(np.asarray(temps, float)), np.log(np.asarray(neffs, float))
    return dict(neff=lambda T: float(np.exp(np.interp(np.log(T), lt, ln))), ceiling=int(ceiling),
                beta=float(beta))


def spread_cost(n, ceiling, beta=PIP_BETA):
    """Normalised spread: 1 at the sharp end, 0 once the softmax saturates. `ceiling` is B-1."""
    n = np.clip(np.asarray(n, dtype=float), 1.0, float(ceiling))
    lo = float(ceiling) ** (-beta)
    return (n ** (-beta) - lo) / (1.0 - lo)


def dspread_dlogt(sims, T, beta=PIP_BETA, h=1e-3):
    """d p_hat / d log T straight from the frozen similarity matrix. Negative everywhere."""
    ce = np.asarray(sims).shape[0] - 1
    hi = spread_cost(neff(sims, T * np.exp(h)), ce, beta)
    lo = spread_cost(neff(sims, T * np.exp(-h)), ce, beta)
    return float((hi - lo) / (2 * h))


def dspread_dlogt_m(model, T, beta=None, h=1e-3):
    """The same derivative for a table-backed model."""
    b = float(beta if beta is not None else model["beta"])
    hi = spread_cost(model["neff"](T * np.exp(h)), model["ceiling"], b)
    lo = spread_cost(model["neff"](T * np.exp(-h)), model["ceiling"], b)
    return float((hi - lo) / (2 * h))


def start_temperature(model, band=_BAND, beta=None):
    """Start where half the achievable spread cost is gone -- the point where the rest is quality's problem."""
    b = float(beta if beta is not None else model["beta"])
    grid = np.exp(np.linspace(np.log(band[0]), np.log(band[1]), 400))
    cost = np.array([spread_cost(model["neff"](t), model["ceiling"], b) for t in grid])
    return float(grid[int(np.argmin(np.abs(cost - 0.5)))])


def next_temperature(T, m, model, lam, band=_BAND, step=0.6, beta=None):
    """One fixed-point step. `m` is the measured local quality slope per log T."""
    d = float(m) - float(lam) * dspread_dlogt_m(model, T, beta)
    Tn = float(np.clip(T * np.exp(float(step) * np.sign(d)), band[0], band[1]))
    return Tn, d, bool(Tn >= band[1] - 1e-12 or Tn <= band[0] + 1e-12)


def select(model, q_probe, lam=1.0, band=_BAND, iters=5, h=0.8, step=0.6, tol=0.08, beta=None):
    """Run the loop. `q_probe(T) -> class_NN` is the only thing that costs training.

    Returns the chosen temperature, the trace, and flags: `edge` (the answer sits on the band boundary, so the
    optimum is outside what was searched) and `converged`.
    """
    b = float(beta if beta is not None else model["beta"])
    T = start_temperature(model, band, b)
    trace, step_now, edge, converged, prev_sign = [], float(step), False, False, None
    for _ in range(int(iters)):
        m = (float(q_probe(T * np.exp(h))) - float(q_probe(T * np.exp(-h)))) / (2.0 * h)
        Tn, d, hit_edge = next_temperature(T, m, model, lam, band, step_now, b)
        trace.append(dict(T=T, next=Tn, m=m, dphi=dspread_dlogt_m(model, T, b), dH=d, step=step_now))
        if hit_edge:
            edge, T = True, Tn
            break
        if abs(np.log(max(Tn, 1e-12) / T)) < tol:
            converged, T = True, Tn
            break
        sign = d > 0
        if prev_sign is not None:              # accelerate while the direction holds, halve it when it flips
            step_now = min(1.5, step_now * (1.5 if sign == prev_sign else 0.5))
        prev_sign, T = sign, Tn
    return dict(T=float(T), trace=trace, edge=edge, converged=converged, lam=float(lam),
                p_hat=float(spread_cost(model["neff"](T), model["ceiling"], b)))
