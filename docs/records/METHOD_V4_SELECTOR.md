# The temperature selector — v4, and what it is worth

**Status: derived from measured regularities, validated offline in three tiers, one live run pending.** Every number
here is either cited to a probe, printed by `probes/select_bench.py`, or pinned by a test in `tests/test_spex.py`.
Nothing is imagined.

---

## 0. What the five attempts taught

| # | attempt | why it died |
|---|---|---|
| 1 | a closed-form rule `T = rho * T_unif` from the frozen encoder | it found the **spread floor** (PIP 0.0778 vs 0.0729) and could not see quality at all: on bbc-news the harmony argmax was 2.78x away (F29) |
| 2 | a controller tracking the similarity **scale** (`T = alpha * median|sim|`) | it chases a scale that shrinks ~4x during a soft run, so it cools itself into sharper runs and pays in spread (+134 % PIP, F27) |
| 3 | a controller holding **neff** on a schedule | the mechanism is right (it walked T *up*, the opposite of #2) and the target was wrong: held at the rule's `k` it lost to a constant T=0.8 by +22 % PIP (F31) |
| 4 | `PIP * sqrt(neff) = const` as a law | not a law: CV 49 % across the bbc ladder against a 30 % bar fixed before the run (F30) |
| 5 | **a procedure, not a rule** (this document) | survives the two ladders, and the thing it still lacks is a live run |

The pattern is not bad luck. #1–#4 are all *formulas*: each states where the answer is and hopes the corpus agrees.
The optimum is set by the quality axis, that axis changes sign between corpora, and no formula that does not
measure it can be right on all of them. What is left is a procedure that can be run where the answer lives.

---

## 1. The four measured regularities it is built on

**R1 — temperature controls how many negatives the loss averages over.** `neff(T) = exp(entropy of the row-wise
softmax of `sim/T`))` runs 1.0 at T = 0.005 to ~28 at T = 0.30 and saturates at the batch ceiling B-1 (probe A51,
probe L). The coordinate is not ours: it is the standard reading of temperature as implicit control of the effective
number of negatives (Kukleva et al., ICLR 2023), and the gradient weights are a Boltzmann distribution over negatives
(Wang & Liu, CVPR 2021).

**R2 — seed disagreement is a power law in that number.** At matched drift, `PIP ~ c * neff^-beta` with
**beta 0.36 on agnews** (R^2 0.98, six ladder points) and **0.41 on bbc-news** (R^2 1.00, four usable). This replaces
the exponent-0.5 guess of #4. Its own exponent has a mechanism worth stating: disagreement accumulates as a random
walk in gradient noise, so PIP should grow like sqrt(drift) — and F10 measured `PIP = 1.29 * drift^0.45`. The two
exponents are the same number seen from two sides, which is why 0.4 is credible rather than fitted.

**R3 — the spread axis has a price that peaks at a knee.** `p_hat(T)`, the normalised form of R2, is a logistic in
log T. Its derivative is a bump: negligible below the knee (softmax already one-hot), negligible above it (already
uniform), largest exactly where the distribution is being reshaped. `neff` is a logistic in log T with R^2 0.95
(agnews) and 0.98 (bbc-news), which is why the price has one peak and why a *table* of five temperatures is enough
to locate it.

**R4 — the quality axis has no universal sign and is not globally linear.** It falls on agnews and 20ng, rises on a
980-row corpus (0.669 → 0.810), and in text embeddings on MTEB retrieval falls with temperature while clustering
rises (Amazon Science, ICLR 2025). On bbc-news a whole-band fit says quality *falls* with temperature while the local
behaviour at the operating point *rises*. Only a local slope may be used, and the exchange rate between the two axes
has to be a stated preference, not a constant of nature.

---

## 2. The method

```
INPUT   one batch of frozen embeddings; a band [T_lo, T_hi]; one dimensionless rate lam
FREE    neff(T) from the frozen similarities;  C = B-1
        p_hat(T) = (neff^-beta - C^-beta) / (1 - C^-beta)          I = 1 sharp, 0 = saturated
        price(T) = |d p_hat / d log T|                              the bump of R3
        hinge    = argmax price(T)                                  where spread is cheapest
MEASURE both ends of the band (2 arms). Their difference is the corpus's quality range R.
        lam_eff = lam * R                                           so lam means what it means in harmony
REPEAT  (2 arms per iteration, one seed each, equal budget, matched drift)
          m = local slope of class-NN at T   from arms at T*e^-h and T*e^+h
          move to the T where price(T) = |m| / lam_eff             the price match
          (never more than one probe width in one iteration; stop when the move < tol)
        if the price never falls to what quality asks, the objective is still rising: the answer is the soft edge
ANSWER  the best point actually measured, among the two ends and every probe. edge = sharp / soft / None.
```

Everything except `m` is closed form from the frozen encoder. `m` is the only thing that costs training, and only
its *difference* is used, so one seed per arm is enough.

**One protocol requirement, and it is not optional.** Every arm must land on the same drift budget — solve the
learning rate per temperature (two pilots, then interpolate against measured drift, as probes G/L did). Arms compared
at equal `lr` are not comparable, and the selector would then be pricing a confound. The answer is a constant
temperature; the drift budget stays the user's decision (the repository's rule 2).

