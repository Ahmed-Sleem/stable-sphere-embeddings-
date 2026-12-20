> **SUPERSEDED by `METHOD_V4_SELECTOR.md` and `spex/select.py` as of session 24.** Kept because the failure is
> informative: v3's fixed-point loop had the right shape and the wrong update. It stepped in the direction of the
> sign, with a step size, an acceleration factor and a tolerance to tune; it flapped on agnews
> (0.361 → 0.219 → 0.361), needed 3–5 iterations, and its `edge` flag came from a clipped step rather than from the
> objective. v4 replaces the step with a price match — same closed-form half, same measured half, no step size —
> and lands 0.288 where v3 landed 0.318, at the same stated rate. The module API below is v3's and no longer
> exists.

# Method v3 — the selector that survived

**Status: derived from measured regularities, validated offline on the only two ladders that exist, awaiting one live
run.** Every number below is either cited to a probe or pinned by a test. Nothing is imagined.

## The four insights it is built on

1. **Within a temperature, spread is a function of drift.** R² 0.96–0.99, slopes 1.38 / 0.90 / 0.34 / 0.40 per unit
   drift as the temperature softens (probe J §17.3). So spread can be compared across arms once drift is equal.
2. **Across temperatures, spread is governed by the effective number of negatives.** `neff(T) = E exp(entropy of
   softmax(sim/T))` runs 1.0 at T = 0.005 to ~28 at T = 0.30 and then saturates at the batch ceiling `B-1`
   (probe A51, probe L). The sharp end weights one negative; the soft end weights all of them.
3. **PIP is a power law in neff, not in √neff.** Measured: exponent **0.36** on agnews (R² 0.98, six points) and
   **0.41** on bbc-news (R² 1.00, four usable points). The earlier attempt at a scale-free law used √neff and failed
   at CV 49 % (F30). The same data supports the law with the right exponent — that is a correction, not a rescue:
   the exponent was fitted *after* the failure and is tested on one corpus it was not fitted on.
4. **The quality axis has no universal sign and is not globally linear.** It falls with temperature on agnews and
   20ng, and rises on a 980-row corpus (0.669 → 0.810). A global slope across a wide band is therefore meaningless:
   on bbc-news a whole-band fit says quality *falls* while the local behaviour at the operating point rises. Only a
   **local** slope may be used.

## The method

```
INPUT   one batch of frozen embeddings; lambda; drift budget D; band [T_lo, T_hi]
FREE    C = B-1 ;  neff(T) from the frozen similarities
        p_hat(T) = (neff(T)^-beta - C^-beta) / (1 - C^-beta),  beta = 0.4        # 1 unstable, 0 at the floor
        start at the T where p_hat = 0.5                                          # half the spread cost is gone
REPEAT  (each iteration costs two arms, one seed each, equal budget, at matched drift)
          measure class-NN at T*e^-h and T*e^+h   ->  m = delta / 2h               # local quality slope
          dH = m - lambda * dp_hat/dlogT                                          # direction
          T <- T * exp(step * sign(dH)) ; step *= 1.5 if the sign held, 0.5 if it flipped
UNTIL   the step < tol in log T, or the band edge is hit
RETURN  T*, the trace, and edge / converged flags
```

Everything except `m` is closed form from the frozen encoder. `m` is the only thing that costs training: two arms
per iteration, and only their *difference* is used, so one seed per arm suffices. Three or four iterations cost
about what two sweep temperatures cost.

## Parameter count

Two, and neither is per-corpus:

- **β = 0.4** — the spread power law. Measured on two corpora, 0.36 and 0.41.
- **λ** — the user's exchange rate between the whole quality range and the whole spread range (see
  `spex.harmony`). Empirically it barely matters between 0.5 and 2, because `|dp_hat/dlogT|` moves fast exactly
  where the decision is made. A knob that mostly does not need setting is a feature here.

## Offline validation, and what it is worth

Against the two measured ladders, driving `q_probe` from the ladder itself:

| corpus | measured harmony argmax | selector | verdict |
|---|---|---|---|
| agnews (dev) | 0.300 | **0.354** | near-optimal, 1.18× |
| bbc-news (test) | 0.800 = the band edge | climbs, returns **edge=True** | correct: the optimum is outside the band |

**n = 2, one of them the corpus β was read from.** This is a hypothesis with a test, not a result. It does not
belong in a claims table until one live run confirms it on a corpus with a measured ladder that the selector did not
see — probe M, below.

## The live test (probe M)

1. Screen the corpus for measured headroom (standard gate).
2. Compute the model from frozen sims; select `T*` with two *real* arms per iteration (balanced, one seed, 150
   steps, lr solved for the drift budget).
3. Measure the ladder on the same corpus at the same budget: five temperatures, three seeds.
4. Verdict: is `T*` within 1.5× of the ladder's harmony argmax, or does it correctly report the edge? Cost ≈ 5 min.

If it misses, the method is reported as an offline artefact and nothing more. That is the same standard §4 of the
paper applied to our own favourite.

## Why this shape, and not a formula

Each of the four earlier attempts failed for a structural reason that a fixed formula cannot dodge:

- α tracked the *scale* of the similarities, which shrinks, so it moved the wrong way;
- the neff rule imposed a *global* target, so it landed on the spread floor and could not price quality;
- the law behind it (`PIP·√neff`) was wrong in its exponent;
- the neff-held controller had a correct mechanism and a bad target.

The selector dodges all four by refusing to be a formula: it models the axis that is free (spread, via `neff`) and
*measures* the axis that is not (quality, locally), then iterates. It is the difference between "a rule for T" and
"a procedure that finds T", and only the second one can respect a quality axis that flips sign.
