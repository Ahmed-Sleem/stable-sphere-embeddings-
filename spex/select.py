"""Choosing a contrastive temperature: a free model of one axis, measured arms on the other, alternated.

Shaped like Lloyd's algorithm, not like a formula: a cheap model of the half that can be computed, a repeated
measurement of the half that cannot, and a fixed-point update between them. Two parameters, neither tuned per
corpus, and it says so when the answer is at the edge of what it searched.

## The free half: a price for spread

At matched drift, seed disagreement follows a power law in the *effective number of negatives*,

    PIP(T) ~ c * neff(T) ** -beta        beta = 0.4  (measured 0.36 on agnews, R^2 0.98, six points;
                                                       0.41 on bbc-news, R^2 1.00, four usable points)

and ``neff`` -- the exp of the row-wise softmax entropy of the frozen similarities -- is computable from the frozen
encoder in milliseconds, before any training. The coordinate is not new: it is the standard reading of the
temperature as a control on how many negatives the loss actually averages over (Kukleva et al., ICLR 2023). What is
new here is treating its *derivative* as a price. Normalised against the batch ceiling ``C = B - 1``,

    p_hat(T) = (neff(T)**-beta - C**-beta) / (1 - C**-beta)      1 = sharpest, 0 = saturated floor
    price(T) = |d p_hat / d log T|                                how much spread one more unit of T buys

and the price is a **bump**: small below the knee (the softmax is already one-hot), small above it (already
uniform), largest exactly where the distribution is being reshaped. Its peak is the **hinge** -- the cheapest place
in the whole band to buy stability -- and it is where the search starts.

## The measured half: a price for quality

Quality has no universal sign and is not globally linear: class-NN falls with temperature on agnews and 20ng,
*rises* on a 980-row corpus, and on MTEB retrieval falls while clustering rises (Amazon Science, ICLR 2025). So it
is measured, two arms at a time, and only the local slope is used:

    m(T) = d class_NN / d log T     from arms at T*e^-h and T*e^+h at equal budget

## The update

Harmony is ``H = q - lam * p_hat`` (see `spex.harmony`), so ``dH/dlogT = m + lam * price`` and the optimum is where
the two prices are equal -- the same marginal condition that prices anything else. Everything except `m` in that
equation is closed form, so one measured slope says where to look:

    start at the hinge;  each iteration measures m, then jumps to the T where lam * price(T) = |m|

with the jump trusted only as far as it came from (one probe width), and a stopping tolerance in log T. If the price
never falls to what quality asks, the objective is still rising at the edge and the edge is the answer.

Two details are not decoration:

* **Both ends of the band are always run.** The objective is not unimodal in log T -- where the spread axis
  saturates and quality keeps falling, the interior wins; where quality is flat, the soft end wins; at a low
  exchange rate the sharp end wins, and it is a measured argmax on agnews and 20ng. Ends are candidates, and they
  also measure the corpus's quality range. What they are worth, measured rather than argued: on 400 synthetic draws,
  removing them from the candidate set takes the share within 2 % regret from 100 % to 16 %.
* **That range is what makes `lam` portable.** `lam` is divided by the measured edge-to-edge quality range, so it is
  dimensionless and means exactly what `lam` means in `spex.harmony`: 1.0 is "the whole quality range for the whole
  spread range", 0.0 is "accuracy only". A corpus with no quality headroom gets a small rate automatically and the
  method buys stability, which is the right answer there.

## The protocol it assumes

Every arm must be run at the **same drift budget**: solve the learning rate for each temperature the way the probes
did (two pilots, then interpolate against measured drift), so that the only difference between two arms is the
temperature. A comparison of arms at equal `lr` is not a comparison of arms -- that is the whole protocol of this
repository, and the selector inherits it. The answer is a constant temperature; the drift budget is still yours to
state.

## What it costs, and what it does not promise

Two ends plus two arms per iteration plus one last arm at the answer: typically five to seven runs at one seed
(only the *difference* of two arms is used, so one seed per arm is enough), eleven at worst, against eighteen for a
six-temperature ladder at three seeds. It returns the best point it actually measured, and the band edge it ended on,
if any -- on bbc-news that is the honest answer, since quality rose monotonically to the last temperature measured.

Offline validation is in `probes/select_bench.py`, in three tiers that answer three different questions: on the two
ladders with a measured `neff` curve it lands at 0.288 against a measured argmax of 0.300 on agnews (regret 2 % of
the harmony range) and reports the soft edge on bbc-news, where the measured argmax is the edge; on 400 synthetic
curves of the measured shape it finds the objective's own argmax in 100 % of draws; with the repository's per-arm
noise (0.01 class-NN) the answer stays within 1.5x of the argmax in 100 % of draws and within 5 % of the best
harmony in 96 %. That is still n = 2 corpora with a measured `neff`, one of them the corpus `beta` was read from. **It has now run live** (`PROBE="M"`, 20ng — outside every fit): 5 arms at one seed plus 5 learning-rate solves, 15
runs, pick 2.0 / `edge="soft"`, which is the ladder's argmax at all four rates tested, against 31 runs for the ladder.
Two caveats travel with that result and are recorded rather than smoothed: the argmax was a band edge at every rate
tested, so the interior-argmax regime is still untested live; and this module calibrates `lam` on the quality range
between its two **end** arms, which on 20ng (0.015) was eight times smaller than the range over all its arms (0.117)
because the corpus's quality curve dips in the middle — measured in `probes/select_bench.py` tier 6 to change no
pick on those arms and to cost at most 0.02 of the harmony span in a constructed worst case.
"""

