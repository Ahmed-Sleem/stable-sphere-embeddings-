# RESULTS MAP — every result in the repository, where it lives, and what it claims

One page to answer three questions about any number we might quote: **where is it**, **what did it measure**, and
**may it go in the paper**. Claim-by-claim evidence with IDs is in `docs/FINDINGS.md`; this file is the index of the
*results*, not of the sentences.

Status column:
- **PAPER** — quoted in `paper/PAPER.md` today.
- **SUPPORT** — real, measured, used to build or defend a paper claim, not quoted directly.
- **RETIRED** — measured but superseded, void, or wrong; must not be quoted.

---

## 0. The ruler (everything is scored on these, so they come first)

| # | Result | Where | Claims | Status |
|---|---|---|---|---|
| 0.1 | Replay floor **W = 1.5 × 10⁻⁶** | `docs/records/REPLAY_AUDIT.md` | Same seed + same data reproduces the geometry; seed spread is 10⁵× that, so cross-seed disagreement is real, not numerical noise. Also the rule: report **R = S/W**, never S alone | PAPER §2 |
| 0.2 | **PIP** definition (mean ‖G_i − G_j‖ / ‖G_ref‖ over run pairs) and the matched-drift protocol | `docs/METHOD.md`; `spex/metrics.py`; `docs/FINDINGS.md` §E | The protocol *is* a contribution: PIP is confounded with drift (r = +0.92), so every comparison is at matched drift | PAPER §2, §3 |
| 0.3 | Quality side always reported: class-NN, nDCG@10, Recall@100, effective rank | `spex/metrics.py`; every CSV below | A stability number without a quality number is not allowed anywhere in this repo | PAPER §2 |

---

## 1. CPU text campaign (TF-IDF→SVD 384, agnews / reuters / trec, seeds 11–16)

The instrument: `probes/realtext_lab.py` + `probes/rt_engine.py`.

| # | Result | Files | Claims | Status |
|---|---|---|---|---|
| 1.1 | Genetic search, 10 cycles | `results/raw/rt_hunt.json`, `rt_hunt_v1.json`, `rt_hunt_v2.json`; `docs/records/RT_HUNT_RESULTS.md` | The search's winner was disqualified by the confound test — the search was fitting drift, not stability. Recorded as a measurement lesson | SUPPORT |
| 1.2 | Search campaign + the drift-only "law" | `results/raw/rt_campaign.json`; `docs/records/RT_CAMPAIGN_RESULTS.md` | An early claim: PIP = f(drift) and nothing else (slope +0.53). **Superseded by 1.3** | RETIRED |
| 1.3 | The two-coordinate surface | `results/raw/rt_confound.json` → `results/tables/rt_confound.csv` (16 rows) | **log₁₀PIP = 1.593 + 0.407·log₁₀drift + 1.549·log₁₀gram_std, R² = 0.955** over 13 no-anneal configs | PAPER §4 (support) |
| 1.4 | The hump | `results/raw/rt_isocompute.json` → `results/tables/rt_isocompute.csv` (21 rows) | Disagreement peaks mid-training, then falls: PIP .195 → **.357** → .276 → .181 → .104 → .077 → .057 as budget rises. Kills a linear drift law | SUPPORT |
| 1.5 | Where the randomness comes from | `results/raw/rt_sources.json` → `results/tables/rt_sources.csv` (15 rows); `docs/records/RT_SOURCES_RESULTS.md` §4 | **Batch order owns 33.2 %** of base spread, **dropout 102.4 %** (none); fixing both → PIP exactly 0 | SUPPORT |
| 1.6 | Two-component recipe | `rt_sources.json` → `rt_sources.csv`; `RT_SOURCES_RESULTS.md` §5 | Order + soft→sharp anneal vs base: **search PIP .0291 → −83.9 %**, **holdout .0226 vs .1281 → −82.4 %**, class-NN up (.714 → .740) — *the values reproduced from the stored JSON* | SUPPORT |
| 1.6b | ⚠ the doc's stronger version of 1.6 | `RT_SOURCES_RESULTS.md` §5 table | The table quotes at lr 5e-4: search **.0198 (−89.1 %)** and holdout **.0156 (−87.8 %)**, class-NN .753 / .938. **These exact numbers are not in `rt_sources.json` or `rt_refine.json` as shipped** — every stored row at that lr is ≥ .0555. Either a later, unstored run or a transcription; **re-derive before quoting** (A70) | ⚠ UNVERIFIED |
| 1.7 | Component ablation | `rt_sources.json` | Order alone −66.8 %, anneal alone −63.5 %, together −89.1 % — both pay | SUPPORT |
| 1.8 | Interior optimum in the schedule | `results/raw/rt_anneal.json` → `rt_anneal.csv` (18) | Start ∈ {.05,.30,1,2} → PIP {.127,.085,.091,.148}; end ∈ {.002,.01,.05} → {.081,.085,.094}. "More" is not better | SUPPORT |
| 1.9 | Every catalogue baseline, 120 rows | `results/raw/rt_leaderboard.json` → `rt_leaderboard.csv` (120); `results/raw/rt_frontier.json` → `rt_frontier.csv` (24) | **No catalogue baseline beats a plain fine-tune** (best row = plain, PIP .1809); our own previously published methods lose (.416 / 1.45 / .537 / 1.47) | PAPER §7 (as a negative) |
| 1.10 | Nothing beats the geometry surface | `results/raw/rt_residual.json` → `rt_residual.csv` (22) | Best mechanism leaves the surface by +0.019 dex against a −0.115 dex bar: no lever makes two runs agree *beyond* where they landed | SUPPORT |
| 1.11 | Whitening is a collapse trap | `rt_leaderboard.csv` | PIP 0.0000 with class-NN .247, rank 331 — "wins" the metric by destroying the geometry | SUPPORT |
| 1.12 | Contrast pinning, adaptive controller | `rt_sources.json` §2; `rt_anneal.json` | Controller matches the best ramp (+52.0 % vs +53.2 %) and makes T_init irrelevant; contrast pinning **costs** stability | SUPPORT |
| 1.13 | "Temperature ∝ batch spread" fails | probe, 3 seeds × 2 corpora | κ=2.5 → +3.2 %; κ=4 → −15.7 %; κ=8 → −35.0 % | SUPPORT (negative) |
| 1.14 | Anneal reaches the same geometry in **1.83–1.91×** fewer sample-passes | `rt_isocompute.json` (paired bootstrap) | Compute-efficiency claim, not a "stability" claim | SUPPORT |

