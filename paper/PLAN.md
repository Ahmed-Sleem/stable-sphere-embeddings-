# PAPER PLAN — the strongest paper this evidence supports

Status: planning. Inputs: `docs/RESULTS_MAP.md` (every result), `docs/FINDINGS.md` (claim IDs),
`prompts/03_research/PAPER_BUILD_PLAYBOOK.md` (P2 claims, P3 evidence book), `prompts/03_research/BACKGROUND_RESEARCH_PROMPT.md`
(strict Q1 mode). Nothing here is written prose; it is the plan the prose must obey.

---

## 0. The one paragraph we will say

> Contrastive temperature is either **learned** (CLIP, per-sample schemes) or **grid-searched** — both pay for it in
> training runs, and neither can say what a trade of stability for accuracy is *worth*. We measure that trade at
> **matched drift**, show it is an exchange rate rather than a cliff, show the stability side can be **priced before
> any training** from the frozen encoder, and then give a selector that buys the exchange rate a user states using
> **5–7 measured runs instead of 27–31**. It reaches the measured argmax at **regret 0.000** on three corpora offline
> and on one corpus live; five plausible alternatives fail at matched drift, and we report them.

**Title direction:** *Pricing the temperature: buying a stability–accuracy exchange rate with a handful of runs.*

---

## 1. Venue and framing

| Option | Fit | Note |
|---|---|---|
| **NeurIPS / ICLR** (main) | best | method + measurement, negative results welcome, 9 pages |
| **EMNLP** (main) | good | text-embedding audience, our corpora are text classification |
| **TMLR / JMLR** (Q1 journal route) | safe fallback | rolling review; the honest-limits style fits |

Framing rule from the playbook: **the measurement leads, the method follows.** Do not sell "we stabilise embeddings" —
we do not, and the repo says so.

---

## 2. Headline claims — the 5 that carry the paper

Strength levels are from the playbook's ladder (L1 observation … L5 establishes). Every claim names the artefact.

| ID | Claim (scope stated) | Level / max | Artefact |
|---|---|---|---|
| **C1** | At matched drift on four text corpora, the temperature sets a **measurable exchange rate**: the soft arm cuts cross-seed spread by **76–86 %** for **≤ 0.03** class-NN, and the sharp arm buys **+0.03–0.04** class-NN for **+12 %** spread. | **L4** (3+ corpora, 3 seeds, matched, controlled) | `results/tables/headline_replication.csv`; GPU_PROBES §12–14; FINDINGS F8/F18/F24 |
| **C2** | There is **no quality cliff**: quality falls smoothly with drift, and its sign with temperature is **corpus-dependent** (bbc-news rises with T). Any claim of the form "soft costs a little accuracy" is false in general. | **L4** (4 corpora, 3 seeds; bbc is a falsifier) | GPU_PROBES §8–11, §18; `probe_L_bbc.csv`; F7b/F28 |
| **C3** | The stability side is **priced before training** from the frozen encoder: `PIP ∝ neff^−β` holds in form, with **β corpus-dependent in [0.36, 0.64]** (R² 0.99 on both fittable corpora). Quoted as a **range**, not a law. | **L3** (2 fittable corpora, one with unverified `neff` provenance) | `select_bench` tier 7; FINDINGS F32; A66 |
| **C4** | Given a stated exchange rate λ, a selector that alternates the free price model with **measured arms** returns the measured ladder's argmax at **regret 0.000** using **5–7 runs** against **27–31** for the ladder — offline on three corpora and **live on 20ng**, a corpus outside every fit. | **L4** offline / **L3** live (one live corpus) | `select_bench` tiers 1–3; `results/raw/probe_M_20ng.json`; FINDINGS F33/F34 |
| **C5** (negative) | Five plausible levers are **inside noise or dominated** at matched drift: ordering (−4.5 %), Polyak (−2.3 %), EMA-999 (drift 0.0003), soft→sharp annealing (dominated by a constant soft T), and the adaptive `neff` controller (collapses). `PIP·√neff` is falsified (CV 49 %). | **L4** (16–36 arms, 3 seeds, matched) | GPU_PROBES §6–7, §17–18; F5/F6/F9/F23/F30 |

### Limiting claims (mandatory — they go in §8, not in a footnote)

| ID | Limit | Evidence |
|---|---|---|
| **L1** | **One** live transfer corpus. C4's live half is singular. | `probe_M_20ng.json` |
| **L2** | The **interior-optimum regime was never exercised live**: both live corpora have edge optima once the ladder is widened. | `probe_N_agnews.json`, `probe_G2_agnews.json`; F38 |
| **L3** | The `neff` column behind C3's agnews fit has **no traceable provenance**; bbc cannot pin an exponent at all. | A66; `RESULTS_MAP` 4.7 |
| **L4** | `PIP ∝ drift^0.45` is fitted on **7 arms of one corpus**; reported as a description. | GPU_PROBES §11; F10 |
| **L5** | Quality claims only on **agnews and 20ng** (the two with measured headroom); emotion/yelp carry spread only. | F24a, F26 |

