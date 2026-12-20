# spex — the measured temperature horizon for contrastive fine-tuning

When you fine-tune a sentence encoder with a contrastive loss on the unit sphere, two runs of the *same* recipe disagree.
They disagree by a fixed reciprocal-like quantity, and the temperature `T` decides how much of that disagreement you pay
for and how much accuracy you get in return.

This repository measures that exchange rate on real encoders, stores every number it measured, and ships the two things a
practitioner can use:

- **`spex.recommend`** — a lookup table of 59 measured arms (5 corpora × 4 temperatures × levers) that interpolates
  *inside* the measured grid and refuses to extrapolate. Ask for a goal and a drift budget, get a temperature, a learning
  rate, and the expected cost.
- **`spex.select`** — the selector. Given a frozen encoder and a handful of short probe runs, it prices the stability and
  quality axes and returns the temperature that maximises `H = q̂ − λ·p̂`. On the corpora tested it returns the measured
  ladder's own best arm in 5–7 runs instead of 18–31.

Everything is measured: `all-MiniLM-L6-v2` (22.7M params, 384-d), 150 steps at batch 32, three seeds (11/12/13), real
text. Nothing in this package is extrapolated, and no number appears anywhere in this repository without a file behind it.

```bash
pip install -e .            # numpy only
pip install -e ".[test]"    # + pytest
pip install -e ".[kaggle]"  # + torch/transformers/datasets, to reproduce the GPU probes
```

## Quickstart

```python
from spex import recommend

r = recommend("agnews", goal="reproducibility", drift=0.06)
print(r["temperature"], r["lr"], r["expected_pip"], r["expected_class_nn"])
# 0.3  5.3e-06  0.0642  0.7164
```

The four fields that matter in the returned dict: `temperature` (fixed value, not a schedule), `lr` (the learning rate
that lands this arm on the drift you asked for), `expected_pip` and `expected_class_nn` (what the arm cost, measured), and
`measured_window` (the drift range the arm was actually measured over — outside it, the call raises rather than guesses).

```python
recommend("agnews", goal="reproducibility", drift=0.8)
# ValueError: drift 0.8000 is outside the measured window for t300 on agnews (0.0534-0.0886);
#             change the target, or measure the missing arms. Nothing is extrapolated.
```

Coverage is uneven on purpose, and the code says so rather than interpolating: `agnews` and `20ng` resolve both goals
across their measured windows; `emotion` and `yelp` have a narrower spread of drifts; `bbc-news` was measured with **one
seed per arm**, so each of its arms is a single point with no window — asking for a recipe on it raises and tells you its
arms are evidence (`docs/RESULTS.md`, the sign flip), not recipes. `spex recipe --list` prints every window that exists.

Two goals exist, and they are the two ends of the trade: `"accuracy"` (T = 0.005, highest class-NN, widest seed spread)
and `"reproducibility"` (T = 0.30, 5–8× less spread at the same drift, quality unchanged). `"default"` is the library
default T = 0.05. **Never interpolate into T = 0.10** — it is a measured hole (near-lowest spread *and* near-worst
quality).

### Command line

```bash
spex recipe --corpus 20ng --goal accuracy --drift 0.10   # what to run
spex recipe --list                                       # every measured window
spex compare --corpus agnews                             # all levers at matched drift
spex export --out results/tables                         # rewrite the result tables from spex.data
```

## Reuse the metrics on your own encoder

The measurement side is independent of the recipe table. Anything with a `(n, d)` float array works:

```python
import numpy as np, spex

z_ref, z_a, z_b = np.load("ref.npy"), np.load("seed11.npy"), np.load("seed12.npy")

g_ref = spex.gram(z_ref)                      # (n, n) cosine Gram matrix
print("PIP, seed11 vs seed12 :", spex.pip(spex.gram(z_a), spex.gram(z_b)))   # 0 = the runs agree
print("PIP, seed11 vs frozen :", spex.pip(spex.gram(z_a), g_ref))
print("spread over 3 seeds   :", spex.spread([spex.gram(z) for z in (z_a, z_b, z_ref)], g_ref))
print("drift                 :", spex.drift(z_a, z_ref))                    # mean cosine to the frozen model
print("class-NN purity       :", spex.class_nn(z_a, labels, k=10))
```