**Status of this whole strand:** it is the *derivation* and the *baseline sweep*. It runs on a CPU stand-in encoder, so
nothing here is a headline number on the real encoder; §3 and §4 are.

---

## 2. Encoder / calibration campaign (real sentence-transformer, small)

| # | Result | Files | Claims | Status |
|---|---|---|---|---|
| 2.1 | Calibration: CPU test reproduces the GPU verdict | `results/raw/calib_ladder.json` → `results/tables/calib_ladder.csv` (8); `docs/records/CALIBRATION_RESULTS.md` | The old local test said the opposite of the GPU; the decomposition shows why, and the new test agrees | SUPPORT |
| 2.2 | Encoder campaign, guardrails + pooled + paired bootstrap | `results/raw/kaggle_encoder_all.json`; `kaggle_encoder_ablation_{agnews,20ng,emotion}.json` → `kaggle_encoder_{arms,pooled,ablation,paired_delta,guardrails}.csv`; `docs/records/KAGGLE_ENCODER_RESULTS.md`; `results/kaggle_encoder_run_report.md` | Cross-seed geometry on a real encoder; 11/11 guardrails pass; the frozen genome does not transfer | SUPPORT (superseded by probes A–H) |

---

## 3. Real-encoder probes (Kaggle T4, agnews / 20ng / emotion / bbc-news / yelp)

Harness: `probes/spex_probe.py`. Narrative + protocol: `docs/records/GPU_PROBES.md` (§ numbers cited below).
Tabular dump of the arms: `results/tables/temperature_arms.csv` (59 arms), `results/tables/temperature_table.json`.

