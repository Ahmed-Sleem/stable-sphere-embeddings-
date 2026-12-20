# Limits

Written to be quoted, not hedged.

## What this repository cannot say

- **Nothing about other encoders.** Every number is `all-MiniLM-L6-v2` (22.7 M params, 384-d). The frontier may
  sit elsewhere for a 110 M model, a multilingual model, or a model trained without a sphere constraint.
- **Nothing about bitwise reproducibility.** Two runs in one pinned environment reproduce a *geometry*; the
  weights differ, and no claim is made otherwise.
- **Nothing about long training.** 150 steps, batch 32, 3000 documents. The one sweep that ran to 19.2 k
  sample-passes shows spread does not fall monotonically — it humps and decays — so the frontier measured here
  describes the early, useful band, not the asymptote.
- **Nothing about downstream tasks.** class-NN, nDCG and recall are proxies for retrieval quality. No labelled
  classifier was trained, so "quality" here means "the geometry separates classes", not "the task improves".
- **Nothing beyond three seeds.** Three seeds is enough to separate a 76 % spread difference and not enough to
  resolve a 5 % one. Effects of that size are marked as noise in the records and are not quoted.

## What is weaker than it looks

- **emotion has no quality headroom.** All twelve of its arms land in class-NN 0.383–0.414 whatever the
  temperature or drift. It tests the spread axis and says nothing about quality — in either direction.
- **Its matched-drift window is 0.013 wide** and rests on the top two arms of each curve, because its drift per
  learning rate is 2–3× agnews's. The weakest comparison in the study; flagged as such wherever it appears.
- **The quality axis is corpus-dependent** by a factor of five (0.031 → 0.150 headroom). A single-corpus
  conclusion about quality would have been wrong in both directions; two of the three corpora were needed.
- **Drift is a within-temperature law, not a sufficient statistic** — and one corpus proves it. On yelp the soft
  arms move **2.6× further and disagree 5.8× less** than the sharp ones (pooled r = **−0.20**), while inside each
  family the drift→spread fit is R² 0.96–0.99. Matching on drift is necessary to compare two levers; it is not
  sufficient to make them interchangeable, because temperature still separates spread by 76–93 % after matching.
- **Only two of four corpora can test the quality axis.** Measured trained-arm class-NN spread: 20ng 0.148,
  agnews 0.039, emotion 0.031, yelp 0.017. Both flat corpora carry fine-grained labels the encoder cannot resolve
  (affect classes, star ratings), so they constrain the spread result and say nothing about quality. I picked both
  of the flat ones *expecting* headroom; the gate now measures headroom before any verdict is printed.
- **The selector has one live run, and the run was easy on one axis.** Probe M (`20ng`, outside every fit) passed its
  pre-registered criterion in 15 runs against the ladder's 31 — but the ladder's argmax was the **soft band edge at
  λ = 0.2, 0.5, 1.0 and 2.0**, so what the run exercised was the both-ends rule and the method's refusal to override a
  measured edge. **The interior-argmax regime has never been exercised live** (A64). One corpus, one budget, one
  seed per arm for the selector's own arms.
- **The selector used to price quality from its two end arms — closed, and the fix has a measured offline cost.**
  On 20ng the ends read 0.779 / 0.794 (range 0.015) against a true span of 0.117, an 8× understatement that changed no
  pick; on agnews live the ends read 0.0112 against 0.1410, a **12.6×** understatement that sent the pick to the sharp
  edge at every rate (F36). The answer is now re-scored with the range over all measured arms, the search loop still
  running on the ends' proxy so no decision can depend on a range that moves (F37, A65 closed). What it costs: 98 %
  rather than 100 % of synthetic draws within 0.02 regret.
- **The selector's free axis is blind below the knee.** `neff` is 1.0 ± 0.02 for every T below ~0.03 on both
  measured ladders, so `p_hat` cannot separate T = 0.005 from T = 0.02: the sharp corner of the band is a *declared*
  edge whose candidate is measured, not modelled. Every Hill number of a near-one-hot softmax has this property.
- **The α "sharpness" parameterisation is not shown to be better than T.** Its one clean test (probe I) was void
  for two independent calibration reasons; the post-mortem is in `docs/RESULTS.md`.

## Known open questions

1. Does the frontier move with model width? (untested)
2. Is T = 0.10 a hole for every corpus, or only for these three? (a second-order anomaly, unmeasured)
3. Can a controller that re-reads the similarity scale beat a constant temperature when it is not fighting a
   floor? (re-designed, awaiting measurement)
4. What is the drift of the *asymptote*, and does quality survive the hump? (one sweep says spread decays; the
   quality side of that sweep is not measured)
