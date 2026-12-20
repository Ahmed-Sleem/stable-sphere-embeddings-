"""THE LEADERBOARD — our candidate against the whole baseline catalogue, including the project's own earlier methods.

WHY THIS EXISTS
  `RT_HUNT_RESULTS.md` compared the annealing arm only with the *plain same-recipe fine-tune*. The catalogue
  (the catalogue in `results/tables/rt_leaderboard.csv`) and the project's own slate say that is not the bar: a candidate has
  to beat B00 (raw sphere), the cheap post-hoc comparators (B10 centring, B11 whitening, B12 all-but-the-top,
  B39 coordinate standardisation), the training-time comparators (B30 rank reduction, B31 relational
  distillation, B32 VICReg-style, B34 EMA) **and** the methods this project reported earlier —
  `combo`, `spex`, `spex_rel`, `spex_h1`, whose head-training arms are reused unchanged from
  `probes/spex_kaggle.py` (`arm_slate()` / `apply_arm()`), exactly as `probes/realtext_lab.py` does.

WHAT IS HELD FIXED (the fairness contract)
  - **Encoder budget:** every fine-tune takes 6,400 sample-passes (200 steps × batch 32), same data, same
    seeds. No early stopping as a mechanism. `B00_pretrained` is the zero-pass limit and is reported, not
    ranked (zero run variance by construction).
  - **Second-stage budget:** the earlier head arms are *charged separately* and are identical whether they
    sit on our encoder or on the baseline encoder, so within-arm comparisons are like-for-like. Their cost is
    reported in the log (heads × steps), never hidden.
  - **Metrics:** one path for every row — `R.quality`, `R.retrieval_metrics`, `R.arm_pair_stats`; the
    linear-extension rule for queries is the GPU runner's own (`R.fit_linear_extension` on anchors only).
  - **Seeds/corpora:** search = agnews + trec, seeds 11–13; holdout = reuters, seeds 15–16, untouched by the
    ranking and run at the end on the top rows only.
  - **Guards (the eligibility rule, re-derived here):** PIP gain ≥ 5 %, class-NN drop ≤ .03, nDCG within 1 %, effective
    rank ≥ 75 % of the reference row.

USAGE  python3 probes/rt_leaderboard.py [--stage search|holdout|both]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

import rt_engine as E                                                          # noqa: E402
import rt_campaign as C                                                        # noqa: E402

OUT = ROOT / "results"
D_ARM = 128                     # the earlier slate's width (realtext_lab.D_ARM), frozen
BOOT_SEED, N_BOOT = 11, 4000

# ---- the encoder family: one fine-tune recipe per row, all at 6,400 sample-passes -----------------------
ENCODERS = [
    ("B00_pretrained", None),                                     # zero passes, reported not ranked
    ("B00_sup_plain", E.Cfg(sup=1)),
    ("ours_anneal", E.Cfg(sup=1, temp=0.30, temp_end=0.005, sched="cos")),
    ("ours_anneal_lr6", E.Cfg(sup=1, lr=6e-4, temp=0.30, temp_end=0.002, sched="cos")),
    ("B30_rank_reg", E.Cfg(sup=1, clip_r=128)),                   # training-time rank reduction
    ("B31_relational", E.Cfg(sup=1, gram_w=0.5)),                 # RKD-style distillation to frozen Gram
    ("B32_vicreg", E.Cfg(sup=1, cov_reg=0.5)),                    # VICReg-style variance/covariance
    ("B34_ema", E.Cfg(sup=1, ema=0.99)),                          # checkpoint averaging
]
OURS = {"ours_anneal", "ours_anneal_lr6"}

# ---- the second-stage family: the catalogue's cheap comparators + the project's own arms -------------------
POST = [("raw", "raw"), ("B10_centering", "centering"), ("B11_whiten", "whiten"),
        ("B12_abtt4", "abtt4"), ("B12_abtt8", "abtt8"), ("B39_standardise", "standardise"),
        ("B11b_clip128", "clip128")]
PUBLISHED_ARMS = ["combo", "spex_b1", "spex_rel", "spex_h1", "raw_pca", "spectral_r", "gauge_rot", "gauge_perm"]


def centering(Z):
    Zc = Z - Z.mean(0, keepdims=True)
    return E._rnorm(Zc)


def embed(R, name, Zin, seed):
    """One second-stage row applied to one run's anchor/query embeddings."""
    var, kind = name
    if kind == "centering":
        return centering(Zin)
    if kind in ("raw", "whiten", "standardise", "abtt4", "abtt8", "clip128"):
        return E.apply_post(Zin, kind)
    arm = {a.name: a for a in R.arm_slate()}[kind]
    return R.apply_arm(Zin, arm, d=D_ARM, seed=seed)


