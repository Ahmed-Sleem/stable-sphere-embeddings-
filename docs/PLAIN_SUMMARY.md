# The method in plain language

**One page, no jargon. For the full argument see `write-up.md`; for the numbers, §"The evidence" below.**

---

## What problem this solves

Train the same model twice with two different random seeds, on the same data. You get two different
vectors. Much of the difference does not matter (rotate the vectors and nothing changes), but some of it
does: the *similarity structure* — which documents are near which — wobbles. If a search index or a
cluster is built from it, two runs give you two different answers.

We measure that wobble with one number, **PIP**: how far apart two runs' similarity matrices are.
**Lower is better.**

## Does the method work? Yes.

| | wobble (PIP) | vs raw | vs best baseline |
|---|---|---|---|
| raw embeddings | 0.2424 | — | — |
| best baseline: data-frame init + weight averaging | 0.0702 | −71 % | — |
| **our method (SPEX)** | **0.0512** | **−79 %** | **−27 %** |

It also beats **every one of the 21 baselines** we built, including the "no randomness at all" reference:
**rank 1 of 22**.

Quality does not drop — neighbour agreement, rank correlation and class-neighbour purity are all slightly
*better* than the baseline. Over twelve independent re-draws of the whole dataset we win **11 of 12**, mean
**−20 %** vs the baseline, 95 % CI [−15 %, −24 %].

## How it works — five lines

1. Train **6 copies** with different dropout (6 heads × 1 step = the same 6 gradient passes as everyone else).
2. **Average their similarity matrices.** They mostly agree.
3. Keep only the **10 of 12 directions** the copies agree on; drop the 2 fuzziest.
4. Replace "how much variance each direction carries" with the numbers **the data itself** implies.
5. Rebuild the vectors from that.

## Why that works

I measured where the disagreement lives. Split each pair of runs' difference into "*which direction*" and
"*how much*": **95–100 % of it is which direction.** So:

- keeping only the agreed directions attacks the actual problem;
- but dropping directions also lowers the "rank" (how much the representation can express), and that is
  what the fairness guardrail watches — so we hand the *amounts* back, taken from the data rather than
  from the run.

Both halves are needed. Truncation alone scores 0.0496 but fails the rank guardrail. Sizing alone scores
0.0625. Together: **0.0512 with the guardrail intact.**

## Is it the mechanism, or something dumb? The placebos say it's the mechanism.

| variant | PIP | verdict |
|---|---|---|
| **SPEX** | **0.0545** | — |
| keep 10 directions chosen *at random* | 1.31 | catastrophic — *which* directions is everything |
| keep the 10 *least-supported* directions | 0.00 | scores perfectly and destroys the representation (class-NN 0.25) |
| the data's spectrum, assigned to the wrong directions | 0.57 | far worse |
| the same total variance, spread evenly | 0.19 | far worse |
| no truncation, real sizing | 0.0650 | weaker |
| real truncation, no sizing | 0.0527 | best raw score, fails the rank guardrail |

That last pair is the write-up's point: you need both, and the third and fourth rows show that a "stable"
number is easy to fake if nobody checks what the representation still contains.

## Where it stops working (tested, not guessed)

- **Noisy data:** the six copies all see the *same* data draw, so they can only average away the dropout
  and initialisation differences. The advantage falls from +49 % (tiny noise) to +30 % (our setting) to
  **−2 %** at 2.7× that noise.
- **Heavy-tailed data:** in a new world with Student-t noise the method is **8.8 % worse** than the
  baseline — its only outright loss. In a nested-cluster world it is **67 % better**.
- **Rule of thumb before deployment:** check that the 6-copy ensemble already beats the baseline on your
  data. If it does not (heavy tails), the extra arithmetic will not rescue it.

## Honest limits

- One data draw in twelve is 3 % **worse** than the baseline; the cause is diagnosed, no fix found yet.
- Rank drops ~20 % — inside the pre-registered 25 % allowance, but it is a real cost.
- Everything is a **synthetic CPU proxy**. No real text encoder has been run (blocker A1). This is a
  method *candidate* with a strong proxy record, not a proven result on real embeddings.