| # | Probe | Where | Claims | Status |
|---|---|---|---|---|
| 3.1 | **A–E** | GPU_PROBES §1–§7 | Ordering and Polyak averaging are **dead** at matched drift (−4.5 % / −2.3 %, inside noise); no lever beats drift (r = +0.955) | PAPER §7 |
| 3.2 | **F** | GPU_PROBES §8–§11 | **No quality cliff**; quality falls smoothly with drift; at matched drift **temperature is the trade-off knob** (soft: −67 % PIP for −0.012 quality; sharp: +0.040 quality for +12 % PIP); **PIP = 1.29·drift^0.45** (R² 0.994); drift is not a sufficient statistic | PAPER §3, §4 |
| 3.3 | **G** | GPU_PROBES §12–§13 | The frontier measured continuously, T = 0.005 → 0.30: quality **.741 → .618 → .714**, PIP **.443 → .100 → .080**; T = 0.05 dominated at both ends; the **matched pair** (5.6× less spread for −0.027 class-NN); **T ≈ 0.1 anomaly** | PAPER §4 |
| 3.4 | **H** | GPU_PROBES §14; `results/tables/headline_replication.csv` (12) | The stabiliser claim replicates **3 corpora**: −76.1 % / −84.4 % / −83.9 % PIP with Δclass-NN +0.005 / +0.006 / +0.029 | PAPER §4 |
| 3.5 | **J / adaptive controller** | GPU_PROBES §17 | The adaptive controller fails on a real encoder (collapse to the floor) | PAPER §7 |
| 3.6 | **K / I** | GPU_PROBES §13.1, §17 | Adaptive-temperature twins on yelp (`results/tables/yelp_adaptive_twins.csv`): it is a **temperature selector, not a stabiliser** (−1.4 % spread when it holds T) | SUPPORT |
| 3.7 | **L (bbc-news)** | GPU_PROBES §18; `results/tables/probe_L_bbc.csv` (8) | **Temperature's quality effect has no universal sign** (bbc: quality *rises* with T). Falsifies `PIP·√neff` (CV 49 %). The frozen-encoder rule locates the spread floor (T* = 0.288 → PIP .0778 vs floor .0729) but cannot choose a temperature | PAPER §4, §7 |

---

## 4. The method strand (what we propose)

| # | Version | Where | Claims | Status |
|---|---|---|---|---|
| 4.1 | v1 anneal + fixed order | `docs/records/METHOD_V2_DESIGN.md`; `rt_sources.json` | Two-component recipe (CPU) — the ancestor | RETIRED (encoder run killed it) |
| 4.2 | v2 `neff`-targeted controller | `docs/records/METHOD_V2_DESIGN.md`; probe J | Three pre-registered claims, all three died | RETIRED |
| 4.3 | v3 frozen-encoder rule (T* = ρ·T_unif) | `docs/records/METHOD_V3.md`; probe L | Locates the spread floor to 6 %, but cannot choose a temperature — the floor is not the answer | RETIRED |
| 4.4 | **v4 selector** | `docs/records/METHOD_V4_SELECTOR.md`; `spex/select.py`; `probes/select_bench.py`; `spex/harmony.py` | Alternates a **free** price model (`neff` from frozen sims, no training) with **measured** arms; jumps to where marginal prices equal, always measuring both band ends. **Tier 1: agnews pick T = 1.0 = the widened ladder's argmax, regret 0.000, 5–7 arms vs a 9-arm × 3-seed ladder** | **PAPER §6** |
| 4.5 | Bench, tiers 2–4 | `probes/select_bench.py`; pinned by `tests/test_spex.py` | 400 synthetic curves: median regret 0.0000, **98 % within 0.02**, median 5 arms; noise tier (σ = 0.01): geomean 0.9943, **99 % within 0.05**; β 0.20–0.55 and h 0.5/0.7 all return the argmax | PAPER §6.5 |
| 4.6 | End-arm ablation | `select_bench` tier 2 | Dropping the two end arms: 98 % → **16 %** within 2 % regret. The ends are load-bearing | PAPER §6.3 |
| 4.7 | The law, audited | `select_bench` tier 7; `docs/FINDINGS.md` F32 | `PIP ∝ neff^−β` holds in form; **β ∈ [0.36, 0.64]** (agnews 0.36 R² 0.99 unverified neff; 20ng **0.64** R² 0.99 verified); bbc cannot pin an exponent (neff 27.6–30.8); bbc 0.41 **withdrawn** | PAPER §5.3 |

---

## 5. Live runs of the selector (the only real-encoder method tests)

