# Method v2 — design, not yet measured

**Status: design only.** Nothing below has been run. Every number in it is either measured elsewhere (cited) or a
prediction waiting for probe K/L. If a claim here ever appears in the README without a probe behind it, that is a
bug in the README.

## The problem with what we have

`spex recipe` returns a temperature from a table of arms that were measured on four corpora. It works, and it
cannot be used on a corpus we never ran: `recommend()` refuses to extrapolate, which is the right behaviour and
not a method. A method has to answer "what temperature, on *this* data, before I run the sweep?".

The failed adaptive controller (probe J §17.5) is the other half of the motivation. It chased `T = alpha·median|sim|`,
i.e. the *scale* of the similarities. During a soft run that scale shrinks ~4×, so the controller cooled itself
into a sharper run, which is the direction that costs spread. It had no way to know that.

## What the score is

Two axes, each normalised inside one experiment so they are dimensionless, one stated exchange rate:

```
H_lam(T) = q_hat(T) - lam * p_hat(T)
q_hat    = (class-NN - q_lo) / (q_hi - q_lo)      1 = the ladder's best quality, 0 = its worst
p_hat    = (PIP      - p_lo) / (p_hi - p_lo)      0 = the ladder's best stability, 1 = its worst
```

`lam` = how much of the experiment's whole quality range you would give up to remove its whole spread range.
Both axes normalised *inside the same ladder* means `lam` is comparable across corpora, which a raw weighted sum
of PIP and class-NN is not. `H` is only defined at matched drift, so `ladder_harmony` takes no drift argument.

On the one ladder we have measured (probe G, agnews, drift 0.1007):

| lam | argmax | H |
|---|---|---|
| 0 – 0.3 | T = 0.005 – 0.010 | +1.000 … +0.703 |
| ≥ 0.45 | **T = 0.300** | **+0.662** |

So the answer is not a temperature, it is a switch: unless you would trade the entire spread range for 0.05 of
class-NN at better than ~2:1, take the soft end. That is a much stronger statement than "T = 0.3 is good", and it
is falsifiable on a second ladder.

## What the rule is

The rule has to be computable **before training**, from the frozen encoder, in milliseconds. Two forms, both with
exactly one constant, both scale-free:

```
A. neff rule      T* = the T at which  neff(T) = k*          k* ≈ 26   (of a 31 ceiling for batch 32)
B. uniformity     T* = rho * T_unif,  neff(T_unif) = 0.99(B-1)   rho ≈ 0.35
   neff(T) = mean_rows exp(entropy(softmax(sim / T)))
```

`neff` is the effective number of negatives the softmax weights. It is a property of the *shape* of the
similarity distribution, not its size, which is why one constant can survive corpora whose raw similarity scales
differ 4× (agnews 0.068, yelp 0.272).

**Honest weakness, recorded before the run:** `k*` sits at ~85–91 % of the ceiling, where the neff curve is flat,
so k does not pin T tightly. Form B is better conditioned because `T_unif` moves with the corpus. Probe K prints
both and probe L measures which one lands on the plateau. This is why the rule is stated as a *band* as well as a
point.

## Why this is not the controller that failed

| | failed (`scaled`) | v2 (`neff`) |
|---|---|---|
| quantity held | `median|sim|` — the **scale** | `neff` — the **shape** |
| when the distribution sharpens | T falls (chases the scale down) | T rises (holds the effective count) |
| direction of the run | towards sharper, i.e. more spread | towards uniform, i.e. less spread |
| anchoring | none; re-read from the current batch | target fixed once from the frozen encoder |

The direction is the whole difference. The failed controller walked into the cliff; this one walks away from it.

## Three claims, each with a way to die

1. **The law.** At matched drift, `PIP · sqrt(neff)` is roughly constant across temperatures and corpora. If so,
   the harmony curve is analytic and the optimum is where the marginal quality loss equals the marginal neff gain.
   *Dies if* `PIP·sqrt(neff)` varies by more than ~30 % across a ladder.
2. **The transfer.** `k*` measured on agnews predicts the harmony argmax on a corpus never used to fit it, within
   1.4×, and on the plateau. *Dies if* the prediction misses, in which case the rule is an agnews coincidence and
   gets reported as one.
3. **The controller.** Held at `k*` every step, the adaptive arm matches or beats the best fixed arm at matched
   drift (PIP ≤, quality ≥0.005 lower bound). *Dies if* it loses, in which case the honest answer is "the
   constant is enough; adaptation adds nothing", which is the answer for two designs already.

## Test plan

- **Probe K (~6 min)** — screen candidate corpora for measured headroom (3 arms × 2 seeds each, a screen and
  labelled as one), compute the neff curves and both predictions from the frozen encoder, take `k*` from the one
  measured ladder we have, and print the predictions for the winning corpus. Trains nothing for the rule.
- **Probe L (~10 min)** — on the corpus K picks: measure a 5-point ladder at matched drift (3 seeds) to get the
  corpus's own harmony argmax, then run the five arms K's PART 3 names, all at equal budget, and score each with
  `harmony`. This is the test of all three claims above.

## New corpora

Headroom is measured, never assumed (F26: two corpora chosen *for* headroom had none). Candidates, with the prior
and its reason:

| corpus | labels | why it might have headroom | risk |
|---|---|---|---|
| `dbpedia14` | 14 topics | topic labels over title+content; coarse enough for the encoder to partly resolve, fine enough to improve | long docs truncated to 64 tokens |
| `trec` | 6 question types | clear semantic categories, short text | question type is partly syntactic — the frozen encoder may already nail it (ceiling) |
| `yahoo` | 10 topics | question titles, like agnews but finer | 1.4 M rows; the slice is only 3000 |

The screen decides. A flat candidate is dropped from the method test, not carried along.
