# M1 / M2 RESULTS — the two tests, frozen and measured

> **Status: M1 ✅ · M2 ✅** (2026-12-19, branch `arena/d4d7125a…`, base `ea08cb7`).
> Receipts: `logs/m1_gate_receipts.log`. Raw log: `logs/m1_two_tests.log`.
> Machine-readable: `results/json/m1_two_tests.json`, `results/csv/m1_*.csv`.
> **Scope of every number below: synthetic CPU proxy, no encoder (blocker A1).** It measures the
> ruler, not a real sphere model. Encoder values arrive only at the GPU stage (M7).
> Where to read the raw material: this file is the human summary; the CSV/JSON are the record.

---

## 1. What was frozen

`code/m1_two_tests.py` — one file, one run, ~12 s on CPU, no network, no GPU.

| Item | Frozen value |
|---|---|
| N, d_in, d_out, classes | 144 · 20 · 12 · 4 |
| data seed | 31 |
| neighbour ranks k | 5, 10, 20, 50 |
| **search seeds (arm A)** | **100–107** (28 pairs) |
| **holdout seeds** | **900–907 — reserved, never used in this block** |
| replay seed × reps (arm B, exact floor) | 100 × 5 (10 pairs) |
| arm C (path floor) | fp64 vs fp32 vs fp32-chunked, same seed (3 pairs) |
| landmark m | 6 (must stay `< d_out`; else the selector is the identity) |
| instability dial | `eps = 0.25`, per-seed weight noise `= 0.2·eps`, dropout `= eps` |
| bootstrap | 2000 reps, seed 7 |
| families | `G1_mixture` (8 clusters) · `G2_lowrank` (3-D class latent in 12-D) · `G3_drift_outliers` |

Two randomness sources are dialled by the same `eps` on purpose: seed-dependent **weights** and
seed-dependent **dropout**. A world is only "null" if *both* scale to zero together — the first
version of this harness failed exactly there (`eps = 0` still produced PIP 0.35).

---

## 2. Test 1 — is the geometry the same across seeds?

`eps = 0.25`, arm A, mean over 28 seed pairs.

| family | PIP ↓ | Gram-ρ ↑ | Jaccard@10 ↓ | overlap@10 ↑ | standardised PIP | standardised ρ | verdict |
|---|---|---|---|---|---|---|---|
| G1_mixture | 0.4845 | 0.8757 | 0.4570 | 0.6131 | **0.5946** | 0.8516 | unstable |
| G2_lowrank | 0.1519 | 0.9164 | 0.2502 | 0.3808 | **0.4630** | 0.8224 | unstable in neighbours, small in Gram |
| G3_drift_outliers | 0.5299 | 0.8669 | 0.4530 | 0.6073 | **0.6215** | 0.8411 | unstable |

**Finding 1 — the two rulers disagree, and that is the point.** G2 has the *lowest* PIP (0.152) and the
*worst* neighbour agreement (overlap@10 0.38). A Gram can stay nearly fixed while the top-10 sets move,
because PIP averages the whole matrix while the neighbour list is decided by a few near-ties. Reporting
only ρ or only PIP would have hidden one of the two behaviours. Both stay in the table.

**Finding 2 — standardisation does not rescue stability here; it hurts.** Z-scoring the columns before
re-normalising raises PIP in all three families, and triples it in G2 (0.152 → 0.463). The usual
Timkey-style argument is that a few rogue dimensions dominate cosine, so equalising them helps. In these
worlds the variance is not concentrated in a handful of junk directions, so equalising columns just
redistributes noise into every coordinate. **Consequence for M4:** "standardise the dims" is not a
free win and cannot be assumed as a component; if a candidate uses it, the ablation must show it paying
for itself.

---

## 3. Test 2 — is the representation still any good?

Arm A, mean ± sd over 8 seeds. `fidelity` = relative Frobenius **distance** to the clean reference Gram (↓ lower is better; 0 = identical).

