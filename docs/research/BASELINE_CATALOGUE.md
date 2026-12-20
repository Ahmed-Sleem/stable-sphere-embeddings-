# BASELINE CATALOGUE — menu for the owner to choose from

This file is a **menu, not a decision**. The order of work is: info collection (this) → fixed tests →
the plain/random baselines → *owner picks from this list* → our own candidates → real-encoder
experiment. Nothing here has been run yet.

Two environment facts constrain every row:

- **Gap A1:** the repo still has **no real sphere text/document encoder**. Local work is a CPU proxy on
  fixed synthetic challenges. Rows marked **CPU-now** can be run and compared tomorrow; rows marked
  **needs-encoder** cannot be honestly run until A1 is closed.
- The proxy's job is *not* to produce headline numbers. It is to reject bad ideas cheaply and to prove the
  test harness is fair. A method that only wins on the proxy has won nothing.

Type legend: **C** = mandatory control (a sanity check, not a method), **B** = baseline/comparator,
**X** = competitor we would have to beat, **D** = diagnostic add-on.

**The bar (owner's rule, 2026-12-19): top-tier Q1 only.** A comparator counts toward the bar only if it
is a main-track write-up at ICLR/NeurIPS/ICML/ACL/EMNLP/CVPR or a Q1 journal (JMLR, TPAMI, TKDE, TMLR).
Preprints may be cited as evidence but cannot be the standard we are judged against. Venue tiers for
every source are tabulated in `SOURCE_LEDGER.md`. Consequence: IEEE Access (S26) is **borderline**
(Scopus Q1, JCR Q2 in places) and is kept because it is the only peer-reviewed work reporting seed
variance for sentence embeddings — but the newest top-tier comparator is **B38**.

---

## Tier 0 — the method baseline + mandatory controls (no arguments, always in every table)

**B00 is a *method* baseline, not only a control** (owner's decision, 2026-12-19): ordinary sphere
embeddings, **no edit and no method**, are the method every candidate has to beat, and they sit in the
method table at their measured rank — rank 1 when they win.

| ID | Name | Type | What it proves | CPU-now | Prior-art risk | Notes |
|---|---|---|---|---|---|---|
| **B00** | **Raw sphere — no method, no edit** | **B + C** | the reference: a candidate that does not beat this has no claim; also the fallback the GA is allowed to select | ✅ | none | `code/sphere_stability_cpu_genetic.py`; currently the best local result on every axis, and the winner of the previous GA holdout |
| B01 | **Same-seed replay (2+ runs, fresh processes)** | C | gives the machine's noise floor; makes "cross-seed" interpretable | ✅ | none | our replay showed metrics stable ~1e-15, hashes not portable across builds |
| B02 | **Collapsed embedding** (all points equal / rank 1) | C | catches a metric that rewards collapse (PIP 0, ρ 1, J 1) | ✅ | none | already in the protocol; must be printed in every table |
| B03 | **Global rotation of the raw sphere** | C | proves the pipeline ignores an *allowed* movement | ✅ | none | if this changes any headline number, the metric is wrong |
| B04 | **Random landmark subset (m fixed)** | C | the "did you just sub-sample?" control | ✅ | none | already implemented |
| B05 | **Central landmark subset (nearest to mean)** | C | the "did you just pick hubs?" control | ✅ | S20 hubness | already implemented |
| B06 | **Noise-dose sweep** (ε-scaled perturbation of the raw sphere) | C | calibrates what a *given* PIP change means | ✅ | none | makes "5% better" meaningful; not yet implemented |

---

## Tier 1 — cheap post-processing baselines (CPU-now)

| ID | Name | Type | What it tests | Prior-art risk | What winning would require |
|---|---|---|---|---|---|
| B10 | **Mean centering only** | B | whether a shared cone component explains the instability | low (classical) | beat raw at ≤1% retrieval loss; interesting only if centering alone moves Jaccard a lot |
| B11 | **Whitening / ZCA + optional rank cut** | X | anisotropy as the source of movement | **HIGH** (S17, S18) | must beat raw *and* B11-as-published settings; we would be re-implementing prior art |
| B12 | **All-but-the-top** (remove top principal directions) | B | same question, cheaper | medium | — |
| B13 | **Spectral power p < 1 then renormalise** | B | the family already ruled unsafe unguarded in earlier rounds | medium | needs a guard (already known) |
| B14 | **Procrustes alignment of seed B onto seed A** | D | removes the rotation freedom we *allow*; quantifies how much movement was pure rotation | low | **diagnostic only** — never a headline (ruled in `MAP.md` §11) |
| B15 | **K-means / k-means++ landmarks** | B | Nyström landmark selection with clustering (S24) | medium | must beat random landmarks by more than B01's floor |

---

## Tier 2 — landmark / low-rank family (CPU-now)

| ID | Name | Type | What it tests | Prior-art risk | What winning would require |
|---|---|---|---|---|---|
| B20 | **Farthest-point sampling landmarks** | B | space-filling selection | high (S24) | already beaten locally by pivoted Cholesky |
| B21 | **Pivoted Cholesky landmarks** | B | "least explained by the span" selection | **HIGH — and S23 proves it ≡ greedy FPS in the RKHS** | it is the current local winner; cannot be presented as a new method |
| B22 | **Nyström reconstruction from m landmarks** | B | does the landmark *map* survive the subset better than the raw map | high (classical Nyström) | the natural "low-rank stabiliser" comparator |
| B23 | **CV-based number of landmarks** | B | whether adaptive m beats fixed m | medium | earlier rounds: CV always picked m = max, so this is a known weak spot |
| B24 | **Anchor-net / leverage-score sampling** | B | statistically better-than-FPS selection (S24) | high | expensive; only worth it if it beats pivoting at equal m |

---

## Tier 3 — training-time comparators (**needs-encoder**; these are the cutting edge we must respect)

| ID | Name | Type | What it tests | Prior-art risk | What winning would require |
|---|---|---|---|---|---|
| B30 | **Rank-reduction regulariser (Jung et al. 2024, S26)** | **X** | the published "stabilise sentence embeddings" method; reports avg STS 80.90→84.19 and seed std 1.40→0.33 | **HIGHEST — direct competitor** | our method must match its gain at equal budget *and* additionally show geometry stability, which it does not report |
| B31 | **Relational distillation to a frozen reference (RKD-style, S11)** | X | whether matching pairwise/angular relations to a teacher pins the geometry | high | needs a teacher; must show it is not just copying the teacher's errors |
| B32 | **VICReg-style variance+covariance terms (S12)** | X | explicit spectrum/rank stabilisation during training | high | must beat B30, not just raw |
| B33 | **Barlow-Twins-style redundancy reduction (S13)** | X | same family, different objective | high | idem |
| B34 | **EMA / checkpoint averaging (teacher = own average)** | B | whether the instability is late-training noise | medium | cheap, honest, and often effective — should be in the slate as the "boring" competitor |
| B35 | **Determinism-hardened training** (`use_deterministic_algorithms`, `cudnn.benchmark=False`, `CUBLAS_WORKSPACE_CONFIG`, worker seeds) | B | how much of the drift is *kernel order* rather than the seed | low (engineering, S08) | if this alone closes most of the gap, the write-up's claim changes shape — measure it **first** |
| B36 | **Freeze-everything-but-last-layer / shorter schedule** | B | is the instability just "training is long" | low | must not be a hidden reduction in capacity |
| B37 | **SimCSE-family encoder as the base (S15)** | B | the realistic backbone for the real stage | low | this is the *model*, not a comparator; defines the arms |
| **B38** | **REZE — eigenspace representation regularisation (S35, ACL 2026 Long)** ★ **owner's pick: the most recent top-tier Q1 comparator** | **X** | decomposes anchor–positive relations in an eigenspace, measures task-wise dispersion per eigencomponent, applies adaptive soft shrinkage; claims to stay stable where pre-finetuning variants collapse | **HIGHEST — newest peer-reviewed method of this exact type** | must match or beat it at equal budget *and* additionally report cross-seed geometry (which it does not). Without this row the method write-up has no 2026 baseline. Needs-encoder. |
| B39 | **Per-dimension standardisation (z-score) (S32, EMNLP 2021)** | B | whether 1–5 rogue dimensions are driving the measured movement | medium (published, but usually cited as a fix, not a stability method) | cheap; if standardisation alone closes most of the cross-seed gap, the phenomenon is a measurement artefact and the write-up changes shape. CPU-now (metric code only). |

---

## Tier 3c — the three adopted measurement protocols (owner's decision, 2026-12-19)

These are adopted as **instrument donors**: their measurement designs are merged into our tests rather
than re-run as separate papers. They are not baselines to beat — they are the rulers.

| ID | Adopted from | Instrument we take | Where it lands |
|---|---|---|---|
| **P1** | Word embeddings, NAACL 2018 (S02) | nearest-neighbour **overlap** statistic, with **k swept** instead of fixed; per-item stability treated as a distribution | J@5/10/20/50 + per-anchor overlap histogram |
| **P2** | Node embeddings, 2021 (S03) | **aligned cosine** (diagnostic), **k-NN Jaccard at k = 20**, **second-order cosine**, **stable core** | J@20 in the primary table; second-order cosine as a secondary metric; stable-core analogue = share of anchors whose top-k set is identical across runs |
| **P3** | KG embeddings, 2026 (S05) | **source isolation** (one stochastic source varied at a time) + **Space-Overlap@K** | arm C plus a per-source breakdown (init, order, negatives, dropout, kernel); Space-Overlap@10 |
| **P4** | our addition | PIP + Gram-ρ + **standardised variant** + **`R = S/W`** | the headline numbers |

Rule: a metric may be added, never silently dropped.

## Tier 4 — retrieval-side / measurement add-ons (CPU-now for the metric code; needs-encoder for real numbers)

| ID | Name | Type | What it tests | Prior-art risk |
|---|---|---|---|---|
| B40 | **CSLS / mutual-proximity re-scoring (S21, U)** | D | whether the movement is a hubness artefact | medium |
| B41 | **Hubness skew `S_Nk`** | D | guardrail against cone-shrinking "stability" | low (S20) |
| B42 | **Alignment / uniformity (S14)** | D | cheap sphere-health pair next to retrieval | low |
| B43 | **CKA / RV2 (S09, S10)** | D | second opinion on "same geometry" | low |
| B44 | **Shesha split-half stability (S25)** | D | basis-dependent internal stability; **not** cross-run stability | **RISK of being misread** — see `LITERATURE_REVIEW.md` §4 |
| B45 | **BM25 floor on SciFact/NFCorpus (S27)** | D | retrieval sanity floor for the real stage | none |
| B46 | **Permutation alignment of two runs' models (Git Re-Basin, S31)** | D | proves that hidden-unit permutation contributes **nothing** to our Gram metric; a one-off sanity check that the measured dispersion is not the known seed symmetry | low (S31) | needs-encoder; run once, report as a paragraph, not a table row |

---

## My recommendation (owner may override)

**Slate L (lean, ~1 day of work, all CPU-now):** B00, B01, B02, B03, B04, B05, B06 + B10, B11, B14 + B20, B21, B22.
That gives: the reference, the noise floor, the collapse trap, the rotation check, the two sub-sampling
controls, the meaning of a PIP unit, three cheap post-processing comparators, and the landmark family
that already produced the local winner.

**Slate F (full, after A1 is closed):** Slate L **+** **B38 (REZE, ACL 2026)** + B30 (the other
peer-reviewed competitor), B31–B33 (only the ones that can be run at equal budget), B34, B35, B36,
B39, B40–B43, B45, and B46 once as a sanity check.

Why B30 and B35 are non-negotiable in any real-encoder write-up:
- **B30** is the only peer-reviewed work we found that claims seed-variance reduction for sentence
  embeddings. Ignoring it invites "this was done in 2024".
- **B35** decides the shape of the write-up. If determinism-hardening removes most of the drift, the
  honest claim is an *engineering/measurement* contribution (S07/S08 territory), not a new method.

## Decisions already taken by the owner (2026-12-19)

- **Raw sphere is a method baseline.** Ordinary sphere embeddings with no edit and no method occupy a row
  in the method table, not only a control row.
- **The three studies are adopted.** Word (NAACL 2018), node (2021) and KG (2026) are folded into our
  measurement suite as P1–P3; they are rulers, not competitors.
- **Two tests, always both**: geometry (Test 1) and usefulness/accuracy (Test 2). `PROTOCOL.md` §4.
- **Q1 only.** Comparators must be top-tier; preprints are evidence, not the bar. → **B38 (REZE, ACL
  2026 Long)** added as the most recent top-tier comparator.
- **Method write-up** is the target shape, so the table must contain the published stability mechanisms
  (B30, B38, B31–B33) at equal budget, not just the cheap controls.
- **The method must be new and must beat the state of the art**, not merely beat "raw". "Raw" (B00)
  stays as the reference row only.

## Questions this menu still needs the owner to answer

1. Which slate — **L**, **F**, or a custom subset (name the IDs)?
2. Is **B30** in? (It forces the write-up to compare against a peer-reviewed competitor, and it needs a
   real encoder.)
3. Is **B44/Shesha** allowed as a diagnostic, given its preprint status and the risk of being read as a
   cross-run stability measure?
4. Do we invest in **B06** (noise-dose calibration)? It is the difference between "5% better" being
   meaningful and being decoration.