def one_row(R, F, Xa, Xq, name, seed):
    Za = embed(R, name, Xa, seed)
    Wf, res, cos = R.fit_linear_extension(E._rnorm(Xa), Za)
    Zq = E._rnorm(np.hstack([E._rnorm(Xq), np.ones((Xq.shape[0], 1))]) @ Wf)
    return Za, Zq, {"linear_residual": res, "extension_cos": cos}


def measure_encoder(R, feats, corpora, seeds, enc_name, cfg, arms) -> dict:
    """All second-stage rows for one encoder, pooled over corpora (each corpus scored separately first)."""
    per_arm: dict[str, dict[str, list]] = {a[0]: {"S": [], "cnn": [], "ndcg": [], "r100": [], "rank": [],
                                                  "gramsd": [], "hub": [], "jacc": []} for a in arms}
    enc_drift: list[float] = []
    for c in corpora:
        F = feats[c]
        ay, qy = F["ay"], F["qy"]
        G_ref = R.gram(F["anchor"])
        G_lab = None
        runs = []
        for s in seeds:
            if cfg is None:                                # B00_pretrained: identical runs, no fine-tune
                Za = E._rnorm(F["anchor"])
                Zq = E._rnorm(F["query"])
            else:
                W, b = E.finetune(F["train"], s, cfg, y=F["ty"])
                Za = E._rnorm(F["anchor"] @ W + b)
                Zq = E._rnorm(F["query"] @ W + b)
            enc_drift.append(float(1.0 - float(np.mean(np.sum(Za * F["anchor"], axis=1)))))
            runs.append((s, Za, Zq))
        for a in arms:
            Zs, Qs = [], []
            for s, Za, Zq in runs:
                Za2, Zq2, _ = one_row(R, F, Za, Zq, a, s)
                Zs.append(Za2)
                Qs.append(Zq2)
            Gs = [R.gram(Z) for Z in Zs]
            st = R.arm_pair_stats(Gs, G_ref)
            q = [R.quality(Z, ay, G_ref) for Z in Zs]
            rt = [R.retrieval_metrics(Zq2, Z, qy, ay) for Z, Zq2 in zip(Zs, Qs)]
            d = per_arm[a[0]]
            d["S"].append(st["pip_mean"])
            d["jacc"].append(st["jaccard@10_mean"])
            d["cnn"].append(float(np.mean([x["class_nn_purity"] for x in q])))
            d["rank"].append(float(np.mean([x["effective_rank"] for x in q])))
            d["gramsd"].append(float(np.mean([x["gram_offdiag_std"] for x in q])))
            d["hub"].append(float(np.mean([x["hubness_skew@10"] for x in q])))
            d["ndcg"].append(float(np.mean([x["ndcg@10"] for x in rt])))
            d["r100"].append(float(np.mean([x["recall@100"] for x in rt])))
    return {"encoder": enc_name,
            "rows": {k: {m: float(np.mean(v)) for m, v in d.items()} | {"drift": float(np.mean(enc_drift))}
                     for k, d in per_arm.items()}}


def sound(row, ref) -> tuple[bool, list[str]]:
    """No hidden price: accuracy, nDCG and effective rank all non-inferior to the reference row."""
    bad = []
    if ref["cnn"] - row["cnn"] > C.THRESH["max_classnn_drop"]:
        bad.append(f"class-NN {row['cnn']:.3f} vs {ref['cnn']:.3f}")
    if row["ndcg"] < ref["ndcg"] * (1 - C.THRESH["max_rel_ndcg_drop"]):
        bad.append(f"nDCG {row['ndcg']:.3f} vs {ref['ndcg']:.3f}")
    if row["rank"] < C.THRESH["min_rank_frac"] * ref["rank"]:
        bad.append(f"rank {row['rank']:.0f} vs {ref['rank']:.0f}")
    return (not bad), bad