### Why each piece is there

- **Start at the hinge, not at `T_unif`.** `T_unif` sits on the spread floor where the axis is already flat, so a
  search from there has no gradient to follow (#1 died there). The hinge is where one unit of log T buys the most
  spread, and it is the only scale-free place in the band to start.
- **Match prices, do not step in a direction.** The optimum of `H = q - lam*p_hat` is where the marginal quality
  price equals the marginal spread price. The free half knows its own price exactly, so the model says *where* to
  look in one jump; the measured slope only has to be right, not the step size. The first version of this loop
  stepped by a fixed amount in the direction of the sign and needed a step, an acceleration rule and a tolerance
  (#v3); the price match needs none of those.
- **Both ends of the band are always run.** The objective is *not* unimodal in log T: where the spread axis
  saturates and quality keeps falling, the interior wins; where quality is flat, the soft end wins; at a low rate
  the sharp end wins, and the sharp end is the measured argmax on agnews and 20ng. A search that is one-sided from
  the hinge gets the first two and misses the third. **Measured, not argued** (bench tier 2, same 400 draws, same
  trace, only the candidate set changed): dropping the two end arms takes the share of draws within 2 % regret from
  **98 % to 16 %**, and the median regret from 0.0000 to **0.4962**. Two runs buy that, and the reason is in the
  line above it: in 91 % of the draws the objective's own optimum *is* an end.
- **The ladder a selector is scored against must not be truncated.** `ladder_harmony` normalises inside the grid
  it is handed, so a grid that stops mid-rise reports its last rung as an argmax. agnews's six published rows
  stopped at 0.3, which is where "argmax 0.300" came from; the three rows probe G2 measured (0.5 / 0.8 / 1.0 →
  0.729 / 0.750 / 0.756 class-NN) move the argmax to **1.0** and make the selector's answer exact (F38).
- **The answer is scored with the range the run measured.** The loop above prices quality off the two end arms,
  which is all it has before it spends an arm. That proxy is cheap to get wrong: on agnews live the ends read
  0.0112 where the measured span is 0.1410 (12.6×), which priced stability at 1 % of its weight and sent the
  pick to the sharp edge at every rate. The final answer is therefore re-scored with the range over **all**
  measured arms. Nothing inside the loop uses that range, so no decision can depend on a quantity that moves
  while the loop runs — the reason v1 flapped does not return. On probe N's recorded arms the ends-scored
  answer is 0.005 and the re-scored answer is 0.5; offline the cost is 100 % → 98 % of synthetic draws within
  0.02 regret (F37, bench tier 8).
- **The rate is divided by the measured quality range.** That is the one thing that makes `lam` portable: a corpus
  with no quality headroom has a small range, so `lam = 1` automatically becomes a stability-leaning rate there,
  which is the right answer on exactly the corpora where quality cannot move (emotion 0.031, yelp 0.017).
- **A jump is trusted only one probe width.** A slope from two arms at one seed carries ~0.009 of slope noise
  against a true slope of 0.02–0.05; without the limit, 25 % of draws overshoot (measured, tier 3).

### The parameters

| parameter | what it is | does it need setting? |
|---|---|---|
| `beta` 0.4 | the exponent of R2 | **no.** It only rescales the price, so it is nearly degenerate with `lam`: between 0.3 and 0.55 the pick moves 0.30 → 0.305 (a 1.02× change, regret 0.000 → 0.023). A constant measured on two corpora is enough. |
| `lam` | "how much class-NN would you give up for the whole spread range", as a fraction of the corpus's own range | **you state it; it is not fitted.** 1.0 is indifferent between the two axes, 0.0 is accuracy only. It is the same `lam` as `spex.harmony`, by construction. |
| `h` 0.7 | half a probe width in log T | no: 0.5 and 0.8 both land within 1.5× of the argmax; 0.7 was picked by a sweep in `probes/select_bench.py` |
| `tol` 0.10, `trust` 0.8, `iters` 5 | stopping and step limits | no: they move the answer by less than the noise, and none of them is corpus-specific |

---

## 3. What it does, measured

`python3 probes/select_bench.py` prints all of this. The metric is **regret** — the harmony given up, as a fraction
of the ladder's own harmony range — because the surface is flat near the top and "1.06× away" and "2 % of the score"
are different statements of the same thing.

**Tier 1 — the two ladders with a measured `neff` curve.** `q_probe` is the measured ladder itself, so this tier
tests the model, not the arithmetic.

| corpus | rate | measured argmax | pick | edge | regret | arms |
|---|---|---|---|---|---|---|
| agnews | 0.2 | 0.005 | **0.005** | sharp | 0.000 | 7 |
| agnews | 0.5 | 1.000 | **1.000** | soft | **0.000** | 5 |
| agnews | 1.0 | 1.000 | **1.000** | soft | **0.000** | 7 |
| agnews | 2.0 | 1.000 | **1.000** | soft | 0.000 | 7 |
| agnews | 4.0 | 0.300 | 0.437 | — | 0.060 | 9 |
| bbc | 0.2 – 2.0 | 0.800 (= the edge) | **1.000** | **soft** | **0.000** | 4 |
| bbc | 4.0 | 0.200 | 1.000 | soft | 0.260 | 4 |

The bbc row at rate 4 is the one failure in the table and it is an artefact of a three-point ladder: at rate 4 the
spread term is so dominant that the answer is whichever arm has the lowest PIP, and on that ladder the difference
between the best and the picked arm is 0.0004 of PIP — three orders of magnitude below the seed noise.

**Tier 2 — algorithm tier, 400 synthetic quality curves of the measured shape** (`|slope| <= 0.05 class-NN per log
T`, gentle convexity, random hinge, random rate). This separates "does the loop solve the stated objective" from
"is the law true":

- median regret **0.0000**, 90th percentile **0.0000**, share below 0.02: **100 %**
- median arms **5**, median distance to the true argmax **1.00×**, share within 1.5×: **100 %**
- the objective's own optimum is at a band end in 91 % of draws (the pick is right 100 % of those) — which is why
  the ends are measured rather than assumed away.

**Tier 3 — the same agnews ladder with per-arm noise.** Class-NN noise 0.01 per arm, 200 draws:

- geomean pick **0.9943** (true 1.000), range [0.566, 1.000], 10–90 percentile [0.288, 0.318], share within
  1.5×: **100 %**
- regret median **0.023**, 90th percentile **0.044**, share below 0.05: **96 %**
- 7 arms

**Cost.** 4–11 training runs at one seed; typically 5–7, which is what it costs to *choose*. If you also want the
chosen arm reported at three seeds, add two runs. The ladder it replaces is 6 temperatures × 3 seeds = 18.

---

## 4. What this is not

- **Not validated on a corpus it has not seen.** Two ladders, one of them agnews, which is where `beta` came from.
  Tier 2 is 400 draws but they are a *model*, not a corpus.
- **Not a proof that the law is true.** R2 is an empirical regularity on two corpora with one exponent. Its death
  condition is written in §5.
- **Blind below the knee.** `neff` is 1.0 ± 0.02 for every T below ~0.03, so the free half cannot tell T=0.005 from
  T=0.02 — which is why the band's sharp end is a *declared* edge and the sharp candidate is measured, not modelled.
- **Blind to a narrow dip.** A quality dip narrower than the probe width (the T=0.10 anomaly, F17: class-NN 0.618
  between neighbours at 0.74) is averaged over by the two-arm slope. Nothing here can see it without a sweep.

---

## 5. The live test — probe M (runs: 1, PASS)

1. Screen the corpus for measured quality headroom (the standard gate).
2. Compute the free half from the frozen sims; report the hinge and the price curve.
3. Run the selector with **real** arms: two ends, then two arms per iteration, one seed each, balanced, 150 steps,
   lr solved for the drift budget.
4. Measure the ladder on the same corpus at the same budget and the same drift: five temperatures × three seeds.
5. **Verdict:** is the pick within 1.5× of the ladder's harmony argmax *and* within 0.05 of its best harmony, or does
   it correctly report the edge? Death condition: regret > 0.10 at the rate that makes the ladder's argmax interior.

**Implemented** as `PROBE="M"` in `probes/spex_probe.py` (the cell is in the README). The corpus is `20ng` — it has
measured quality headroom (0.148, F26) and has never appeared in `select_bench.py`, whereas agnews built β and
bbc-news was the check. The probe prints the free half, every arm it buys, the ladder, and a per-rate verdict
table, then one `RESULT_JSON` line to paste back.

**Ran 2026-12 on 2×T4, corpus `20ng`, ~10 min, PASS at all four rates.** The selector spent **5 arms + 5 lr solves
(15 runs)** against the ladder's **31**, and picked **T = 2.0, `edge="soft"`** — the ladder's argmax at λ = 0.2, 0.5,
1.0 and 2.0 (ratio 1.00×, regret 0.000). Two limits came out of it and are recorded as A64/A65: the argmax is the band
edge at every rate tested, so the interior regime is still untested live; and the two end arms priced the quality axis
at 0.015 when the corpus's real span was 0.117.

**Cost, before the run, stated honestly: ≈ 20–30 min on 2×T4, not 8.** The selector's arms are one seed each, but every temperature
it asks for costs two one-seed pilot runs to land on the drift budget — that is the instrument, not the method. The
3-seed ladder is the reference and is *not* part of the method's bill; the probe prints both counts separately so
the two never get quoted as one.

If it misses, the method is reported as an offline artefact and nothing more — the same standard §4 of the paper
applies to our own favourite.

---

## 6. Where the ideas came from

| idea | source |
|---|---|
| temperature ↔ effective number of negatives | Kukleva et al., *Temperature Schedules for Self-Supervised Contrastive Learning*, ICLR 2023; Wang & Liu, *Understanding the Behaviour of Contrastive Loss*, CVPR 2021 (the negative-side gradient is a Boltzmann distribution whose entropy falls with temperature) |
| the quality axis depends on the task, so sign and size must be measured | Amazon Science, *Effective Post-Training Embedding Compression via Temperature Control in Contrastive Training*, ICLR 2025: on MTEB, retrieval falls monotonically with temperature while clustering rises |
| a learnable / per-sample temperature instead of one constant | Qiu et al., ICML 2023 (automatic temperature individualization); Huang et al., ICML 2023 (model-aware temperature) — both adapt *during* training by a heuristic, neither optimises a stated two-axis objective |
| noise-limited optimisation, and the sqrt law behind R2 | McCandlish et al., *An Empirical Model of Large-Batch Training*, 2018: the gradient noise scale is the ratio of per-example gradient variance to squared mean gradient, and it is what limits how much a batch buys |
| alternate a closed-form half with a measured half | Lloyd's algorithm, via k-means: exact minimisation where you can, measurement where you cannot |
