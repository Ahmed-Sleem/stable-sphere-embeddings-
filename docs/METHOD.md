# The method

Two things are on offer: a **measurement discipline** and a **recipe**. The recipe is small on purpose — most of
what this project learned is that the obvious knobs do nothing.

## 1. What is being trained

A sentence encoder (`all-MiniLM-L6-v2`), fine-tuned with a symmetric in-batch contrastive objective on two dropout
views of the same batch:

```
z  = normalize(mean_pool(encoder(batch)))            # sphere-constrained: all points on the unit sphere
S  = z_a @ z_b.T / T                                 # a = view 1, b = view 2
L  = ½ · (CE(S, I) + CE(S.T, I))                     # InfoNCE against the in-batch diagonal
```

Everything else — heads, projection sizes, adversarial terms — was tried elsewhere and is not part of the recipe.
The only free parameters that survived measurement are **T**, the learning rate, and the number of steps.

In code: `probes/spex_probe.py` (`Run.step`), or `probes/spex_v2_kaggle.py` for the fuller harness.

## 2. Temperature

Four modes exist in the harness; two are worth using.

| mode | behaviour | verdict |
|---|---|---|
| `const` | T fixed for the run | **the method.** T = 0.005 for quality, T = 0.30 for reproducibility |
| `anneal` | cosine ramp T₀ → T₁ | measured, dominated by a constant soft T — do not use |
| `anneal_late` | soft, then sharp at 60 % | measured, dominated |
| `scaled` | T = α · median\|sim\| re-read each step | measured, not shown to help; see the probe I post-mortem |
| `neff` | bisect T until exp(entropy) hits a target | structurally blind below T ≈ 0.02 — dropped before any GPU time |

Measured constants that decide the choice:

- quality saturates for **T ≤ 0.02**; nothing sharper than **T ≈ 0.005** is worth running (+19 % spread, +0.001
  quality);
- **T = 0.10 is a hole**, not an interpolation point (bimodal behaviour, 179th of 183 arms in the catalogue);
- the spread/quality frontier is monotone between those ends.

## 3. Drift, and why learning rate is the wrong knob to tune

`drift = mean(1 − cos(z_run, z_frozen))` over the anchor set — a single number per run, no pairs.

It is a *within-temperature* law. Inside one temperature family spread rises with drift and the fit is tight
(R² 0.96–0.99, four families, four corpora). Across temperatures it breaks: on yelp the soft arms move 2.6×
further and disagree 5.8× less, and the pooled correlation over temperatures is −0.20. Temperature sets the price
of movement; drift sets how much movement you got. The practical consequence, which is the same either way:

- **tune the learning rate to a target drift** (0.05–0.10 is the measured band where quality is still rising),
  not to a loss value;
- **compare levers at matched drift only.** At equal learning rate, a "stabiliser" that slows the run down will
  look like it works and will be indistinguishable from training less;
- **stop at the drift you targeted.** Steps and learning rate are two currencies for the same purchase.

`spex recommend --drift ...` implements exactly this lookup and refuses to leave the measured window.

## 4. The rule

```
goal = accuracy          -> T = 0.005, lr from the drift lookup, 150 steps, batch 32
goal = reproducibility   -> T = 0.30,  lr from the drift lookup, 150 steps, batch 32
everything else          -> measure it; the frontier is not smooth everywhere
```

Expected numbers per corpus are in `spex/data.py` and `results/tables/`.

**For a corpus the table does not cover**, the rule above has nothing to look up, and `spex.select` replaces it with
a procedure rather than a guess:

```
free half     p_hat(T) = (neff(T)^-beta - C^-beta) / (1 - C^-beta),  beta = 0.4
              price(T) = |d p_hat / d log T|      a bump; its peak is the hinge, where the search starts
measured half two arms at T*e^+-h  ->  m = local d class-NN / d log T
update        jump to the T where lam * price(T) = |m|;  never more than one probe width
answer        the best point actually measured (both band ends are always run) + edge = sharp/soft/None
```

`PIP ∝ neff^-beta` is measured, not assumed: **beta 0.36 on agnews (R² 0.98)** and **0.41 on bbc-news (R² 1.00)**
(F32). `lam` is the same dimensionless exchange rate as in `spex.harmony`, calibrated on the quality range the two
end arms measure. Cost: 5–7 runs at one seed, versus 18 for a six-temperature ladder at three seeds. Offline it is
within 2 % of the measured harmony on agnews and reports the edge on bbc-news. **Live** (probe M, 20ng, a corpus
outside every fit) it spent 15 runs — 5 arms at one seed plus 5 learning-rate solves — and returned the ladder's
argmax at all four rates tested (T = 2.0, `edge="soft"`, regret 0.000), against 31 runs for the ladder itself. The
two caveats that came with it are in `records/AUDIT_AND_TODO.md` A64 and A65.

## 5. Measurement discipline

These are the rules that produced every number here, and the reason several earlier conclusions died:

1. **Measure the replay floor.** Same-seed replays differ even on a fixed GPU; every cross-seed number is reported
   against it (W ≈ 1.5 × 10⁻⁶ — five orders of magnitude below PIP).
2. **Never quote PIP alone.** Every arm also reports class-NN, nDCG, recall, effective rank and hubness.
3. **Compare at matched drift**, inside the drift range all levers actually cover, with interpolation only.
4. **Measure the headroom of the corpus first.** A corpus whose trained arms span under 0.02 class-NN can test
   spread and nothing else.
5. **Print any bound the controller hits.** A clipped temperature is indistinguishable from a design choice in the
   output unless it is counted (this is how probe I was caught).
6. **Pre-register the pass/fail before the run**, and write down what failing would mean.
7. **Declare search vs holdout.** A recipe chosen on a corpus is not evidence about that corpus.