import math

import numpy as np

from .harmony import neff

__all__ = ["PIP_BETA", "model_from_sims", "model_from_table", "spread_cost", "spread_price",
           "hinge_temperature", "start_temperature", "select"]

PIP_BETA = 0.4          # measured 0.36 (agnews, neff column unverified) and 0.64 (20ng, verified); the
                        # exponent is corpus-dependent (A66) and this module is indifferent to it: 0.20 ->
                        # 0.55 moves the pick 1.02x, so 0.4 sits inside the interval the answer ignores
BAND = (0.005, 2.0)     # default search band: the measured left edge of the quality plateau (F22) to soft
_GRID = 129             # points on the free axis; the model is smooth, this is plenty


def _beta(model, beta):
    return float(beta if beta is not None else model.get("beta", PIP_BETA))


def spread_cost(n, ceiling, beta=PIP_BETA):
    """Normalised spread: 1 at the sharp end, 0 once the softmax saturates. `ceiling` is B-1."""
    n = np.clip(np.asarray(n, dtype=float), 1.0, max(float(ceiling), 1.0 + 1e-9))
    lo = float(ceiling) ** (-beta)
    return (n ** (-beta) - lo) / max(1.0 - lo, 1e-12)


def _logistic(temps, neffs, ceiling):
    """Fit neff(T) = 1 + (C-1) sigmoid(a + b log T) by least squares on the logit.

    The measured ladders are both logistic in log T (R^2 0.95 and 0.98), and a real neff curve computed
    from a similarity matrix is by construction a smooth monotone sigmoid, so this is a smoothing
    assumption, not a shape invented here. It matters because p_hat's *slope* is the whole free half and
    piecewise-linear interpolation of five points has no usable slope.
    """
    x = np.log(np.asarray(temps, dtype=float))
    s = np.clip((np.asarray(neffs, dtype=float) - 1.0) / max(float(ceiling) - 1.0, 1e-9), 1e-6, 1 - 1e-6)
    y = np.log(s / (1.0 - s))
    b, a = np.polyfit(x, y, 1)
    return float(a), float(b if b > 1e-6 else 1e-6)


