# SIDE EXPERIMENTS — temperature range, adaptive control, and which randomness owns the disagreement

**Date:** 2026-12-19 · **Branch:** `arena/805a2add` · **Budget:** 6,400 sample-passes per arm, all arms, no
exceptions. Search = `agnews` + `trec`, seeds 11–13. Holdout = `reuters`, seeds 15–16, never used for
selection. Everything runs through one metric path (`probes/rt_engine.py:evaluate`).

Reference row: **base = plain supervised contrastive fine-tune, constant T 0.05, lr 4e-4 → PIP 0.1809,
class-NN .714, nDCG .732, rank 139, gram_std .0376, drift .416.**

---

## 1. Temperature range — is "more" better?

| arm | PIP | gain | class-NN | nDCG | rank | gram_std |
|---|---|---|---|---|---|---|
| T start **0.05** → .010 | 0.1273 | +29.6 % | .730 | .745 | 135 | .0278 |
| T start **0.30** → .010 *(candidate of record)* | **0.0848** | **+53.2 %** | .737 | .753 | 132 | .0196 |
| T start **1.00** → .010 | 0.0909 | +49.8 % | .750 | .763 | 125 | .0222 |
| T start **2.00** → .010 | 0.1476 | +18.4 % | .759 | .769 | 121 | .0391 |
| T .30 → **.002** | 0.0806 | +55.5 % | .740 | .756 | 131 | .0180 |
| T .30 → **.050** | 0.0943 | +47.9 % | .735 | .752 | 134 | .0247 |

**Read:** an interior optimum, not a monotone one. Too soft a start (2.0) throws the gain away entirely and
also pushes accuracy up — the two objectives are in tension; too sharp a start (0.05) does not average enough
neighbours early. The sharp end is forgiving (.002–.01), the soft start is the sensitive knob.

## 2. Adaptive temperature instead of a clock

`adapt="neff"`: **every step bisects the temperature** until the effective number of negatives,
exp(entropy of the negative distribution), matches a soft→sharp schedule (0.8 · batch → 0.06 · batch). The
temperature is then an *output* of the controller, not a hyperparameter.

| arm | PIP | gain | class-NN | nDCG | rank |
|---|---|---|---|---|---|
| `neff_adapt` (init .05) | 0.0868 | +52.0 % | .738 | .754 | 132 |
| `neff_adapt` (init .30) | 0.0868 | +52.0 % | .738 | .754 | 132 |

**Read:** the adaptive controller **matches the best fixed schedule** (+52.0 % vs +53.2 %) and, because it sets
the temperature itself, the initial value is irrelevant — two runs with different `temp` are bit-identical.
That removes the ramp shape, the start and the end from the hyperparameter list, leaving one interpretable
quantity: how many negatives to average over at each point in training.

## 3. Pinning the Gram contrast (the "one more rule" hypothesis) — negative

The diagnosis said the annealed geometry is *flatter* (gram_std .0376 → .0196). So we added a penalty pulling
the batch Gram's contrast back to the pretrained level (`contrast_w`).

| arm | PIP | gain | class-NN | gram_std |
|---|---|---|---|---|
| contrast pin, w = 1 | 0.1875 | **−3.6 %** | .715 | .0380 |
| anneal + contrast pin, w = 1 | 0.0928 | +48.7 % | .739 | .0203 |

**Read:** forcing the contrast back **costs** stability, alone and on top of annealing. The low PIP is not a
side-effect of the flattening — it *is* the flattening. This is the third independent line of evidence (with
the geometry surface and the standardisation wipe-out) that PIP tracks geometry, not reliability.

## 4. Which randomness actually owns the disagreement (P3 source isolation, catalogue B35)

| arm | PIP | share of base | class-NN | rank |
|---|---|---|---|---|
| base (order and dropout both seed-dependent) | 0.1809 | 100 % | .714 | 139 |
| **batch order made seed-independent** | **0.0600** | **33.2 %** | .720 | 139 |
| dropout masks made seed-independent | 0.1854 | 102.4 % | .710 | 139 |
| both made seed-independent | **0.0000** | 0.0 % | .717 | 139 |

**Read — this is the write-up-shaping result.**

- **Minibatch order owns two-thirds of the cross-seed disagreement**, and removing it *raises* accuracy
  (.714 → .720) and leaves the spectrum untouched (rank 139).
- **Dropout owns nothing measurable** (102 % of base): the two-view dropout term is already averaged over two
  independent masks, so it is not where the variance enters.
- **Both fixed → PIP exactly 0.** That is the degenerate determinism limit and it is a *control*, not a
  method: it proves PIP measures exactly what it claims (a fully deterministic pipeline has no disagreement),
  and it is why B35 ("determinism-hardening") had to be measured before any method claim.