---

## 3. Results we will use — and the ones we will not

**Use (and only these):**

| Result | Where it appears | Path |
|---|---|---|
| Matched-drift exchange rate, 4 corpora | main table 1, Fig. 1 | `results/tables/headline_replication.csv` |
| The frontier, T = 0.005 → 0.30 (quality vs spread, with the T ≈ 0.1 anomaly visible) | Fig. 1 (panel b) | GPU_PROBES §12; `probe_N/G2` rows |
| No cliff; smooth quality–drift lines per family | Fig. 2 | GPU_PROBES §9–11 |
| `PIP = 1.29·drift^0.45` (R² 0.994) | §3, one paragraph | GPU_PROBES §11 |
| `PIP ∝ neff^−β`, β ∈ [0.36, 0.64] | §5 + Fig. 3 | `select_bench` tier 7 |
| Selector offline: 98 % within 0.02 regret, median 5 arms, end-arm ablation | §6 + table 2 | `select_bench` tiers 2–3 |
| Selector live: 15 runs vs 31, pick = argmax at 4 rates | §6.5 + table 2 | `probe_M_20ng.json` |
| Five failed levers | §7 (table 3) | GPU_PROBES §6–7, §17–18 |
| Replay floor W = 1.5e-6 and R = S/W | §2, one paragraph | `REPLAY_AUDIT.md` |

**Do not use (kept out on purpose, with the reason):**

| Dropped | Why |
|---|---|
| CPU two-component recipe (−89 %/−88 %) | Not reproducible from stored JSON; and on the real encoder ordering is inside noise. Reframed as history (A70) |
| Whole 120-row catalogue baseline sweep | Only the negative summary sentence survives ("no catalogue baseline beats a plain fine-tune"); the table is appendix material at best |
| Whitening / collapse trap | One line in §7 as a caution, no table |
| The genetic searches (rt_hunt/campaign) | Process history, not evidence |
| `rt_frontier`, `rt_confound` surface coefficients | Different (CPU) encoder; would invite a replication demand we cannot meet |
| Encoder/calibration campaign numbers | Superseded by the real-encoder probes; keep only as "we calibrated the surrogate first" |
| Probe N runs 1–3 as any kind of verdict | Void / invalid; they appear only as the honest L2 limit |

Rule: **8 tables is too many.** Target **3 main tables + 3 figures + appendix**.

---

## 4. Background research (Q1 / top-tier only)

Every row: what the work did (for narrative citation), and our delta.

### 4.1 The temperature is the knob — but always set by learning or by search

| Work | Venue / year | What it did | Our delta |
|---|---|---|---|
| Wang & Liu, *Understanding the Behaviour of Contrastive Loss* | **CVPR 2021** | Hardness-aware view: negative gradient ∝ exp(s/τ); best τ ≈ 0.07–0.2 | We measure **two** outcomes (spread, quality) at matched drift and price the exchange |
| Kukleva et al., *Temperature Schedules for Self-supervised Contrastive Learning* | **ICLR 2023** | Small τ → instance discrimination, large τ → group-wise; schedules help | Their schedules are **inside noise or dominated** in our setting (C5) |
| Qiu et al., *Not All Semantics are Created Equal* | **ICML 2023** | Per-sample learnable τ | Learnable τ still costs training; ours costs **5–7 arms** and states the rate |
| Huang et al., *Model-Aware Contrastive Learning* (MACL) | **ICML 2023** | Adaptive τ from alignment confidence; uniformity–tolerance dilemma | Same target, different instrument: we **predict** the price, then spend arms |
| Gui, Ma & Ma, *Multi-modal CL adapts to intrinsic dimensions* | **NeurIPS 2025** | Theory: learnable τ sharpens to the shared intrinsic dimension | Theory for *why* τ wants to move; ours is a **practitioner's price list**, not a proof |
| Radford et al., CLIP | **ICML 2021** | Learnable τ in large-scale training | The de-facto baseline we argue against on cost grounds |

### 4.2 The quantity we control: effective negatives, not raw batch

| Work | Venue | What it did | Our delta |
|---|---|---|---|
| McCandlish et al., *An Empirical Model of Large-Batch Training* | **2018 (OpenAI, foundational)** | Noise scale predicts the critical batch size; a control variable beats raw size | We adopt `neff` as **the** control variable and show `PIP ∝ neff^−β` |
| Everett et al., *Scaling Exponents Across Parameterizations and Optimizers* | **ICML 2024** | Hyperparameter transfer is representation-dependent; exponents vary | Same lesson on a different axis: **β varies 0.36–0.64 by corpus** |

### 4.3 Zero-shot hyperparameter choice — the closest methodological cousin