Why PIP and not just "PIP": it is normalised by the frozen encoder's own Gram norm, so a value is comparable across
models and corpora, and a replay of the *same* weights gives 1.5e-6 — that is the floor, everything above it is the run
disagreeing with itself.

**Compare arms only at matched drift.** Comparing at equal learning rate is the mistake that makes the literature
disagree: a sharper temperature moves the geometry further for the same `lr`, and PIP is dominated by distance moved
(pooled r = +0.955). `spex.recipe.matched(rows)` does the matching for a table of arms.

## What the measurements say

| finding | number | evidence |
|---|---|---|
| a soft temperature removes most seed-to-seed disagreement at almost no accuracy | −76.1 % / −84.4 % / −83.9 % PIP for +0.005 / +0.006 / +0.029 class-NN, three corpora | `results/tables/headline_replication.csv` |
| sharpening is the mirror image | +14–24 % PIP for +0.03–0.04 class-NN | same |
| there is no accuracy cliff | quality falls smoothly with drift; the "cliff at 0.09" was an artefact of few points | `docs/RESULTS.md` — probe F |
| the sign of the accuracy effect is corpus-dependent | bbc-news reverses it: 0.669 → 0.810 as T rises | `results/tables/probe_L_bbc.csv` |
| stability is priceable before you train | PIP ≈ c·neff^−β, β ∈ [0.36, 0.64], computed from a frozen encoder | `spex.harmony.neff` |
| eight other remedies do not survive matched drift | EMA, ordering, Polyak, schedules, Gram anchoring, replay, weight decay, two-stage | `docs/RESULTS.md` — probe E |
| the selector returns the ladder's argmax | regret 0.000, 5–7 runs vs 18–31 | `results/tables/probe_M_20ng.csv` |

## Reproduce

The GPU probes are single-file, one probe per run, and print a `COPY_BLOCK` of JSON at the end that is the record.

```bash
PROBE=G  python probes/spex_probe.py     # the six-temperature frontier,  ~9 min on 2×T4
PROBE=M  python probes/spex_probe.py     # the selector, live on 20ng
PROBE=H  python probes/spex_probe.py     # the replication over three corpora
python probes/select_bench.py            # the offline selector bench (synthetic + replay), CPU, seconds
python probes/rt_campaign.py             # the CPU-instrument campaign, CPU
```

`probes/spex_kaggle.py` is the same harness in a Kaggle-friendly single cell; `probes/spex_probe.py` needs
`torch transformers datasets scikit-learn` and a CUDA device. Corpora download on first use.

## Tests

```bash
python -m pytest tests -q      # 48 passed
```

The tests pin the things that are easy to get silently wrong: the drift matching, the hinge, the selector's trust region
and its refusal to leave the measured band, PIP against a hand-computed matrix, and the recipe table's own arithmetic.

## Layout

```
spex/          the package: metrics, harmony (neff), recipe (table + interpolation), select (the selector), cli
probes/        one script per experiment; every stored number came out of one of these
tests/         48 tests
results/       raw/ (per-arm JSON) · tables/ (CSV) · figures/ (PNG)
docs/          RESULTS.md — every probe, its numbers, what it got wrong, and where each number lives
notebooks/     quickstart.ipynb
```

## What this does not claim

`docs/RESULTS.md` ends with the full list; the short version:

- Only **two of the five** corpora (`agnews`, `20ng`) can carry an accuracy claim — the others have too little headroom
  in the frozen encoder for the quality axis to be anything but noise.
- **One live outside-sample test.** The selector was replayed live on `20ng` alone.
- The power law's **exponent is a range**, not a constant, and the agnews `neff` column is interpolated, not measured.
- **No cost-matched learnable-temperature baseline was run**, and no significance test is quoted on the temperature arms:
  effect sizes are compared against the replay floor and the per-arm seed spread.
- `T = 0.10` is a hole with **no explanation**. It is measured, reported, and avoided by the code; it is not understood.

## Cite

`CITATION.cff` has the machine-readable form. The short version: cite this repository and the commit the numbers came
from.

## License

MIT — see `LICENSE`.