def model_from_sims(sims, ceiling=None, beta=PIP_BETA):
    """The free half, from the frozen similarities themselves. No training, no table."""
    S = np.asarray(sims, dtype=float)
    ce = int(ceiling or (S.shape[0] - 1))
    return dict(neff=lambda T: neff(S, float(T)), ceiling=ce, beta=float(beta))


def model_from_table(temps, neffs, ceiling, beta=PIP_BETA, smooth=True):
    """The free half, from a measured (T, neff) curve. `smooth` fits the logistic; otherwise log-log interp."""
    temps, neffs = np.asarray(temps, float), np.asarray(neffs, float)
    if smooth and len(temps) >= 2:
        a, b = _logistic(temps, neffs, ceiling)

        def f(T):
            return 1.0 + (ceiling - 1.0) / (1.0 + np.exp(-(a + b * math.log(float(T)))))
        return dict(neff=f, ceiling=int(ceiling), beta=float(beta), logistic=(a, b))
    lt, ln = np.log(temps), np.log(neffs)
    return dict(neff=lambda T: float(np.exp(np.interp(math.log(float(T)), lt, ln))),
                ceiling=int(ceiling), beta=float(beta))


def _axis(model, band=BAND, beta=None, n=_GRID):
    """p_hat and its price on a log grid over the band, computed once and cached on the model."""
    b = _beta(model, beta)
    key = (float(band[0]), float(band[1]), b, int(n))
    cache = model.setdefault("_axis", {})
    if key not in cache:
        xs = np.linspace(math.log(band[0]), math.log(band[1]), int(n))
        ps = spread_cost([model["neff"](math.exp(x)) for x in xs], model["ceiling"], b)
        ps = np.maximum.accumulate(-ps).__neg__()      # p_hat must not increase with T (guards a bad table)
        price = -np.gradient(ps, xs)                    # d p_hat / d log T <= 0, so the price is >= 0
        cache[key] = (xs, ps, np.maximum(price, 0.0))
    return cache[key]


def _interp(xs, ys, x):
    return float(np.interp(float(x), xs, ys))


def spread_price(model, T, band=BAND, beta=None):
    """|d p_hat / d log T| -- how much spread one more unit of log T buys."""
    xs, _, price = _axis(model, band, beta)
    return _interp(xs, price, math.log(float(T)))


def hinge_temperature(model, band=BAND, beta=None):
    """Where the spread price peaks: the cheapest place to buy stability. Free, and start the search here."""
    xs, _, price = _axis(model, band, beta)
    return float(math.exp(xs[int(np.argmax(price))]))


def start_temperature(model, band=BAND, beta=None):
    """Alias for `hinge_temperature`, kept because 'where do I start' is the question people ask."""
    return hinge_temperature(model, band, beta)