| Work | Venue | What it did | Our delta |
|---|---|---|---|
| Yang et al., *Tensor Programs V* (μTransfer) | **NeurIPS 2021** | Tune a small proxy, transfer HPs zero-shot across width | Our "free half" is the same move for τ: **no training** to price spread; we then verify with few arms |
| Jordan, *On the variance of NN training w.r.t. test sets* | **ICLR 2024** | Accuracy variance across seeds is largely test-set noise | The **geometry** variance across seeds is not noise (R = S/W ≫ 1) — the axis we price has no such excuse |

### 4.4 Preprints to cite only as "concurrent/preprint" (never as support)

- *Temperature-Free Loss Function for Contrastive Learning* (arXiv 2501.17683, 2025) — argues learnable τ brings gradient
  pathologies; supports our "measure, don't learn" stance. **Label as preprint.**
- Embedding-dimension scaling laws (arXiv 2026) — `L(D) = A/D^α + δ`; the form parallels ours. **Label as preprint.**
- ICLR 2025 embedding-compression study — retrieval degrades monotonically with τ while clustering improves; this is
  our exchange rate seen from the task side. **Verify the venue before citing; label if not main-track.**

**Gap statement we will make (and can defend):** no prior work selects a **single global τ** from a **user-declared
accuracy-for-stability rate** using a price computed **before training**.

---

## 5. Structure (9 pages + appendix)

| § | Content | Words | Claims |
|---|---|---|---|
| 1 | Intro: τ is learned or searched; both cost runs; state the rate instead | 700 | C1, C4 |
| 2 | Setup: PIP, drift matching, replay floor, metrics, corpora, budgets | 600 | L-ruler |
| 3 | The exchange rate: no cliff, sign varies by corpus | 700 | C1, C2 |
| 4 | Where the price comes from: `neff`, hinge, `PIP ∝ neff^−β` as a range | 650 | C3 |
| 5 | The selector: objective with λ, free half, measured half, the two ends | 800 | C4 |
| 6 | Results: offline tiers, live 20ng, cost table | 700 | C4 |
| 7 | What failed (5 levers, one table) | 450 | C5 |
| 8 | Limits: L1–L5, stated flatly | 300 | L1–L5 |
| 9 | Reproducibility: repo, cells, hashes | 200 | — |
| App | All tables, the arms, the voided runs, the audit trail | — | — |

**Figures (3):** (1) the frontier — quality vs spread, T swept, with the anomaly marked; (2) spread and quality vs drift,
four families; (3) the selector trace on 20ng: 5 arms finding the 31-run answer.

---

## 6. Reviewer risks and our answers

| Risk | Answer | Missing experiment |
|---|---|---|
| "You only have one live corpus." | Say it (L1). Offline covers 3 corpora + 400 synthetic draws. | a second live corpus with a widened, 3-seed ladder |
| "The law is fitted on two corpora, one unverified." | We call it a range and report the provenance gap (A66). | reconstruct agnews `neff` from raw sims |
| "PIP is your own metric." | It is defined against the pretrained geometry; quality is always reported beside it; replay floor given. | — |
| "Why not just learn τ like CLIP?" | Learning τ costs a full training run and states no rate; ours states the rate and costs 5–7 arms. | a cost-matched comparison vs learnable τ (nice-to-have) |
| "5 seeds is thin." | We report power plainly; the effects are 5–20× the replay floor. | — |
| "The CPU strand is missing." | Deliberately cut; the real encoder contradicts it on ordering. | — |

---

## 7. Pre-submission checklist

1. **A70** — re-derive or delete the CPU recipe's −89 %/−92 % pair; nothing from it survives into the paper as evidence.
2. Re-check every quoted number against `docs/RESULTS_MAP.md` (paper numbers must trace to a file, per build-playbook law 7).
3. Produce the three figures from the CSVs, no hand-drawn panels.
4. Verify each citation's venue (main track vs workshop vs preprint) before it is written in.
5. Freeze the commit hash into the reproducibility section.
6. Write `paper/02_CLAIMS.md` and `paper/03_EVIDENCE_BOOK.md` from this plan before drafting prose (playbook P2–P3).

---

## 8. Phases

| Phase | Deliverable | Exit test |
|---|---|---|
| P1 | `paper/02_CLAIMS.md` — cards for C1–C5, L1–L5 | every claim has level, artefacts, scope, forbidden verbs |
| P2 | `paper/03_EVIDENCE_BOOK.md` — the numbers, in tablet order | every number in it has a file path |
| P3 | Figures 1–3 | regenerated from CSV by a script, no manual edits |
| P4 | Draft §1–§9 | no sentence asserts a claim not in `02_CLAIMS.md` |
| P5 | Self-review (`PEER_REVIEW_PROMPT`, FULL) | the six reviewer risks above are answered in the text |
