"""The real-text genetic campaign: 10 training-time mechanisms, 5 generations, 5 survivors, a holdout.

WHY THIS REPLACES THE OLD CAMPAIGN
  The CPU-proxy campaign (`m4`–`m6`) selected SPEX on an instrument that turned out to be 74 % an
  initialisation artefact (`docs/records/CALIBRATION_RESULTS.md` §4). This campaign uses the instrument
  that was calibrated against the GPU run (`probes/realtext_lab.py`, Spearman +0.97), and it varies only
  things that live *inside* the fine-tune, because that is the only place the run-to-run variance exists.

THE POPULATION IS CHOSEN BY MECHANISM, NOT BY OLD SCORES
  Each of the ten carries exactly one idea from the literature on making SGD-trained representations
  reproducible, and each is expressible as one field of `rt_engine.Cfg`:

    trust region      wd_pre  ∈ {0.01, 0.05, 0.20}   pull the map toward the pretrained identity
    early stopping    steps   ∈ {50, 100}            fewer steps, less path-dependent drift
    Polyak averaging  ema     = 0.9                  average the weights over the trajectory
    decorrelation     cov_reg ∈ {0.1, 1.0}           push the batch second moment toward the identity
    view consistency  views   = 3                    a third view, two extra contrastive terms
    augmentation      noise   = 0.2                  Gaussian feature noise

  Nothing here reads another run, and nothing is fitted on the anchor or query slice.

BASELINES (always evaluated, ranked at their real position)
  `raw` (the plain recipe) · `standardise` · `whiten` (degeneracy control) · `abtt1` (all-but-the-top) ·
  `clip128` (rank truncation) · **`no fine-tune`** (the pretrained features themselves: zero run variance
  by construction, included to price what the fine-tune actually buys).

ELIGIBILITY (PROTOCOL §8, re-derived for this instrument — the thresholds are written to the log)
  relative PIP gain ≥ 5 % vs raw; class-NN drop ≤ 0.03 absolute; nDCG@10 within 1 % relative;
  effective rank ≥ 75 % of raw; finite and unit-norm.

SEARCH / HOLDOUT
  Selection sees corpora {agnews, trec} and seeds {11..14}. The holdout is corpus `reuters` and seeds
  {15,16} — a corpus and a seed pair that selection never touches.

USAGE
  python3 probes/rt_campaign.py                 # five generations + holdout
  python3 probes/rt_campaign.py --generations 2
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

import rt_engine as E                                                          # noqa: E402

OUT_JSON = ROOT / "results" / "json"
OUT_CSV = ROOT / "results" / "csv"
LOGS = ROOT / "logs"
CACHE = ROOT / "results" / "cache"

POPULATION = [
    E.Cfg(name="wd_pre_001", wd_pre=0.01),
    E.Cfg(name="wd_pre_005", wd_pre=0.05),
    E.Cfg(name="wd_pre_020", wd_pre=0.20),
    E.Cfg(name="lr_low", lr=1.0e-4),
    E.Cfg(name="ema_090", ema=0.90),
    E.Cfg(name="cov_reg_01", cov_reg=0.1),
    E.Cfg(name="cov_reg_10", cov_reg=1.0),
    E.Cfg(name="three_views", views=3),
    E.Cfg(name="noise_020", noise=0.20),
    E.Cfg(name="clip_map_128", clip_r=128),
]

# Prior-art overlap, 0-3, per PROTOCOL §8 and docs/research/GAP_AND_NOVELTY.md §3. A mechanism scoring 3
# is a known, published ingredient: it stays in the table at its measured rank but may not be presented
# as this project's candidate, and it is culled first when survivors are chosen.
OVERLAP = {
    "wd_pre": (3, "L2-SP / proximity regularisation (Li et al. 2018); trust-region fine-tuning"),
    "ema": (3, "Polyak / EMA weight averaging; SWA (Izmailov et al. 2018)"),
    "cov_reg": (2, "VICReg / Barlow-Twins variance-covariance terms (2021-22)"),
    "noise": (2, "Gaussian input augmentation; noise as regulariser"),
    "views": (1, "multi-view InfoNCE / SimCSE (Gao et al. 2021)"),
    "clip_r": (2, "rank-constrained / spectral-norm constrained adapters"),
    "lr": (0, "smaller step size — not a mechanism"),
    "steps": (0, "fewer steps — a budget change, not a mechanism"),
}
BASELINES = ("raw", "standardise", "whiten", "abtt1", "clip128")
BOUNDS = dict(steps=(25, 200), batch=(16, 64), lr=(1e-4, 1.5e-3), temp=(0.02, 0.15),
              keep=(0.70, 0.98), wd_pre=(0.0, 0.50), ema=(0.0, 0.95), cov_reg=(0.0, 5.0),
              noise=(0.0, 0.60), views=(2, 3), clip_r=(0, 384))
KNOBS = ("wd_pre", "ema", "cov_reg", "noise", "steps", "keep", "temp", "views", "clip_r", "batch")


# ---------------------------------------------------------------------------------------------- evaluation
def corpus_metrics(R, F, cfg: E.Cfg, seeds, post="raw") -> dict:
    runs = E.embed_runs(F, seeds, cfg)
    return E.evaluate(R, runs["Xa"], runs["Xq"], F, post=post)


def measure(R, cfg: E.Cfg, corpora, seeds, feats, post="raw", cache=None) -> dict:
    key = json.dumps({"cfg": cfg.d(), "corpora": list(corpora), "seeds": list(seeds), "post": post},
                     sort_keys=True)
    if cache is not None and key in cache:
        return cache[key]
    per = {}
    for c in corpora:
        per[c] = corpus_metrics(R, feats[c], cfg, seeds, post=post)
    agg = {k: float(np.mean([per[c][k] for c in corpora]))
           for k in ("S", "rho", "jaccard10", "class_nn", "eff_rank", "gram_std", "hubness",
                     "ndcg10", "recall100", "mrr")}
    agg["per_corpus"] = {c: round(per[c]["S"], 5) for c in corpora}
    out = {"cfg": cfg.d(), "post": post, "seeds": list(seeds), "agg": agg, "per": per}
    if cache is not None:
        cache[key] = out
    return out


def overlap_of(cfg: E.Cfg) -> tuple[int, list[str]]:
    """The highest-overlap mechanism a candidate actually has switched on, with its citation."""
    d, hits = cfg.d(), []
    if d["wd_pre"] > 0:
        hits.append("wd_pre")
    if d["ema"] > 0:
        hits.append("ema")
    if d["cov_reg"] > 0:
        hits.append("cov_reg")
    if d["noise"] > 0:
        hits.append("noise")
    if d["views"] > 2:
        hits.append("views")
    if d["clip_r"] > 0:
        hits.append("clip_r")
    if not hits:
        hits.append("lr" if d["lr"] != E.Cfg().lr else "steps")
    score = max(OVERLAP[h][0] for h in hits)
    return score, [f"{h}: {OVERLAP[h][1]}" for h in hits if OVERLAP[h][0] == score]


def eligible(cand: dict, raw: dict, thresh: dict) -> tuple[bool, list[str]]:
    """PROTOCOL §8 eligibility, re-derived for this instrument."""
    a, b = cand["agg"], raw["agg"]
    gain = (b["S"] - a["S"]) / max(b["S"], 1e-12)
    bad = []
    if gain < thresh["min_gain"]:
        bad.append(f"gain {gain:+.1%} < {thresh['min_gain']:.0%}")
    if b["class_nn"] - a["class_nn"] > thresh["max_classnn_drop"]:
        bad.append(f"class-NN drop {b['class_nn'] - a['class_nn']:.3f}")
    if a["ndcg10"] < b["ndcg10"] * (1 - thresh["max_rel_ndcg_drop"]):
        bad.append(f"nDCG@10 {a['ndcg10']:.3f} < {b['ndcg10'] * (1 - thresh['max_rel_ndcg_drop']):.3f}")
    if a["eff_rank"] < thresh["min_rank_frac"] * b["eff_rank"]:
        bad.append(f"rank {a['eff_rank']:.0f} < {thresh['min_rank_frac']:.2f}x raw")
    return (not bad), bad


THRESH = dict(min_gain=0.05, max_classnn_drop=0.03, max_rel_ndcg_drop=0.01, min_rank_frac=0.75)


# ------------------------------------------------------------------------------------------------ offspring
def _bounded(knob, v):
    lo, hi = BOUNDS[knob]
    return int(round(min(max(v, lo), hi))) if isinstance(lo, int) else float(min(max(v, lo), hi))


def mutate(cfg: E.Cfg, rng: random.Random, knob: str, factor: float, tag: str) -> E.Cfg:
    d = cfg.d()
    v = d[knob]
    if knob in ("views", "clip_r"):
        v = BOUNDS[knob][1] if v != BOUNDS[knob][1] else BOUNDS[knob][0]
    elif v == 0:
        v = 0.05 if knob in ("wd_pre", "ema", "cov_reg") else (0.2 if knob == "noise" else d[knob] * factor)
    else:
        v = v * factor
    d[knob] = _bounded(knob, v)
    d["name"] = tag
    return E.Cfg(**d)


def crossover(a: E.Cfg, b: E.Cfg, rng: random.Random, tag: str) -> E.Cfg:
    da, db = a.d(), b.d()
    d = {k: (da[k] if rng.random() < 0.5 else db[k]) for k in da if k != "name"}
    d["name"] = tag
    return E.Cfg(**d)


def offspring(survivors: list[E.Cfg], rng: random.Random, gen: int) -> list[E.Cfg]:
    """Exactly five documented children: two crossovers, two mutations, one explorer."""
    out: list[E.Cfg] = []
    a, b, c, e, f = survivors[:5]
    out.append(crossover(a, b, rng, f"g{gen}_x1[{a.name}+{b.name}]"))
    out.append(crossover(c, e, rng, f"g{gen}_x2[{c.name}+{e.name}]"))
    k1 = rng.choice(KNOBS)
    out.append(mutate(a, rng, k1, rng.choice((0.5, 0.7, 1.5, 2.0)), f"g{gen}_m1[{a.name}*{k1}]"))
    k2 = rng.choice(KNOBS)
    out.append(mutate(b, rng, k2, rng.choice((0.5, 0.7, 1.5, 2.0)), f"g{gen}_m2[{b.name}*{k2}]"))
    # explorer: a mechanism that is currently off anywhere in the population, at a small strength
    off = [k for k in ("wd_pre", "cov_reg", "noise", "ema") if all(abs(s.d()[k]) < 1e-12 for s in survivors)]
    if off:
        k = rng.choice(off)
        d = f.d()
        d[k] = {"wd_pre": 0.02, "cov_reg": 0.05, "noise": 0.05, "ema": 0.5}[k]
        d["name"] = f"g{gen}_e1[{f.name}+{k}]"
        out.append(E.Cfg(**d))
    else:
        k = rng.choice(KNOBS)
        out.append(mutate(f, rng, k, 0.7, f"g{gen}_e1[{f.name}*{k}]"))
    return out


# --------------------------------------------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--generations", type=int, default=5)
    ap.add_argument("--seed", type=int, default=20261219)
    args = ap.parse_args(argv)

    rng = random.Random(args.seed)
    R = E.load_runner()
    feats = {c: E.corpus_features(c) for c in E.CORPORA}
    cache: dict = {}
    LOGS.mkdir(exist_ok=True)
    log_lines: list[str] = []

    def say(msg: str):
        print(msg, flush=True)
        log_lines.append(msg)

    say(f"campaign: population 10 -> survivors 5 -> 5 offspring x {args.generations} generations")
    say(f"search corpora {E.SEARCH_CORPORA} seeds {E.SEARCH_SEEDS}; "
        f"holdout {E.HOLDOUT_CORPORA} seeds {E.HOLDOUT_SEEDS}")
    say(f"eligibility {THRESH}")

    t0 = time.time()
    raw = measure(R, E.Cfg(), E.SEARCH_CORPORA, E.SEARCH_SEEDS, feats, cache=cache)
    say(f"\nbaseline raw: PIP {raw['agg']['S']:.4f}  class-NN {raw['agg']['class_nn']:.3f}  "
        f"nDCG {raw['agg']['ndcg10']:.3f}  rank {raw['agg']['eff_rank']:.0f}")
    base_rows = {"raw": raw}
    for post in BASELINES[1:]:
        m = measure(R, E.Cfg(), E.SEARCH_CORPORA, E.SEARCH_SEEDS, feats, post=post, cache=cache)
        base_rows[post] = m
        say(f"baseline {post:12s}: PIP {m['agg']['S']:.4f}  class-NN {m['agg']['class_nn']:.3f}  "
            f"nDCG {m['agg']['ndcg10']:.3f}  rank {m['agg']['eff_rank']:.0f}")
    # the pretrained features themselves: zero run variance by construction
    pre = measure(R, E.Cfg(steps=0, name="no_finetune"), E.SEARCH_CORPORA, E.SEARCH_SEEDS, feats, cache=cache)
    base_rows["no_finetune"] = pre
    say(f"reference no-fine-tune: PIP {pre['agg']['S']:.4f} (0 by construction)  "
        f"class-NN {pre['agg']['class_nn']:.3f}  nDCG {pre['agg']['ndcg10']:.3f}  rank {pre['agg']['eff_rank']:.0f}")

    pop = list(POPULATION)
    history = []
    for gen in range(1, args.generations + 1):
        say(f"\n=== generation {gen} ===")
        rows = []
        for cfg in pop:
            m = measure(R, cfg, E.SEARCH_CORPORA, E.SEARCH_SEEDS, feats, cache=cache)
            ok, why = eligible(m, raw, THRESH)
            ov, why_ov = overlap_of(cfg)
            rows.append({"gen": gen, "name": cfg.name, "cfg": cfg.d(), "S": m["agg"]["S"],
                         "overlap": ov, "overlap_note": "; ".join(why_ov),
                         "gain": (raw["agg"]["S"] - m["agg"]["S"]) / raw["agg"]["S"],
                         "class_nn": m["agg"]["class_nn"], "ndcg10": m["agg"]["ndcg10"],
                         "eff_rank": m["agg"]["eff_rank"], "eligible": ok, "why": "; ".join(why),
                         "per_corpus": m["agg"]["per_corpus"]})
            say(f"  {cfg.name:34s} PIP {m['agg']['S']:.4f}  gain {(raw['agg']['S'] - m['agg']['S']) / raw['agg']['S']:+6.1%}"
                f"  class-NN {m['agg']['class_nn']:.3f}  nDCG {m['agg']['ndcg10']:.3f}"
                f"  overlap {ov}  {'ELIGIBLE' if ok else 'out: ' + '; '.join(why)}")
        # protocol §8: eligible first, then prior-art overlap 3 last (culled first even if it wins), then PIP
        rows.sort(key=lambda r: (not r["eligible"], r["overlap"] >= 3, r["S"]))
        survivors = [E.Cfg(**{**r["cfg"], "name": r["name"]}) for r in rows[:5]]
        say(f"  survivors: {[r['name'] for r in rows[:5]]}")
        history.extend(rows)
        if gen < args.generations:
            pop = survivors + offspring(survivors, rng, gen)
            say(f"  offspring: {[c.name for c in pop[5:]]}")

    # ------------------------------------------------------------------ holdout: corpus + seeds unseen
    say("\n=== holdout (reuters, seeds 15/16 — never used for selection) ===")
    hold_raw = measure(R, E.Cfg(), E.HOLDOUT_CORPORA, E.HOLDOUT_SEEDS, feats, cache=cache)
    say(f"  raw: PIP {hold_raw['agg']['S']:.4f}  class-NN {hold_raw['agg']['class_nn']:.3f}  "
        f"nDCG {hold_raw['agg']['ndcg10']:.3f}")
    finalists = []
    top = [r for r in rows[:5]]
    for r in top:
        cfg = E.Cfg(**{**r["cfg"], "name": r["name"]})
        m = measure(R, cfg, E.HOLDOUT_CORPORA, E.HOLDOUT_SEEDS, feats, cache=cache)
        ok, why = eligible(m, hold_raw, THRESH)
        finalists.append({"name": cfg.name, "cfg": cfg.d(), "search_S": r["S"], "hold_S": m["agg"]["S"],
                          "hold_gain": (hold_raw["agg"]["S"] - m["agg"]["S"]) / hold_raw["agg"]["S"],
                          "hold_class_nn": m["agg"]["class_nn"], "hold_ndcg10": m["agg"]["ndcg10"],
                          "hold_eligible": ok, "why": "; ".join(why)})
        say(f"  {cfg.name:34s} hold PIP {m['agg']['S']:.4f}  gain {finalists[-1]['hold_gain']:+6.1%}"
            f"  class-NN {m['agg']['class_nn']:.3f}  nDCG {m['agg']['ndcg10']:.3f}"
            f"  {'ELIGIBLE' if ok else 'out'}")
    for post in ("standardise", "abtt1", "clip128"):
        m = measure(R, E.Cfg(), E.HOLDOUT_CORPORA, E.HOLDOUT_SEEDS, feats, post=post, cache=cache)
        say(f"  [baseline] {post:12s} hold PIP {m['agg']['S']:.4f}  class-NN {m['agg']['class_nn']:.3f}"
            f"  nDCG {m['agg']['ndcg10']:.3f}")

    # ---------------------------------------------------------------------------------------- outputs
    OUT_JSON.mkdir(parents=True, exist_ok=True)
    OUT_CSV.mkdir(parents=True, exist_ok=True)
    payload = {
        "config": {"generations": args.generations, "seed": args.seed,
                   "search_corpora": list(E.SEARCH_CORPORA), "search_seeds": list(E.SEARCH_SEEDS),
                   "holdout_corpora": list(E.HOLDOUT_CORPORA), "holdout_seeds": list(E.HOLDOUT_SEEDS),
                   "thresholds": THRESH, "population": [c.d() for c in POPULATION],
                   "baselines": list(BASELINES)},
        "baselines": {k: v["agg"] for k, v in base_rows.items()},
        "history": history, "finalists": finalists, "wall_s": round(time.time() - t0, 1),
    }
    (OUT_JSON / "rt_campaign.json").write_text(json.dumps(payload, indent=1) + "\n")
    with (OUT_CSV / "rt_generations.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["gen", "name", "S", "gain", "class_nn", "ndcg10", "eff_rank",
                                          "overlap", "eligible", "why"])
        w.writeheader()
        for r in history:
            w.writerow({k: r[k] for k in w.fieldnames})
    (LOGS / "rt_campaign.log").write_text("\n".join(log_lines) + "\n")
    say(f"\nwrote results/raw/rt_campaign.json · results/tables/rt_generations.csv · logs/rt_campaign.log"
        f"  ({time.time() - t0:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
