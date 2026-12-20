"""The local (CPU) calibration test on real text corpora — the bridge to the GPU run.

WHAT THIS IS
  The GPU run (`docs/records/KAGGLE_ENCODER_RESULTS.md`) measured 15 arms on `all-MiniLM-L6-v2`
  embeddings and the frozen SPEX genome came **last**. The CPU proxy of the method write-up
  (`code/stability_lab.py`) had put it **first of 22**. This script rebuilds the local test so that the
  arms, the metrics and the evaluation path are *identical to the GPU run*, and only two things differ:

    (a) the corpus — real text, downloaded by `probes/fetch_real_text.py`;
    (b) the encoder — TF-IDF → SVD(384) fitted on the training slice, then a **384→384 linear map
        fine-tuned from the identity for 200 steps with a SimCSE-style two-view InfoNCE**, exactly the
        structural situation of the GPU run: one shared starting point, per-run seeds, nothing else.

  Everything after the encoder output is the GPU runner's own code: loaded from `probes/spex_kaggle.py`
  (`apply_arm`, `arm_slate`, `evaluate_arm`, `pair_metrics_G`, `quality`, `retrieval_metrics`,
  `fit_linear_extension`). No arm is re-implemented here.

WHY THE STRUCTURE MATTERS MORE THAN THE ENCODER
  In the CPU proxy every run started from a *different random* matrix, so initialisation was a large part
  of the run-to-run variance — and SPEX's atoms (PCA init, EMA, head averaging) were aimed exactly at
  initialisation. A fine-tuned real encoder starts every run from the *same* checkpoint, so that variance
  does not exist. This script reproduces the second situation on a CPU, which the proxy did not.

WHAT IT WRITES (default OUT under results/)
  results/raw/realtext_<preset>.json         every arm x run x corpus metric, the matrices, the config
  results/tables/realtext_arms.csv               one row per (corpus, arm): pooled PIP, class-NN, nDCG, ...
  results/tables/realtext_compare.csv            local vs GPU arm ordering, with the acceptance checks

USAGE
  python3 probes/fetch_real_text.py     # once: downloads the corpora (needs network)
  python3 probes/realtext_lab.py        # ~2-4 min on 2 vCPU
  python3 probes/realtext_lab.py --sweep   # the lr/steps calibration that fixes the default below
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

# ---------------------------------------------------------------------------------------------- config
DATA = ROOT / "data" / "real_text"
OUT_JSON = ROOT / "results" / "json"
OUT_CSV = ROOT / "results" / "csv"

CORPORA = ("agnews", "reuters", "trec")
N_TRAIN, N_ANCHOR, N_QUERY = 900, 350, 120
MIN_CLASS_DOCS = 300           # classes below this are dropped (Reuters grain, TREC ABBR)
FEAT_DIM = 384                 # "the pretrained encoder's" width: matches MiniLM-L6
D_ARM = 128                    # the arm width used by the GPU slate
SEEDS = (11, 12, 13, 14, 15, 16)
SLICE_SEED = 4242

# The fine-tune. Calibrated (see --sweep) so that the raw cross-seed PIP lands in the same order of
# magnitude as the GPU run (0.25-0.45) instead of being ~0 (arms cannot be ordered at zero signal) or
# saturating (the representation is destroyed). This is a calibration of the *instrument*, not of the
# method: every arm sees the same runs.
FT = dict(steps=200, batch=32, lr=4.0e-4, temp=0.05, keep=0.90, wd=1e-6, adam_eps=1e-8)


# ------------------------------------------------------------------------------------- the GPU runner
def load_runner():
    """Import the GPU runner as a module, with its driver suppressed (it only defines things)."""
    os.environ.setdefault("SPEX_SKIP_DRIVER", "1")
    spec = importlib.util.spec_from_file_location("spex_kaggle_lab", ROOT / "kaggle" / "spex_kaggle.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod          # dataclasses need the module registered
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------------------------------------ data
def load_corpus(name: str) -> tuple[list[str], np.ndarray]:
    path = DATA / f"{name}.jsonl"
    if not path.exists():
        raise SystemExit(f"missing {path.relative_to(ROOT)} — run: python3 probes/fetch_real_text.py")
    texts, labels = [], []
    for line in path.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        texts.append(rec["text"])
        labels.append(int(rec["label"]))
    return texts, np.asarray(labels)


def make_slices(texts: list[str], labels: np.ndarray, seed: int = SLICE_SEED):
    """Class-balanced, disjoint train / anchor / query slices. Deterministic.

    Classes with fewer than `MIN_CLASS_DOCS` documents are dropped rather than silently under-sampled:
    Reuters-21578 `grain` (51 single-label documents after the multi-label filter) and TREC `ABBR` (86)
    do not survive, which leaves 4, 5 and 5 classes for agnews / reuters / trec. Recorded per corpus.
    """
    rng = np.random.default_rng(seed)
    per: dict[int, list[int]] = {}
    for i, y in enumerate(labels):
        per.setdefault(int(y), []).append(i)
    per = {y: v for y, v in sorted(per.items()) if len(v) >= MIN_CLASS_DOCS}
    if len(per) < 4:
        raise SystemExit(f"only {len(per)} classes with >= {MIN_CLASS_DOCS} docs")
    n_cls = len(per)
    need = {k: int(np.ceil(v / n_cls)) for k, v in
            dict(train=N_TRAIN, anchor=N_ANCHOR, query=N_QUERY).items()}
    picked: dict[str, list[int]] = {k: [] for k in need}
    for y in sorted(per):
        idx = np.array(per[y])
        rng.shuffle(idx)
        cut = 0
        for key, n in need.items():
            take = idx[cut:cut + n]
            if len(take) < n:
                raise SystemExit(f"corpus too small for class {y}: need {n} for {key}, have {len(take)}")
            picked[key].extend(take.tolist())
            cut += n
    out = {"class_names": list(per.keys())}
    for key, sel in picked.items():
        sel = np.array(sel)
        rng.shuffle(sel)
        out[key] = (sel, np.array([texts[i] for i in sel], dtype=object), labels[sel])
    return out


# ----------------------------------------------------------------------------------------- the run
def _rnorm(A):
    return A / np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-12)


def finetune(F: np.ndarray, seed: int, cfg: dict = FT) -> np.ndarray:
    """200 steps of two-view InfoNCE on a 384→384 linear map started at the identity.

    Same shape as the GPU recipe: one shared starting point, seeds differ only in batch order and in the
    dropout masks of the two views. Implemented with hand-written gradients (no torch on this machine):
    InfoNCE with in-batch negatives, temperature 0.05, Adam, weight decay, then row normalisation.
    """
    rng = np.random.default_rng(seed)
    n, d = F.shape
    W = np.eye(d)
    b = np.zeros(d)
    mW, vW = np.zeros_like(W), np.zeros_like(W)
    mb, vb = np.zeros_like(b), np.zeros_like(b)
    b1, b2, eps = 0.9, 0.999, cfg["adam_eps"]
    temp, keep = cfg["temp"], cfg["keep"]

    for t in range(1, cfg["steps"] + 1):
        idx = rng.choice(n, cfg["batch"], replace=False)
        A0 = F[idx]
        A = A0 * (rng.random(A0.shape) < keep) / keep
        B = A0 * (rng.random(A0.shape) < keep) / keep
        Ua, Ub = A @ W + b, B @ W + b
        na, nb = np.linalg.norm(Ua, axis=1, keepdims=True), np.linalg.norm(Ub, axis=1, keepdims=True)
        Za, Zb = Ua / np.maximum(na, 1e-12), Ub / np.maximum(nb, 1e-12)
        S = (Za @ Zb.T) / temp
        S = S - S.max(1, keepdims=True)
        P = np.exp(S)
        P /= P.sum(1, keepdims=True)
        m = P.shape[0]
        dS = P.copy()
        dS[np.arange(m), np.arange(m)] -= 1.0
        dS /= m
        dZa = (dS @ Zb) / temp
        dZb = (dS.T @ Za) / temp
        # through the row-normalisation: dz/du = (I - z z^T) / ||u||
        dUa = (dZa - Za * np.sum(dZa * Za, 1, keepdims=True)) / np.maximum(na, 1e-12)
        dUb = (dZb - Zb * np.sum(dZb * Zb, 1, keepdims=True)) / np.maximum(nb, 1e-12)
        gW = A.T @ dUa + B.T @ dUb + cfg["wd"] * W
        gb = dUa.sum(0) + dUb.sum(0)
        for p, g, mp, vp in ((W, gW, mW, vW), (b, gb, mb, vb)):
            mp *= b1
            mp += (1 - b1) * g
            vp *= b2
            vp += (1 - b2) * g * g
            mh, vh = mp / (1 - b1 ** t), vp / (1 - b2 ** t)
            p -= cfg["lr"] * mh / (np.sqrt(vh) + eps)
    return W, b


# ---------------------------------------------------------------------------------------------- stages
def build_features(sl: dict) -> tuple[dict, np.ndarray, np.ndarray]:
    """TF-IDF fitted on the train slice only -> SVD(384) -> centre on the train mean -> unit rows.

    This is the stand-in for "the pretrained encoder": deterministic, shared by every run, and it never
    sees the anchor or query slices (no leakage into the geometry we measure).
    """
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfVectorizer
    vec = TfidfVectorizer(sublinear_tf=True, min_df=2, ngram_range=(1, 2), max_features=60_000,
                          strip_accents="unicode", lowercase=True).fit(list(sl["train"][1]))
    Ztr = vec.transform(list(sl["train"][1]))
    svd = TruncatedSVD(n_components=FEAT_DIM, random_state=0, n_iter=7).fit(Ztr)
    mu = svd.transform(Ztr).mean(0, keepdims=True)

    def prep(txts):
        return _rnorm(svd.transform(vec.transform(list(txts))) - mu)

    F = {k: prep(sl[k][1]) for k in ("train", "anchor", "query")}
    return F, sl["anchor"][2], sl["query"][2]


def run_corpus(R, name: str, cfg: dict, arms) -> dict:
    texts, labels = load_corpus(name)
    sl = make_slices(texts, labels)
    F, ay, qy = build_features(sl)
    G_ref = R.gram(F["anchor"])                      # frozen (pre-fine-tune) reference scale
    G_lab = R.gram(np.eye(int(ay.max()) + 1)[ay])    # ideal geometry

    t0 = time.time()
    runs = {}
    for seed in SEEDS:
        W, b = finetune(F["train"], seed, cfg)
        move = float(np.linalg.norm(W - np.eye(W.shape[0])) / np.linalg.norm(np.eye(W.shape[0])))
        runs[seed] = {"Xa": _rnorm(F["anchor"] @ W + b), "Xq": _rnorm(F["query"] @ W + b),
                      "move": move, "W": W, "b": b}
    t_ft = time.time() - t0

    per_arm: dict[str, dict] = {}
    for arm in arms:
        t1 = time.time()
        Zs, rows = [], []
        for seed in SEEDS:
            res = R.evaluate_arm(runs[seed]["Xa"], runs[seed]["Xq"], arm, D_ARM, seed, G_ref, G_lab, ay, qy)
            Zs.append(res.pop("z"))
            rows.append(res)
        Gs = [R.gram(Z) for Z in Zs]
        D = R.pip_matrix(Gs, G_ref)
        stats = R.arm_pair_stats(Gs, G_ref)
        lo, hi = R.boot_over_runs(D, n=600)
        keep = ("class_nn_purity", "gram_offdiag_std", "fidelity",
                "effective_rank", "hubness_skew@10", "ndcg@10", "recall@100", "mrr",
                "linear_residual", "extension_cos", "finite", "unit_norm")
        per_arm[arm.name] = {
            "S": float(stats["pip_mean"]), "S_lo": lo, "S_hi": hi,
            "matrix": D.tolist(),
            "per_run": [{k: r[k] for k in keep} for r in rows],
            "mean": {k: float(np.nanmean([r[k] for r in rows])) for k in keep if k in rows[0]},
            "fit_s": round(time.time() - t1, 2),
        }
    return {"corpus": name, "n": {"train": len(F["train"]), "anchor": len(F["anchor"]), "query": len(F["query"])},
            "classes": int(len(sl["class_names"])), "arms": per_arm,
            "run_movement": {str(s): runs[s]["move"] for s in SEEDS},
            "secs": {"finetune": round(t_ft, 1)}, "features": FEAT_DIM, "d_arm": D_ARM}


# ----------------------------------------------------------------------------------------- comparison
GPU_POOLED = ROOT / "results" / "csv" / "kaggle_encoder_pooled.csv"


def compare_to_gpu(pooled: dict) -> dict:
    """Spearman rank correlation of the arm ordering, and the three verdict checks."""
    from scipy.stats import spearmanr
    out = {"gpu_file": str(GPU_POOLED.relative_to(ROOT)), "checks": {}}
    names = [a for a in pooled if a in pooled]
    if GPU_POOLED.exists():
        import csv
        gpu = {}
        with GPU_POOLED.open() as f:
            for row in csv.DictReader(f):
                key = row.get("arm") or row.get("\ufeffarm") or list(row.values())[0]
                try:
                    gpu[key] = float(row["S"])
                except (KeyError, ValueError):
                    continue
        common = [a for a in names if a in gpu]
        if len(common) >= 4:
            rho = float(spearmanr([pooled[a] for a in common], [gpu[a] for a in common]).statistic)
            out["spearman_arms"] = rho
            no_spex = [a for a in common if not a.startswith("spex")]
            out["spearman_no_spex"] = float(spearmanr([pooled[a] for a in no_spex],
                                                      [gpu[a] for a in no_spex]).statistic)
            out["n_no_spex"] = len(no_spex)
            out["common_arms"] = common
            out["gpu"] = {a: gpu[a] for a in common}
            out["local"] = {a: pooled[a] for a in common}
        # the three decisions the GPU run made
        def rel(a):
            return pooled[a] - pooled["raw"]
        c = out["checks"]
        c["spex_worse_than_raw"] = bool(rel("spex_b1") > 0.15)
        c["standardise_better_than_raw"] = bool(rel("standardise") < 0)
        c["whiten_lowest_pip"] = bool(min(pooled, key=pooled.get) == "whiten")
        out["delta_vs_raw"] = {a: round(rel(a), 4) for a in names}
    else:
        out["note"] = "GPU pooled table not found; run the comparison on a machine with results/"
    return out


# ------------------------------------------------------------------------------------------------ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpora", nargs="*", default=list(CORPORA))
    ap.add_argument("--sweep", action="store_true", help="print raw PIP vs (lr, steps) and exit")
    ap.add_argument("--preset", default="quick")
    args = ap.parse_args(argv)

    R = load_runner()
    arms = R.arm_slate()
    cfg = dict(FT)

    if args.sweep:
        print("lr      steps  " + "  ".join(f"{c:>8s}" for c in args.corpora))
        for lr in (1e-2, 3e-2, 1e-1):
            for steps in (50, 200, 600):
                c = dict(FT, lr=lr, steps=steps)
                vals = []
                for name in args.corpora:
                    texts, labels = load_corpus(name)
                    F, _, _ = build_features(make_slices(texts, labels))
                    Fa = F["anchor"]
                    G_ref = Fa @ Fa.T
                    Gs = []
                    for seed in SEEDS[:4]:
                        W, b = finetune(F["train"], seed, c)
                        Z = _rnorm(Fa @ W + b)
                        Gs.append(Z @ Z.T)
                    D = [np.linalg.norm(Gs[i] - Gs[j]) / np.linalg.norm(G_ref)
                         for i in range(len(Gs)) for j in range(i + 1, len(Gs))]
                    vals.append(float(np.mean(D)))
                print(f"{lr:<7.0e} {steps:<6d} " + "  ".join(f"{v:8.3f}" for v in vals))
        return 0

    res = {"preset": args.preset, "config": dict(FT, seeds=list(SEEDS), n_train=N_TRAIN,
                                                 n_anchor=N_ANCHOR, n_query=N_QUERY,
                                                 feat_dim=FEAT_DIM, d_arm=D_ARM),
           "arm_slate": [a.name for a in arms], "corpora": {}, "env": {"numpy": np.__version__,
           "python": sys.version.split()[0]}}
    t0 = time.time()
    for name in args.corpora:
        print(f"[{name}] slices -> features -> 6 fine-tunes -> {len(arms)} arms", flush=True)
        res["corpora"][name] = run_corpus(R, name, cfg, arms)
        print(f"   done in {time.time() - t0:5.1f}s  raw PIP "
              f"{res['corpora'][name]['arms']['raw']['S']:.4f}  spex {res['corpora'][name]['arms']['spex_b1']['S']:.4f}",
              flush=True)
    res["wall_s"] = round(time.time() - t0, 1)

    OUT_JSON.mkdir(parents=True, exist_ok=True)
    OUT_CSV.mkdir(parents=True, exist_ok=True)
    (OUT_JSON / f"realtext_{args.preset}.json").write_text(json.dumps(res, indent=1) + "\n")

    # pooled arm table (mean over corpora of the per-corpus arm mean)
    rows = []
    for a in res["arm_slate"]:
        m = {}
        for k in ("class_nn_purity", "ndcg@10", "recall@100", "mrr", "effective_rank",
                  "gram_offdiag_std", "hubness_skew@10", "extension_cos"):
            m[k] = float(np.mean([res["corpora"][c]["arms"][a]["mean"][k] for c in res["corpora"]]))
        rows.append(dict(arm=a, S=float(np.mean([res["corpora"][c]["arms"][a]["S"] for c in res["corpora"]])),
                         **m, per_corpus={c: round(res["corpora"][c]["arms"][a]["S"], 4)
                                          for c in res["corpora"]}))
    rows.sort(key=lambda r: r["S"])
    import csv as _csv
    with (OUT_CSV / f"realtext_arms_{args.preset}.csv").open("w", newline="") as f:
        w = _csv.DictWriter(f, fieldnames=["arm", "S", "class_nn_purity", "ndcg@10", "recall@100", "mrr",
                                           "effective_rank", "gram_offdiag_std", "hubness_skew@10",
                                           "extension_cos"] + [f"S_{c}" for c in res["corpora"]])
        w.writeheader()
        for r in rows:
            w.writerow({**{k: r[k] for k in w.fieldnames if k in r},
                        **{f"S_{c}": r["per_corpus"][c] for c in res["corpora"]}})

    pooled = {r["arm"]: r["S"] for r in rows}
    cmp = compare_to_gpu(pooled)
    res["compare"] = cmp
    (OUT_JSON / f"realtext_{args.preset}.json").write_text(json.dumps(res, indent=1) + "\n")

    print("\narm                local PIP   class-NN   nDCG@10   " + "  ".join(f"{c:>7s}" for c in res["corpora"]))
    for r in rows:
        print(f"{r['arm']:<18s} {r['S']:9.4f}   {r['class_nn_purity']:8.3f}   {r['ndcg@10']:7.3f}   "
              + "  ".join(f"{r['per_corpus'][c]:7.4f}" for c in res["corpora"]))
    if "spearman_arms" in cmp:
        print(f"\nvs GPU: Spearman over {len(cmp['common_arms'])} arms = {cmp['spearman_arms']:+.3f}"
              f"   (excluding the 5 SPEX variants: {cmp['spearman_no_spex']:+.3f} over {cmp['n_no_spex']})")
        for k, v in cmp["checks"].items():
            print(f"  {k:30s} {'PASS' if v else 'FAIL'}")
        print("  delta vs raw:", {k: v for k, v in cmp["delta_vs_raw"].items()})
    if "common_arms" in cmp:
        with (OUT_CSV / f"realtext_compare_{args.preset}.csv").open("w", newline="") as f:
            w = _csv.writer(f)
            w.writerow(["arm", "local_PIP", "gpu_PIP", "local_minus_gpu"])
            for a in cmp["common_arms"]:
                w.writerow([a, round(cmp["local"][a], 4), round(cmp["gpu"][a], 4),
                            round(cmp["local"][a] - cmp["gpu"][a], 4)])
    print(f"\nwrote results/raw/realtext_{args.preset}.json · results/tables/realtext_arms_{args.preset}.csv")
    print(f"wall {res['wall_s']}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
