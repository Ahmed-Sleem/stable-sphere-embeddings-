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
- **Drift is a dominant axis, not a sufficient statistic.** After conditioning on drift there is real residual
  structure, and the temperature explains part of it.
- **The α "sharpness" parameterisation is not shown to be better than T.** Its one clean test (probe I) was void
  for two independent calibration reasons; the post-mortem is in `docs/RESULTS.md`.

## Known open questions

1. Does the frontier move with model width? (untested)
2. Is T = 0.10 a hole for every corpus, or only for these three? (a second-order anomaly, unmeasured)
3. Can a controller that re-reads the similarity scale beat a constant temperature when it is not fighting a
   floor? (re-designed, awaiting measurement)
4. What is the drift of the *asymptote*, and does quality survive the hump? (one sweep says spread decays; the
   quality side of that sweep is not measured)