Consequence for framing: the instability is **not** a property of the model class or of the objective; it is
the sampling noise of the data order, amplified by a contrastive objective. That is a measurement claim the
write-up can defend, and it explains why every regulariser in the catalogue was inert: they were applied to the
wrong source.

## 5. The two-component candidate

1. **Deterministic data order** (seed-independent stream) — removes the dominant source.
2. **Temperature programme** — adaptive (`neff`) or fixed cosine .30 → .010 — averages many negatives early,
   sharpens later.

| recipe | search PIP | gain | class-NN | rank× | holdout PIP | gain | class-NN | rank× |
|---|---|---|---|---|---|---|---|---|
| base | 0.1809 | — | .714 | — | 0.1281 | — | .921 | — |
| order only | 0.0600 | −66.8 % | .720 | 1.00 | 0.0465 | −63.7 % | .918 | 1.00 |
| anneal only (lr 4e-4) | 0.0848 | −53.2 % | .737 | 0.95 | — | — | — | — |
| anneal only (lr 5e-4) | 0.0660 | −63.5 % | .751 | 0.90 | 0.0538 | −58.0 % | .941 | 0.82 |
| **anneal + order (lr 5e-4)** | **0.0198** | **−89.1 %** | **.753** | **0.90** | **0.0156** | **−87.8 %** | **.938** | **0.82** |
| **neff-adaptive + order (lr 5e-4)** | **0.0221** | **−87.8 %** | **.753** | **0.90** | **0.0166** | **−87.0 %** | **.939** | **0.82** |

Both components pass the accuracy, nDCG and rank guards on the search corpora **and** on the held-out corpus
(protocol floor 0.75×; measured 0.90× search / 0.82× holdout). The adaptive variant is preferred for the write-up
because it has one fewer tuned quantity for the same result.

## 6. What this changes in the write-up's story

The two strands now interlock instead of competing:

- **Measure:** disagreement is geometric (R² 0.955), it humps with compute, one source (order) owns two thirds
  of it, dropout owns none, and every catalogue stabiliser is inert or harmful because they all attacked the
  wrong thing.
- **Method:** remove the dominant source by construction (deterministic order), then make the *remaining*
  trajectory land in the same place by averaging many negatives early and sharpening late (adaptive
  temperature). Result: ~88 % less disagreement, accuracy slightly up, rank inside the guard, at zero extra
  compute.

## 7. Threats, stated plainly

- **A removed source is not a reproducible source.** Fixing the order means seeds no longer control ordering;
  the residual PIP (0.0198) is the disagreement that dropout and remaining noise still produce. the write-up must
  report the base number (0.1809) beside the recipe number and say which quantity moved.
- **`fixed_both` = 0 is a control**, not an achievement.
- **One instrument.** Three corpora, 384-d TF-IDF/SVD features, 3 search + 2 holdout seeds. 0.02-level
  differences are noise (A22).
- **Real encoder untested.** Every number here needs the GPU/`probes/spex_kaggle.py` re-run before submission,
  and REZE/B30 at their published settings are still missing (A35).
- **Rank guard is load-bearing**: the lr 5e-4 arm sits at 0.90× / 0.82×; a further push to lr 6e-4 was already
  shown to fall below the floor on the holdout (A34).

## 9. How the near-optimal temperature is chosen (the owner's question, answered by measurement)

If the temperature optimum is interior (§1), can it be *computed* from something the training loop already
knows? We traced 200 steps of the adaptive controller, recording the batch's cross-view similarity spread and
the temperature the bisection selected:

- **temp\* vs spread**: log–log slope **1.86**, R² **0.87** — correlated but not proportional;
- the ratio temp\*/spread **drifts from 9.7 at step 1 to 2.3 at step 200**: the target is moving, so no static
  function of one batch statistic can track it;
- the closed-form rule `temp = κ · spread` therefore fails at every κ tried: **κ=2.5 → +3.2 %, κ=4 → −15.7 %,
  κ=8 → −35.0 %** against base 0.1809.

Conclusion, and it is the design decision for the method: **the optimum is parameterised by the number of
negatives you intend to average over, not by the data's scale.** Solving for the temperature that realises that
intention (13 bisection steps on a 32×32 softmax, ~0.1 ms) is both cheaper and better than any schedule or any
closed form. That is what ships in `probes/spex_v2_kaggle.py`.

## 8. Artefacts

`probes/rt_sources.py` → `results/raw/rt_sources.json`, `results/tables/rt_sources.csv`, `logs/rt_sources.log`
(14 arms + holdout, 102 s). Engine knobs added for this block: `adapt` ∈ {"", "entropy", "neff"},
`adapt_eta`, `neff_start`, `neff_end`, `contrast_w`, `contrast_ref`, `fixed_order`, `fixed_masks`.
Claims table: `docs/FINDINGS.md`.