| family | class-NN purity ↑ | fidelity ↓ | effective rank | hub-skew@10 |
|---|---|---|---|---|
| G1_mixture | 0.9302 ± 0.0207 | 0.6460 | 7.41 | 0.63 |
| G2_lowrank | 0.8324 ± 0.0139 | 0.1874 | 3.27 | 0.79 |
| G3_drift_outliers | 0.8682 ± 0.0293 | 0.6823 | 7.92 | 0.62 |

Chance class-NN is 0.25. All three worlds keep usable class structure — which is what makes them
worth de-noising at all: instability here is not collapse, and a method has something to protect.

---

## 4. `R = D / F` — the first honest measurement

`D` = spread **across** seeds (arm A). `F` = spread **inside** one seed (arms B and C).
`R ≈ 1` means "no phenomenon"; the statistic is null-valued by construction.

### 4.1 The floor itself

| arm | what it is | PIP |
|---|---|---|
| `W_exact` | re-run, same seed, same code, same machine | **0.0 exactly** (bit-identical) |
| `W_across_paths` | same seed, fp64 vs fp32 vs fp32-chunked | 8.6e-8 · 3.3e-8 · 9.5e-8 |

So on this machine the only non-zero floor is numerical. **`R` against `W_exact` is undefined, and the
record says "undefined" — not 0, not ∞.** Against `W_across_paths`:

| family | D (PIP) | F (PIP) | R | log10 R |
|---|---|---|---|---|
| G1_mixture | 0.4845 | 8.64e-8 | 5.61e6 | 6.75 |
| G2_lowrank | 0.1519 | 3.30e-8 | 4.60e6 | 6.66 |
| G3_drift_outliers | 0.5299 | 9.46e-8 | 5.60e6 | 6.75 |

**How this must be quoted (binding on every later table):** the honest sentence is *"across-seed spread
is orders of magnitude above every floor this machine can produce."* It is **not** *"R = 5.6 million."*
The magnitude is an artefact of a 1e-8 floor. `R` only becomes a number with meaning where the floor is
physical — GPU nondeterminism, real training. Every future table prints `R` **with its floor in the same
row**, or it does not print `R`.

### 4.2 Why the neighbour metrics show no floor

For ρ, overlap and Jaccard the floor is **exactly zero in gap terms**: fp32/fp64 differences of ~1e-8
reorder no neighbour, so every top-k set is identical within a seed. Those metrics therefore cannot
resolve the floor at all — they saturate. Only PIP has headroom on this proxy. Recorded in the CSV as
`R undefined`, not as `R = 0.88` (a similarity score divided by its floor prints a number below 1, which
reads as "no phenomenon" — the exact error this project exists to avoid).

### 4.3 Calibration — does Test 1 answer correctly when the phenomenon is off?

| eps | G1 S | G2 S | G3 S | R (G1) |
|---|---|---|---|---|
| **0.00** | **0.000** | **0.000** | **0.000** | **0** ← correctly "no phenomenon" |
| 0.01 | 0.0215 | 0.0063 | 0.0237 | 2.5e5 |
| 0.05 | 0.1068 | 0.0314 | 0.1178 | 1.2e6 |
| 0.25 | 0.4845 | 0.1519 | 0.5299 | 5.6e6 |

Monotone in the dial, and exactly zero at zero. **This is the property that makes the test usable as a
target**: a mechanism that removes instability must move `D` toward this zero row, and a mechanism that
does nothing cannot fake it by re-labelling.

---

## 5. Plain baselines — does any simple selector already do the job?

Same `eps`, same seeds, same metrics. Landmark family: project onto the span of m = 6 anchors, re-normalise.