def boot_delta(a: list[float], b: list[float]) -> tuple[float, float, float]:
    """Paired bootstrap over corpus units of mean(a) - mean(b)."""
    d = np.array(a, float) - np.array(b, float)
    rng = np.random.default_rng(BOOT_SEED)
    bs = [float(np.mean(rng.choice(d, len(d), replace=True))) for _ in range(N_BOOT)]
    return float(np.mean(d)), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def run_stage(R, feats, corpora, seeds, tag) -> dict:
    cache = ROOT / "results" / "cache" / f"rt_leaderboard_{tag}.json"
    if cache.exists():
        print(f"  [{tag}] reusing {cache.relative_to(ROOT)}", flush=True)
        return json.loads(cache.read_text())
    arms = POST + [(a, a) for a in PUBLISHED_ARMS]
    out = {}
    for enc, cfg in ENCODERS:
        t0 = time.time()
        out[enc] = measure_encoder(R, feats, corpora, seeds, enc, cfg, arms)
        best = min(out[enc]["rows"].items(), key=lambda kv: kv[1]["S"])
        print(f"  [{tag}] {enc:18s} best row {best[0]:15s} PIP {best[1]['S']:.4f} "
              f"(raw PIP {out[enc]['rows']['raw']['S']:.4f})  {time.time() - t0:5.1f}s", flush=True)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(out, indent=1, default=float) + "\n")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=("search", "holdout", "both"), default="both")
    args = ap.parse_args(argv)
    R = E.load_runner()
    feats = {c: E.corpus_features(c) for c in E.CORPORA}
    conf = json.loads((OUT / "json" / "rt_confound.json").read_text())
    coef = np.array(conf["fit_drift_contrast"]["coef"], float)
    sd = float(conf["surface_resid_sd"])

    lines: list[str] = []

    def say(m):
        print(m, flush=True)
        lines.append(m)

    t0 = time.time()
    say(f"LEADERBOARD · encoders at 6,400 sample-passes each · second-stage slate {len(POST) + len(PUBLISHED_ARMS)} "
        f"rows · width {D_ARM} · guards {C.THRESH}")
    say("second-stage rows: " + ", ".join([a[0] for a in POST] + PUBLISHED_ARMS))
    corpora_s = ("agnews", "trec")
    say(f"\n[search] {list(corpora_s)} seeds (11,12,13)")
    search = run_stage(R, feats, corpora_s, (11, 12, 13), "search")

    # ---- flatten, score, rank ---------------------------------------------------------------------------
    flat = []
    for enc, d in search.items():
        for arm, r in d["rows"].items():
            if arm == "raw" and r["drift"] > 1e-6:
                x = np.array([1.0, np.log10(r["drift"]), np.log10(max(r["gramsd"], 1e-9))])
                resid = float(np.log10(max(r["S"], 1e-12)) - x @ coef)
            else:
                resid = None                      # the surface is calibrated on raw geometry only
            flat.append({"encoder": enc, "arm": arm, "ours": enc in OURS, **r, "resid": resid})
    ref = next(f for f in flat if f["encoder"] == "B00_sup_plain" and f["arm"] == "raw")
    for f in flat:
        f["sound"], f["why"] = sound(f, ref)
        f["gain"] = (ref["S"] - f["S"]) / max(ref["S"], 1e-12)
        f["eligible"] = bool(f["sound"] and f["gain"] >= C.THRESH["min_gain"])
        # a row whose PIP is zero by construction (no fine-tune) or by collapse (whitening a single run drives
        # every run's Gram toward identity) is not a competitor: flag it, never rank it first
        f["limit"] = f["encoder"] == "B00_pretrained"
        f["collapse"] = bool(f["sound"] is False and f["cnn"] < ref["cnn"] - 0.20)
    flat.sort(key=lambda f: (f["limit"], not f["sound"], f["S"]))

    say(f"\nreference row (B00 plain fine-tune + raw): PIP {ref['S']:.4f} class-NN {ref['cnn']:.3f} "
        f"nDCG {ref['ndcg']:.3f} rank {ref['rank']:.0f}")
    say("\ntop 15 rows of the whole slate")
    say("  encoder            second stage    PIP     class-NN  nDCG   rank  resid   eligible")
    for f in flat[:15]:
        res = f"{f['resid']:+.3f}" if f["resid"] is not None else "  —  "
        say(f"  {f['encoder']:18s} {f['arm']:15s} {f['S']:.4f}  {f['cnn']:.3f}    {f['ndcg']:.3f}  "
            f"{f['rank']:4.0f}  {res}  "
            f"{'LIMIT (no fine-tune)' if f['limit'] else ('eligible' if f['eligible'] else ('COLLAPSE' if f['collapse'] else ('baseline (no gain)' if f['sound'] else 'unsound: ' + '; '.join(f['why']))))}")

    # best catalogue row (anything that is not ours) and best row overall
    cat = [f for f in flat if not f["ours"] and not f["limit"] and f["sound"]]
    best_cat = min(cat, key=lambda f: f["S"]) if cat else None
    ours = [f for f in flat if f["ours"] and f["sound"] and f["arm"] not in ("gauge_rot", "gauge_perm")]
    best_ours = min(ours, key=lambda f: f["S"]) if ours else None
    if best_cat is None:
        say("\nno catalogue row is sound (every one of them loses accuracy, nDCG or rank)")
    else:
        say(f"\nbest catalogue row : {best_cat['encoder']} + {best_cat['arm']}  PIP {best_cat['S']:.4f} "
            f"class-NN {best_cat['cnn']:.3f} nDCG {best_cat['ndcg']:.3f} rank {best_cat['rank']:.0f}")
    if best_ours:
        say(f"best ours row      : {best_ours['encoder']} + {best_ours['arm']}  PIP {best_ours['S']:.4f} "
            f"class-NN {best_ours['cnn']:.3f} nDCG {best_ours['ndcg']:.3f} rank {best_ours['rank']:.0f}")
        say(f"  → PIP {1 - best_ours['S'] / best_cat['S']:.0%} lower; class-NN "
            f"{best_ours['cnn'] - best_cat['cnn']:+.3f}; nDCG {best_ours['ndcg'] - best_cat['ndcg']:+.3f}")

    # like-for-like: ours vs the plain encoder under the *same* second-stage row
    say("\nlike-for-like at each second-stage row (ours_anneal vs B00_sup_plain, same post-processing)")
    per_arm = {}
    arms_all = POST + [(a, a) for a in PUBLISHED_ARMS]
    for arm in arms_all:
        a = search["ours_anneal"]["rows"][arm[0]]
        b = search["B00_sup_plain"]["rows"][arm[0]]
        per_arm[arm[0]] = {"ours": a, "base": b}
        say(f"  {arm[0]:15s} ours {a['S']:.4f} vs base {b['S']:.4f}  "
            f"Δ {a['S'] - b['S']:+.4f}  class-NN {a['cnn'] - b['cnn']:+.3f}  nDCG {a['ndcg'] - b['ndcg']:+.3f}")
    wins = sum(1 for v in per_arm.values() if v["ours"]["S"] < v["base"]["S"])
    say(f"  → ours has lower PIP in {wins}/{len(per_arm)} second-stage rows")
    dd, lo, hi = boot_delta([v["ours"]["S"] for v in per_arm.values()],
                            [v["base"]["S"] for v in per_arm.values()])
    say(f"  → pooled ΔPIP over rows {dd:+.4f} [{lo:+.4f}, {hi:+.4f}] "
        f"({'excludes' if lo * hi > 0 else 'includes'} 0)")

    payload = {"stage": args.stage, "reference": ref, "rows": flat, "best_catalogue": best_cat,
               "best_ours": best_ours, "like_for_like": per_arm,
               "pooled_delta": {"mean": dd, "lo": lo, "hi": hi, "wins": wins, "n": len(per_arm)},
               "encoders": {k: v["rows"] for k, v in search.items()}, "wall_s": None}

    # ---- holdout on the leaders only --------------------------------------------------------------------
    if args.stage in ("holdout", "both"):
        say(f"\n[holdout] reuters seeds (15,16) — never used for ranking")
        lead = [f for f in (best_cat, best_ours) if f]
        seen = {(f["encoder"], f["arm"]) for f in lead}
        for enc in sorted(OURS):
            if (enc, "raw") not in seen:
                lead.append({"encoder": enc, "arm": "raw"})
        rows = []
        for f in lead:
            want = (f["arm"], f["arm"])
            hb = measure_encoder(R, feats, ("reuters",), (15, 16), f["encoder"],
                                 dict(ENCODERS)[f["encoder"]], [want])
            r = hb["rows"][f["arm"]]
            rows.append({"encoder": f["encoder"], "arm": f["arm"], **r})
            ok, why = sound(r, rows[0]) if rows else (True, [])
            say(f"  {f['encoder']:18s} + {f['arm']:15s} PIP {r['S']:.4f}  class-NN {r['cnn']:.3f} "
                f"nDCG {r['ndcg']:.3f}  rank {r['rank']:.0f}  {'sound' if ok else 'UNSOUND: ' + '; '.join(why)}")
        payload["holdout"] = rows

    payload["wall_s"] = round(time.time() - t0, 1)
    (OUT / "json").mkdir(parents=True, exist_ok=True)
    (OUT / "csv").mkdir(parents=True, exist_ok=True)
    (OUT / "json" / "rt_leaderboard.json").write_text(json.dumps(payload, indent=1, default=float) + "\n")
    with (OUT / "csv" / "rt_leaderboard.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["encoder", "arm", "ours", "S", "cnn", "ndcg", "r100", "rank",
                                          "gramsd", "hub", "jacc", "drift", "resid", "eligible", "why"])
        w.writeheader()
        for r in flat:
            w.writerow({k: r.get(k) for k in w.fieldnames})
    (ROOT / "logs").mkdir(exist_ok=True)
    (ROOT / "logs" / "rt_leaderboard.log").write_text("\n".join(lines) + "\n")
    say(f"\nwrote results/raw/rt_leaderboard.json · results/tables/rt_leaderboard.csv "
        f"· logs/rt_leaderboard.log ({time.time() - t0:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