| # | Run | Files | Claims | Status |
|---|---|---|---|---|
| 5.1 | **Probe M**, 20ng | `results/raw/probe_M_20ng.json` → `probe_M_20ng.csv` (10 rows) | **Passes.** 5 arms at one seed + 5 lr solves (**15 runs**) vs a **31-run** ladder; pick **T = 2.0, `edge="soft"`** = the ladder's argmax at λ 0.2/0.5/1.0/2.0, ratio 1.00×, regret 0.000 | **PAPER §6.5** |
| 5.2 | **Probe N**, agnews (3 attempts) | `results/raw/probe_N_agnews.json` → `probe_N_agnews.csv` (11 rows) | Run 1 void (corrupted reference row). Run 2 pick T = 0.005, would have been FAIL (regret +0.881) against a reference that **stopped at 0.3**. Run 3 invalid (stale imported package). Reproducibility: arms identical to 4 dp. Side-result: the T ≈ 0.1 dip replicates (0.0841 → **0.5995** vs ladder 0.1 → **0.596**) | **PAPER §6.5 caveat** — reported as void, not as a verdict |
| 5.3 | **Probe G2**, agnews | `results/raw/probe_G2_agnews.json` → `probe_G2_agnews.csv` (3 rows) | The three rows the ladder lacked: T = 0.5 / 0.8 / 1.0 → class-NN **0.729 / 0.750 / 0.756**, PIP .140 / .132 / .131, drift 0.1018 / 0.1027 / 0.1025. **The widened ladder's argmax is T = 1.0, the soft edge, at every rate** — so agnews has **no interior optimum**, and "argmax 0.3" was the boundary of a truncated grid | **PAPER §6.5 + §4** |
| 5.4 | One-seed cost assumption | `probe_N_agnews.json` part 4 | 0.7405 at one seed vs **0.7409** at three: error **−0.0004**, inside the bench's 0.01. Paying one seed per arm is sound | SUPPORT |

---

## 6. The claims the paper makes, and the exact result behind each

| # | Claim | Section | Result |
|---|---|---|---|
| P1 | At matched drift, temperature is the knob that trades spread against quality, and the trade is measurable in one corpus | §3, §4 | 3.2, 3.3, 3.4 |
| P2 | There is no quality cliff; quality falls smoothly with drift and can even rise (bbc) | §3, §4 | 3.2, 3.7 |
| P3 | The spread axis can be **priced before training** from the frozen encoder (neff / hinge), not fitted | §5 | 4.4, 4.7 |
| P4 | The price is a power law in `neff` whose exponent is **corpus-dependent (0.36–0.64)** — quoted as a range | §5.3 | 4.7 |
| P5 | Given a stated exchange rate λ, a selector alternating that free model with measured arms lands on the measured argmax in **5–7 runs** vs 27–31 for the ladder | §6, §6.5 | 4.4, 4.5, 5.1 |
| P6 | The selector transfers to a corpus outside every fit (20ng), at regret 0.000 | §6.5 | 5.1 |
| P7 | What does **not** work is reported: annealing dominates nothing, ordering/Polyak/EMA are inside noise, the adaptive controller collapses, `PIP·√neff` is falsified | §7 | 3.1, 3.5, 4.7 |
| P8 | The interiors of the method were tested and reported honestly: the interior regime could not be exercised live because neither corpus has an interior optimum | §6.5, §8 | 5.2, 5.3 |

---

## 7. What is retired, void, or wrong (do not quote)

| Item | Why |
|---|---|
| `rt_campaign` drift-only law (slope +0.53) | The relation is a hump plus a contrast coordinate (1.3, 1.4) |
| "Ordering reduces spread by 89 %" on the real encoder | True on CPU; on MiniLM it is inside noise at matched drift (3.1) |
| The CPU recipe's **−89.1 % / −87.8 %** figures as written | Only −83.9 % / −82.4 % reproduce from the stored JSON (1.6b, A70) |
| Annealing as a recommendation | Dominated by a constant soft temperature on 2/3 corpora (3.3, 3.4) |
| Adaptive-temperature controller (v2) | All three pre-registered claims died (4.2) |
| Frozen rule T* = ρ·T_unif (v3) | Locates the floor, cannot choose a temperature (4.3) |
| `PIP ∝ 1/√neff`, `PIP·√neff` constant | Falsified (CV 49 %) (3.7) |
| bbc-news β = 0.41, and "the law's constants" | Provenance audit: unverifiable (4.7) |
| Probe N runs 1–3 as a verdict | Two void, one invalid; the corpus has no interior optimum (5.2, 5.3) |
| "agnews ladder argmax is 0.3", "pick 0.288" | The grid was truncated and mis-keyed; fixed in the bench and the probe (5.3, 4.4) |

---

## 8. Gaps before submission

1. **One live transfer test** (5.1). A second corpus with a matched, widened, 3-seed ladder would make P6 plural.
2. **`neff` provenance** for the agnews ladder is unverified (A66), which is why P4 is a range and not a constant.
3. **Interior regime** never exercised live (P8 says so; it is a limit, not a claim).
4. **`PIP ∝ drift^0.45`** was fitted on 7 arms of one corpus; quoted as a description, not a law.