def select(model, q_probe, lam=1.0, band=BAND, h=0.7, iters=5, tol=0.10, beta=None, trust=0.8):
    """Run the alternation. `q_probe(T) -> class_NN` is the only thing that costs training.

    `lam` is the exchange rate, dimensionless and calibrated on the corpus's own measured quality range, so it
    means exactly what `lam` means in `spex.harmony`: 1.0 is "the whole quality range for the whole spread range",
    0.0 is "accuracy only". It is a stated preference, not a constant to fit.
    `h` is half the width of a slope probe in log T, `tol` the convergence tolerance in log T, and `trust` the
    furthest one iteration may move: a slope from two arms is noisy, so a jump is only trusted as far as it came
    from -- one probe width, which caps what a bad slope can cost.

    Returns a dict with the answer and its evidence: ``T``, ``edge`` (None, "sharp" or "soft"), ``trace``,
    ``arms`` (training runs spent), ``q_range`` (the measured quality range `lam` was calibrated against),
    ``lam_eff``, and ``p_hat``/``q`` at the answer.
    """
    b = _beta(model, beta)
    lo, hi = float(band[0]), float(band[1])
    xs, ps, price = _axis(model, band, b)
    x_lo, x_hi = math.log(lo), math.log(hi)
    x_h = math.log(hinge_temperature(model, band, b))

    seen = {}

    def q(T):
        x = round(math.log(float(T)), 9)
        if x not in seen:
            seen[x] = float(q_probe(math.exp(x)))
        return seen[x]

    def slope(x):
        xa, xb = max(x_lo, x - h), min(x_hi, x + h)
        if xb - xa < 1e-9:
            return 0.0
        return (q(math.exp(xb)) - q(math.exp(xa))) / (xb - xa)

    # Both ends, always. They are candidates in their own right -- the objective is not unimodal in log T, and on
    # two of the five measured corpora the answer is an end -- and their difference is the quality range that
    # makes `lam` comparable between corpora.
    q_lo, q_hi = q(lo), q(hi)
    q_range = max(abs(q_hi - q_lo), 5e-3)
    lam_eff = float(lam) * q_range

    trace, converged = [], False
    blo, bhi = min(max(x_h, x_lo), x_hi), x_hi      # bracket in log T: dH > 0 at blo, dH <= 0 at bhi
    x = blo
    for _ in range(int(iters)):
        m = slope(x)
        dH = m + lam_eff * _interp(xs, price, x)
        trace.append(dict(T=math.exp(x), m=m, price=_interp(xs, price, x), dH=dH, p_hat=_interp(xs, ps, x)))
        if dH > 0:
            blo = max(blo, x)
        else:
            bhi = min(bhi, x)
        need = abs(m) / max(lam_eff, 1e-12)          # the spread price needed to justify staying put
        past = xs >= x
        above = np.nonzero(price[past] <= need)[0]
        if not len(above):             # the spread price never falls to what quality asks: nothing to match, so
            x = x_hi                   # the objective is still rising at the band edge and the edge is the answer
            break
        x_star = min(max(float(xs[past][int(above[0])]), blo), max(bhi, blo))
        x_star = min(max(x_star, x - trust), x + trust)      # a noisy slope may not throw the search
        if abs(x_star - x) < tol:
            x, converged = x_star, True
            break
        x = x_star
    else:                      # out of iterations without a price match: the middle of what is left to search
        x = 0.5 * (blo + bhi)
    x = min(max(x, x_lo), x_hi)
    q(math.exp(x))          # one last arm at the converged point, so the answer is a measurement, not a model

    # The answer is the best point actually measured -- two ends plus everything the loop spent an arm on --
    # and it is scored with the corpus's quality range as measured over ALL of those arms, not just the two ends.
    # The ends are a proxy the search needs before any other arm exists, and on a corpus whose quality dips in the
    # middle they understate the range badly: agnews live, ends 0.011 against all arms 0.141 (12.6x), which prices
    # stability at 1 % of its true weight and sent the pick to the sharp edge at every rate (probe N). Re-scoring
    # once at the end costs nothing, adds no feedback into the search -- the loop above still uses the ends' proxy,
    # so nothing it decided can depend on a range that moves -- and it is the difference between a calibrated rate
    # and an uncalibrated one.
    q_all = [q(math.exp(xc)) for xc in seen]
    q_range_final = max(max(q_all) - min(q_all), q_range, 5e-3)
    lam_final = float(lam) * q_range_final

    def harmony_at(xc):
        return q(math.exp(xc)) - lam_final * _interp(xs, ps, xc)
    best = max(sorted(seen.keys()), key=harmony_at)
    edge = "sharp" if best <= x_lo + 1e-9 else ("soft" if best >= x_hi - 1e-9 else None)
    return dict(T=float(math.exp(best)), edge=edge, converged=bool(converged), trace=trace,
                arms=len(seen), lam=float(lam), lam_eff=lam_eff, q_range=q_range,
                lam_eff_final=lam_final, q_range_final=q_range_final,
                p_hat=_interp(xs, ps, best), q=q(math.exp(best)),
                band=(lo, hi), hinge=float(math.exp(x_h)))