| family | method | PIP ↓ | ρ ↑ | J@10 ↓ | overlap@10 ↑ | class-NN ↑ | fidelity ↓ | eff. rank |
|---|---|---|---|---|---|---|---|---|
| G1 | **B00 raw sphere** | **0.485** | **0.876** | **0.457** | **0.613** | **0.930** | 0.646 | **7.41** |
| G1 | B04 random landmarks | 0.637 | 0.844 | 0.387 | 0.540 | 0.906 | 0.788 | 4.69 |
| G1 | B05 central landmarks | 0.771 | 0.780 | 0.323 | 0.468 | 0.868 | 0.846 | 4.82 |
| G2 | **B00 raw sphere** | **0.152** | 0.916 | 0.250 | 0.381 | **0.832** | **0.187** | **3.27** |
| G2 | B04 random landmarks | 0.1536 | **0.921** | **0.275** | **0.410** | 0.831 | 0.192 | 2.29 |
| G2 | B05 central landmarks | 0.190 | 0.856 | 0.192 | 0.306 | 0.800 | 0.298 | 2.35 |
| G3 | **B00 raw sphere** | **0.530** | **0.867** | **0.453** | **0.607** | **0.868** | 0.682 | **7.92** |
| G3 | B04 random landmarks | 0.719 | 0.830 | 0.374 | 0.524 | 0.836 | 0.879 | 4.87 |
| G3 | B05 central landmarks | 0.856 | 0.762 | 0.303 | 0.445 | 0.800 | 0.907 | 5.01 |

**Raw wins on 2 of 3 families on every axis.** The one exception is honest and instructive:

- **G2 near-tie.** Random landmarks ties raw on PIP (0.1536 vs 0.1519, i.e. raw is *not* better) and even
  edges ahead on ρ and overlap — but it takes effective rank from 3.27 to 2.29 and its fidelity
  distance worsens from 0.187 to 0.192 (further from the clean reference). It buys ~0 neighbour
  stability by throwing away a third of the subspace. This is precisely
  the collapse trap the eligibility guardrail exists for: **rank must be reported next to every
  stability win**, and a "win" that costs rank is not a win.

**What this establishes for M3–M5:** the bar is real. A candidate must beat raw's `D`, not merely move
it. The landmark/post-processing family is already known-dead (`PRIOR_EVIDENCE.md` §1); this table is the
clean record of *why*, on the metrics the protocol now fixes.

---

## 6. Gate status

| gate | requirement | observed | status |
|---|---|---|---|
| M1 | archived proxy reproduces to ≤1e-12 | PIP 1.6215926835684429 · ρ 0.2894328536836247 · J@10 0.1709821428571429 — exact match, 0 delta | ✅ |
| M1 | collapse flagged ineligible | eff. rank 1.0000000000 · class-NN 0.25 · `eligible = false` | ✅ |
| M1 | controls cannot win | duplicate PIP 0 · rotation ≤ 4.3e-16 · noise dose monotone | ✅ |
| M1 | `R` printed, standardised variant printed | both, with floors in the same rows | ✅ |
| M2 | one table, one receipt, reproducible | `results/csv/*` + `logs/m1_gate_receipts.log`; two separate processes give byte-identical JSON | ✅ |
| M2 | first honest `R` written down incl. floor | `W_exact` = 0 → undefined; `W_paths` ≈ 1e-8 → R ≈ 5e6 | ✅ |

---

## 7. What is now closed, what is still open

**Closed:** the tests exist in code, they are deterministic, they are calibrated
against a null world, they reject collapse, and the plain baselines are measured and saved to files. No
later block needs to re-run anything to recover a number.

**Still open (unchanged by this block):**

- **A1** — there is still no real sphere encoder in the repo. Every number here is a proxy.
- **A2** — the phenomenon is still unverified for a real encoder.
- **Encoder stage** — retrieval slot (nDCG@10, Recall@100, MRR) is stubbed and empty by design.
- **M3** — comparators (B38 REZE first) are not yet implemented as runnable specs.

**Bugs found and fixed while freezing the harness** (kept because they are the kind that silently
produces a fake result): a label-independent latent made the low-rank world unlearnable (class-NN 0.24);
`m ≥ d_out` made every landmark baseline the identity; an arm that repeated one code path gave `W = 0`
and an infinite `R`; a JSON file was being passed off as a "log"; a seed-bound noise term did not scale
with `eps`, so the null world was not null; an agreement score divided by its floor printed a
below-1 ratio; and a constant Gram left `spearmanr` undefined (now `NaN` + `rho_degenerate` flag).

---

## 8. Reproduce

```bash
python3 code/m1_two_tests.py                      # ~12 s, writes logs + results/
bash code/run_local.sh landmark_15_method_screen  # ~4 s,  the archived regression anchor
```

Read the milestone line first (`docs/design/MILESTONES.md`), then this file, then the CSVs.
