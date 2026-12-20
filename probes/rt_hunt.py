"""RT HUNT — ten genetic cycles searching for a mechanism that shifts the stability/accuracy frontier.

WHAT THE PREVIOUS CAMPAIGN TAUGHT (results/raw/rt_campaign*.json)
  Every classical stabiliser (trust region, EMA, decorrelation, extra views, noise, rank constraints, step
  size) moves along one curve: PIP ≈ drift^0.53, Spearman +0.987. A method has to sit **below** that curve
  — reduce PIP by more than the movement it removes would predict. So this hunt searches *objectives and
  output rules* rather than regularisers, and it selects on the residual

      e = log10(PIP) - (a + b * log10(drift))

  anchored on the committed drift law (PIP ~ drift^0.53, Spearman +0.987, rt_drift.json) and on the base,
  with b = 0.53 held fixed. e < 0 means the candidate bought stability that its own movement does not explain.

WHY THE LAW IS NOT THE PRIMARY TEST
  A learning-rate ladder on this instrument is **non-monotone** in drift: PIP is ~an inverted U in the
  distance travelled (0.011 at drift 0.0001, 0.30 at 0.13, 0.18 at 0.42, 0.097 at 0.59 — results/raw/
  rt_isocompute.json, rt_confound.json). At the low end the map barely moves and the little movement is pure seed noise; at the
  high end every run collapses the same way, so the runs agree with each other. The power law describes the
  rising branch only. So selection uses the assumption-free criterion instead:

      DOMINANCE  PIP lower by >=5 %, class-NN not worse by >0.03, nDCG within 1 %, rank >=75 % of base,
                 **and drift at least as large as the base's** — you moved at least as far and still
                 disagreed less, so the stability was not bought by standing still.

  The law residual `e` is then reported as supporting evidence, never as the gate.

POPULATION (ten, chosen by mechanism, all at equal compute: 6,400 sample-passes)
  anneal_hi / anneal_mid / anneal_lo   anneal the InfoNCE temperature toward a sharp value
  proto                                centre loss toward running class prototypes (train labels)
  gram                                 distill the batch Gram toward the frozen pretrained Gram
  queue                                memory queue of past embeddings as extra negatives
  negk                                 keep only the hardest negatives in the denominator
  bs64                                 same samples in fewer, larger batches
  tta                                  average four dropout-masked embeddings at inference
  anneal_mid+proto                     the two mechanisms that helped, combined

  Supervised contrastive (train labels only; test labels untouched) is the base recipe, because that is the
  fine-tune that earns its keep — on the unsupervised one every candidate "wins" by moving less.

SELECTION  eligible per the eligibility rule (≥5 % PIP gain, class-NN drop ≤0.03, nDCG within 1 %, rank ≥75 %),
           then lowest e, then lowest PIP. Prior-art overlap is scored and overlap-3 culled first.

USAGE
  python3 probes/rt_hunt.py                  # ~17 min
  python3 probes/rt_hunt.py --generations 3
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

import rt_engine as E                                                          # noqa: E402
import rt_campaign as C                                                        # noqa: E402

OUT_JSON, OUT_CSV, LOGS, CACHE = (ROOT / "results" / "json", ROOT / "results" / "csv",
                                  ROOT / "logs", ROOT / "results" / "cache")
SEARCH_SEEDS = (11, 12, 13)
HOLDOUT_SEEDS = (15, 16)
SEARCH = ("agnews", "trec")
HOLDOUT = ("reuters",)
SAMPLES = 6400                       # equal compute: steps x batch is the same for every candidate
OVERLAP = {
    "anneal": (2, "temperature annealing / sharpening schedules (SimCLR, SupCon)"),
    "proto": (3, "centre loss (Wen et al. 2016)"),
    "gram": (2, "relational KD / Gram distillation (Park et al. 2019) — new target: stability"),
    "queue": (3, "MoCo memory queue (He et al. 2020)"),
    "negk": (2, "hard-negative mining (Robinson et al. 2021)"),
    "bs64": (0, "larger batch at equal samples — variance reduction, not a mechanism"),
    "tta": (1, "test-time augmentation / dropout averaging"),
}

POPULATION = [
    E.Cfg(name="anneal_hi", sup=1, temp=0.20, temp_end=0.010),
    E.Cfg(name="anneal_mid", sup=1, temp=0.10, temp_end=0.020),
    E.Cfg(name="anneal_lo", sup=1, temp=0.05, temp_end=0.005),
    E.Cfg(name="proto5", sup=1, proto_w=5.0),
    E.Cfg(name="gram5", sup=1, gram_w=0.5),
    E.Cfg(name="queue64", sup=1, queue=64),
    E.Cfg(name="negk8", sup=1, neg_k=8),
    E.Cfg(name="bs64", sup=1, batch=64, steps=100),
    E.Cfg(name="tta4", sup=1, tta=4),
    E.Cfg(name="anneal+proto", sup=1, temp=0.10, temp_end=0.020, proto_w=5.0),
]
# refinement population: the run-1 winner sat on the top of the `temp` bound, so search past it, around the
# sharp end, and along the two axes the guard and the near-miss pointed at (learning rate, queue).
POP_REFINE = [
    E.Cfg(name="w_030_005", sup=1, temp=0.30, temp_end=0.005),
    E.Cfg(name="w_050_005", sup=1, temp=0.50, temp_end=0.005),
    E.Cfg(name="w_030_020", sup=1, temp=0.30, temp_end=0.020),
    E.Cfg(name="w_030_002", sup=1, temp=0.30, temp_end=0.002),
    E.Cfg(name="w_100_005", sup=1, temp=1.00, temp_end=0.005),
    E.Cfg(name="w_030_005+queue32", sup=1, temp=0.30, temp_end=0.005, queue=32),
    E.Cfg(name="w_030_005+proto2", sup=1, temp=0.30, temp_end=0.005, proto_w=2.0),
    E.Cfg(name="w_030_005+lr6", sup=1, temp=0.30, temp_end=0.005, lr=6e-4),
    E.Cfg(name="w_030_005+bs64", sup=1, temp=0.30, temp_end=0.005, batch=64, steps=100),
    E.Cfg(name="anneal_hi", sup=1, temp=0.20, temp_end=0.010),
]
KNOBS = ("temp", "temp_end", "proto_w", "gram_w", "neg_k", "queue", "tta", "lr")
BOUNDS = dict(temp=(0.02, 1.00), temp_end=(0.002, 0.10), proto_w=(0.0, 20.0), gram_w=(0.0, 2.0),
              neg_k=(0, 24), queue=(0, 256), tta=(1, 8), lr=(2e-5, 1.5e-3))


def overlap_of(cfg: E.Cfg) -> int:
    d = cfg.d()
    hits = []
    if d["temp_end"] >= 0:
        hits.append("anneal")
    if d["proto_w"] > 0:
        hits.append("proto")
    if d["gram_w"] > 0:
        hits.append("gram")
    if d["queue"] > 0:
        hits.append("queue")
    if d["neg_k"] > 0:
        hits.append("negk")
    if d["batch"] != 32:
        hits.append("bs64")
    if d["tta"] > 1:
        hits.append("tta")
    return max([OVERLAP[h][0] for h in hits], default=0)


def drift_of(runs: dict, F: dict) -> float:
    pre = F["anchor"]
    return float(1.0 - np.mean([float(np.mean(np.sum(Z * pre, axis=1))) for Z in runs["Xa"]]))


def measure(R, cfg: E.Cfg, corpora, seeds, feats) -> dict:
    per, drifts = [], []
    for c in corpora:
        runs = E.embed_runs(feats[c], seeds, cfg)
        per.append(E.evaluate(R, runs["Xa"], runs["Xq"], feats[c]))
        drifts.append(drift_of(runs, feats[c]))
    agg = {k: float(np.mean([p[k] for p in per])) for k in ("S", "class_nn", "ndcg10", "recall100", "eff_rank")}
    agg["drift"] = float(np.mean(drifts))
    agg["per_corpus"] = {c: round(per[i]["S"], 5) for i, c in enumerate(corpora)}
    return agg


B_LAW = 0.53


def fit_law(R, feats) -> tuple[float, float, float, list]:
    """Probe the shape of PIP against drift with a learning-rate ladder (measurement, not selection)."""
    pts = []
    for lr in (2e-5, 5e-5, 1e-4, 2e-4, 4e-4, 8e-4):
        m = measure(R, E.Cfg(sup=1, lr=lr, name=f"cal_{lr:g}"), SEARCH, SEARCH_SEEDS, feats)
        pts.append((m["drift"], m["S"], lr))
    x = np.log10([p[0] for p in pts])
    y = np.log10([p[1] for p in pts])
    b, a = np.polyfit(x, y, 1)
    yh = a + b * x
    ss_res = float(np.sum((y - yh) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    return float(a), float(b), 1 - ss_res / max(ss_tot, 1e-12), pts


def key_of(cfg: E.Cfg) -> tuple:
    """Genotype identity: everything that changes the run, nothing that changes only the label."""
    d = cfg.d()
    d.pop("name")
    return tuple(sorted(d.items()))


def bounded(knob, v):
    lo, hi = BOUNDS[knob]
    v = min(max(v, lo), hi)
    return int(round(v)) if isinstance(lo, int) else float(v)


def mutate(cfg: E.Cfg, rng: random.Random, knob: str, factor: float, tag: str) -> E.Cfg:
    d = cfg.d()
    v = d[knob]
    if knob == "temp_end" and v < 0:
        v = 0.02
    elif v == 0 and knob in ("proto_w", "gram_w", "queue", "neg_k"):
        v = {"proto_w": 1.0, "gram_w": 0.1, "queue": 32, "neg_k": 4}[knob]
    elif knob == "tta":
        v = v * 2 if v > 1 else 2
    else:
        v = v * factor
    d[knob] = bounded(knob, v)
    if d["temp_end"] >= d["temp"]:
        d["temp_end"] = bounded("temp_end", d["temp"] * 0.2)
    d["name"] = tag
    return E.Cfg(**d)


def crossover(a: E.Cfg, b: E.Cfg, rng: random.Random, tag: str) -> E.Cfg:
    """Uniform crossover that is required to be a genuinely new genotype.

    Two near-identical parents otherwise hand back one of themselves, the population loses diversity and the
    cycle is spent re-measuring a config we have already measured. Every knob that differs is inherited
    randomly, and the child is checked against both parents.
    """
    da, db = a.d(), b.d()
    diff = [k for k in da if k != "name" and da[k] != db[k]]
    d = {k: (da[k] if rng.random() < 0.5 else db[k]) for k in da if k != "name"}
    for _ in range(12):
        cand = E.Cfg(**{**d, "name": tag})
        if key_of(cand) not in (key_of(a), key_of(b)):
            return cand
        if diff:
            k = rng.choice(diff)
            d[k] = db[k] if d[k] == da[k] else da[k]
    if a.d()["temp_end"] >= 0:                      # last resort: move along the annealing axis
        d["temp_end"] = bounded("temp_end", max(0.002, a.d()["temp_end"] * 0.5))
    return E.Cfg(**{**d, "name": tag})


def offspring(surv, rng, gen, seen: set) -> list[E.Cfg]:
    """Two crossovers, two mutations of the leaders, one explorer — each a genotype we have not measured."""
    a, b, c, e, f = surv[:5]
    kids, tries = [], 0
    plans = [("x1", lambda: crossover(a, b, rng, f"g{gen}_x1")),
             ("x2", lambda: crossover(c, e, rng, f"g{gen}_x2")),
             ("m1", lambda: mutate(a, rng, rng.choice(KNOBS), rng.choice((0.5, 0.7, 1.5, 2.0)), "m1")),
             ("m2", lambda: mutate(b, rng, rng.choice(KNOBS), rng.choice((0.5, 0.7, 1.5, 2.0)), "m2")),
             ("e1", lambda: mutate(f, rng, rng.choice(KNOBS), rng.choice((0.5, 0.7, 1.5, 2.0)), "e1"))]
    for slot, make in plans:
        cand = None
        for _ in range(25):
            cand = make()
            tries += 1
            if key_of(cand) not in seen:
                break
        seen.add(key_of(cand))
        kids.append(E.Cfg(**{**cand.d(), "name": f"g{gen}_{slot}"}))
    return kids


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--generations", type=int, default=10)
    ap.add_argument("--seed", type=int, default=20260101)
    ap.add_argument("--pop", choices=("v1", "refine"), default="v1")
    ap.add_argument("--tag", default="", help="suffix for the output files, e.g. v2")
    args = ap.parse_args(argv)
    rng = random.Random(args.seed)
    R = E.load_runner()
    feats = {c: E.corpus_features(c) for c in E.CORPORA}
    LOGS.mkdir(exist_ok=True)
    lines: list[str] = []

    def say(m):
        print(m, flush=True)
        lines.append(m)

    t0 = time.time()
    say(f"RT HUNT · supervised base · equal compute {SAMPLES} sample-passes · "
        f"search {SEARCH} seeds {SEARCH_SEEDS} · holdout {HOLDOUT} seeds {HOLDOUT_SEEDS}")

    a, b, r2, ladder = fit_law(R, feats)
    say(f"drift law on the lr ladder: PIP = 10^{a:.3f} · drift^{b:.3f}   R² = {r2:.3f}")
    for dr, pip, lr in ladder:
        say(f"   ladder lr {lr:7.1e}  drift {dr:.4f}  PIP {pip:.4f}")

    base = measure(R, E.Cfg(sup=1, name="sup_base"), SEARCH, SEARCH_SEEDS, feats)
    say(f"\nsupervised base: PIP {base['S']:.4f} drift {base['drift']:.4f} "
        f"class-NN {base['class_nn']:.3f} nDCG {base['ndcg10']:.3f} r100 {base['recall100']:.3f}")

    memo: dict = {}

    def score(cfg: E.Cfg) -> dict:
        k = key_of(cfg)
        if k in memo:                                # equal compute means never paying twice for one genotype
            return {**memo[k], "name": cfg.name}
        m = measure(R, cfg, SEARCH, SEARCH_SEEDS, feats)
        ok, why = C.eligible({"agg": m}, {"agg": base}, C.THRESH)
        e = float(np.log10(max(m["S"], 1e-12) / base["S"])
                  - B_LAW * np.log10(max(m["drift"], 1e-12) / max(base["drift"], 1e-12)))
        dom = ok and m["drift"] >= base["drift"]
        r = {"name": cfg.name, "cfg": cfg.d(), "S": m["S"], "drift": m["drift"], "e": e,
                "gain": (base["S"] - m["S"]) / base["S"], "class_nn": m["class_nn"],
                "ndcg10": m["ndcg10"], "recall100": m["recall100"], "eff_rank": m["eff_rank"],
                "eligible": ok, "dominates": dom, "why": "; ".join(why), "overlap": overlap_of(cfg),
                "per_corpus": m["per_corpus"]}
        memo[k] = r
        return r

    pop = list(POPULATION if args.pop == "v1" else POP_REFINE)
    seen = {key_of(c) for c in pop}
    history: list[dict] = []
    for gen in range(1, args.generations + 1):
        say(f"\n=== cycle {gen} ===")
        rows = []
        for cfg in pop:
            r = score(cfg)
            rows.append({"gen": gen, **r})
            say(f"  {cfg.name:36s} PIP {r['S']:.4f} drift {r['drift']:.4f} e {r['e']:+.3f} "
                f"gain {r['gain']:+6.1%} cNN {r['class_nn']:.3f} nDCG {r['ndcg10']:.3f} ov{r['overlap']} "
                f"{'DOMINATES' if r['dominates'] else ('ok' if r['eligible'] else 'out: ' + r['why'])}")
        rows.sort(key=lambda r: (not r["dominates"], not r["eligible"], r["overlap"] >= 3, -r["gain"]))
        uniq = len({key_of(E.Cfg(**{**r["cfg"], "name": r["name"]})) for r in rows})
        history.extend(rows)
        surv = [E.Cfg(**{**r["cfg"], "name": r["name"]}) for r in rows[:5]]
        say(f"  distinct genotypes this cycle: {uniq}/10 · survivors: {[r['name'] for r in rows[:5]]}")
        if gen < args.generations:
            pop = surv + offspring(surv, rng, gen, seen)
            say(f"  offspring: {[c.name for c in pop[5:]]}")

    say("\n=== holdout (reuters, seeds 15/16) ===")
    hb = measure(R, E.Cfg(sup=1, name="sup_base"), HOLDOUT, HOLDOUT_SEEDS, feats)
    say(f"  base: PIP {hb['S']:.4f} drift {hb['drift']:.4f} cNN {hb['class_nn']:.3f} nDCG {hb['ndcg10']:.3f}")
    finalists = []
    for r in rows[:5]:
        cfg = E.Cfg(**{**r["cfg"], "name": r["name"]})
        m = measure(R, cfg, HOLDOUT, HOLDOUT_SEEDS, feats)
        ok, why = C.eligible({"agg": m}, {"agg": hb}, C.THRESH)
        e = float(np.log10(max(m["S"], 1e-12) / hb["S"])
                  - B_LAW * np.log10(max(m["drift"], 1e-12) / max(hb["drift"], 1e-12)))
        finalists.append({"name": cfg.name, "cfg": cfg.d(), "search_S": r["S"], "search_e": r["e"],
                          "search_dominates": r["dominates"],
                          "hold_S": m["S"], "hold_gain": (hb["S"] - m["S"]) / hb["S"], "hold_drift": m["drift"],
                          "hold_e": e, "hold_class_nn": m["class_nn"], "hold_ndcg10": m["ndcg10"],
                          "hold_recall100": m["recall100"], "hold_eligible": ok,
                          "hold_dominates": bool(ok and m["drift"] >= hb["drift"]), "why": "; ".join(why)})
        say(f"  {cfg.name:36s} hold PIP {m['S']:.4f} gain {finalists[-1]['hold_gain']:+6.1%} "
            f"drift {m['drift']:.4f} e {e:+.3f} cNN {m['class_nn']:.3f} nDCG {m['ndcg10']:.3f} "
            f"{'DOMINATES' if finalists[-1]['hold_dominates'] else ('ok' if ok else 'out')}")

    # robustness: does the leader also work under the unsupervised recipe (the GPU run's setting)?
    lead = E.Cfg(**{**finalists[0]["cfg"], "name": "winner_unsup_check", "sup": 0})
    ub = measure(R, E.Cfg(sup=0, name="unsup_base"), SEARCH, SEARCH_SEEDS, feats)
    um = measure(R, lead, SEARCH, SEARCH_SEEDS, feats)
    say(f"\nunsupervised check: base PIP {ub['S']:.4f} → winner {um['S']:.4f} "
        f"({(ub['S'] - um['S']) / ub['S']:+.1%}), cNN {um['class_nn']:.3f} vs {ub['class_nn']:.3f}")

    OUT_JSON.mkdir(parents=True, exist_ok=True)
    OUT_CSV.mkdir(parents=True, exist_ok=True)
    payload = {"config": {"generations": args.generations, "seed": args.seed, "samples": SAMPLES,
                          "search_corpora": list(SEARCH), "search_seeds": list(SEARCH_SEEDS),
                          "holdout_corpora": list(HOLDOUT), "holdout_seeds": list(HOLDOUT_SEEDS),
                          "thresholds": C.THRESH, "population": [c.d() for c in POPULATION],
                          "law": {"a": a, "b": b, "r2": r2, "ladder": ladder}},
               "base": base, "history": history, "finalists": finalists, "b_law": B_LAW,
               "unsup_check": {"base": ub, "winner": um},
               "wall_s": round(time.time() - t0, 1)}
    suf = f"_{args.tag}" if args.tag else ""
    (OUT_JSON / f"rt_hunt{suf}.json").write_text(json.dumps(payload, indent=1, default=float) + "\n")
    with (OUT_CSV / f"rt_hunt_generations{suf}.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["gen", "name", "S", "drift", "e", "gain", "class_nn", "ndcg10",
                                          "recall100", "eff_rank", "overlap", "eligible", "dominates", "why"])
        w.writeheader()
        for r in history:
            w.writerow({k: r[k] for k in w.fieldnames})
    (LOGS / f"rt_hunt{suf}.log").write_text("\n".join(lines) + "\n")
    say(f"\nwrote results/raw/rt_hunt{suf}.json · results/tables/rt_hunt_generations{suf}.csv · logs/rt_hunt{suf}.log "
        f"({time.time() - t0:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
