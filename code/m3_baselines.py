"""M3 — the complete baseline slate, measured on one frozen configuration and saved to files.

Every row is produced by the same engine (`stability_lab`), the same seeds (search 100-107), the same
metrics and the same budget (6 minibatch steps) unless the row *is* a budget comparison. Nothing here is
a candidate: this is the bar the campaign has to clear.

Rows and why each one exists
  B00  the M1 frozen generator (no optimisation)             anchor: ties this world to the archived one
  B01  raw training, fair budget                             the reference every gain is quoted against
  B02  raw, 2x budget                                        "just train longer"
  B03  raw, 6x budget                                        does compute alone fix it?
  B04  PCA (data-frame) initialisation                       well-known prior art; the strongest simple fix
  B05  shrinkage toward the data frame                        prior art (dataset-derived prior)
  B06  random-landmark projection (post)                      the dead landmark family, kept as a bar
  B07  central-landmark projection (post)                     same
  B08  standardised output, S32 (post)                       Timkey-style rogue-dimension fix
  B09  whitened output (post)                                full second-moment normalisation
  B10  spectral gate r=8 (post)                              hard bottleneck
  B11  Procrustes to the data frame (post)                   GAUGE CONTROL: PIP must not move
  B12  neuron sort by variance (post)                        GAUGE CONTROL: PIP must not move
  B13  EMA / SWA weight averaging (in-run)                   classic iterate averaging
  B14  two intra-run heads averaged (in-run)                  intra-run ensembling
  B15  full-batch training (batch = N)                        data-order noise removed
  B16  gradient accumulation over 2 microbatches (in-run)      variance reduction
  B17  fully deterministic (PCA init + fixed mask)            CEILING: randomness removed, not absorbed
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))

import stability_lab as L  # noqa: E402

CSV = ROOT / "results" / "csv"
JSON = ROOT / "results" / "json"
LOGS = ROOT / "logs"


class Tee:
    def __init__(self, path: Path):
        self.f = open(path, "w", encoding="utf-8")

    def write(self, s: str) -> None:
        sys.__stdout__.write(s)
        self.f.write(s)

    def flush(self) -> None:
        sys.__stdout__.flush()
        self.f.flush()


def landmark(B00_Z: np.ndarray, how: str, seed: int = 0, m: int = 6) -> np.ndarray:
    """Project onto the span of m anchor rows, then re-normalise. A post-process baseline."""
    if how == "central":
        c = B00_Z.mean(axis=0)
        idx = np.argsort(np.linalg.norm(B00_Z - c, axis=1))[:m]
    else:
        idx = np.random.default_rng(seed).choice(B00_Z.shape[0], m, replace=False)
    U, _, _ = np.linalg.svd(B00_Z[idx].T, full_matrices=False)
    Q = U[:, :m]
    return L.rnorm(B00_Z @ Q)


def m1_anchor(worlds: dict[str, L.World]) -> dict:
    """Reproduce the M1 frozen generator inside this metric pipeline."""
    from m1_two_tests import base_data, encode
    rows = []
    for fam, w in worlds.items():
        X, labels = base_data(fam)
        runs = [encode(X, s) for s in L.SEARCH_SEEDS]
        pairs = [L.pair_metrics(runs[i], runs[j], w.G_ref)
                 for i in range(len(runs)) for j in range(i + 1, len(runs))]
        qs = [L.quality(Z, labels, w.G_ref) for Z in runs]
        rows.append({"family": fam,
                     "pip": float(np.mean([p["pip"] for p in pairs])),
                     "rho": float(np.nanmean([p["rho"] for p in pairs])),
                     "jaccard@10": float(np.mean([p["jaccard@10"] for p in pairs])),
                     "overlap@10": float(np.mean([p["overlap@10"] for p in pairs])),
                     "class_nn_purity": float(np.mean([q["class_nn_purity"] for q in qs])),
                     "fidelity": float(np.mean([q["fidelity"] for q in qs])),
                     "effective_rank": float(np.mean([q["effective_rank"] for q in qs])),
                     "hubness_skew@10": float(np.mean([q["hubness_skew@10"] for q in qs]))})
    return {"method": "B00_m1_anchor", "atoms": ["frozen M1 generator, no optimisation"], "rows": rows}


def baseline_slate(base: L.Genome | None = None) -> list:
    """The 21-row baseline catalogue as (name, genome-or-None, note).

    Module level so the ladder script reuses the exact definitions instead of copying them and
    drifting from the catalogue it is supposed to be testing against.
    """
    base = base or L.Genome(name="B01_raw", atoms=["train at the fair budget"])
    return [
        ("B00_m1_anchor", None, "frozen M1 generator (no optimisation)"),
        ("B01_raw", base, "minibatch SGD, 6 steps, eps 0.25"),
        ("B02_budget_2x", base.copy(name="B02_budget_2x", steps=12, atoms=["12 steps"]), "2x compute"),
        ("B03_budget_6x", base.copy(name="B03_budget_6x", steps=40, atoms=["40 steps"]), "6x compute"),
        ("B04_pca_init", base.copy(name="B04_pca_init", init="pca", atoms=["data-frame init"]),
         "start from the data's own frame"),
        ("B05_frame_shrink", base.copy(name="B05_frame_shrink", ridge_to_frame=0.2,
                                       atoms=["ridge toward data frame"]), "dataset-derived prior"),
        ("B06_landmark_random", None, "post: random-landmark projection (m=6)"),
        ("B07_landmark_central", None, "post: central-landmark projection (m=6)"),
        ("B08_standardise", base.copy(name="B08_standardise", post="standardise",
                                      atoms=["z-score dims, renormalise"]), "S32 variant"),
        ("B09_whiten", base.copy(name="B09_whiten", whiten=True, atoms=["whiten output"]),
         "second-moment normalisation"),
        ("B10_spectral_r8", base.copy(name="B10_spectral_r8", spectral_r=8,
                                      atoms=["keep top-8 components"]), "hard bottleneck"),
        ("B11_procrustes", base.copy(name="B11_procrustes", procrustes_frame=True,
                                     atoms=["align to data frame (rotation only)"]),
         "GAUGE CONTROL — PIP must not move"),
        ("B12_neuron_sort", base.copy(name="B12_neuron_sort", neuron_sort=True,
                                      atoms=["sort neurons by variance"]),
         "GAUGE CONTROL — PIP must not move"),
        ("B13_ema", base.copy(name="B13_ema", ema=0.7, atoms=["EMA of iterates"]), "SWA-style"),
        ("B14_heads2", base.copy(name="B14_heads2", heads=2, atoms=["2 heads averaged"]),
         "intra-run ensemble"),
        ("B15_fullbatch", base.copy(name="B15_fullbatch", batch=144, atoms=["full batch"]),
         "data-order noise removed"),
        ("B16_gradacc2", base.copy(name="B16_gradacc2", grad_accum=2,
                                   atoms=["2 microbatches averaged"]), "variance reduction"),
        ("B17_deterministic", base.copy(name="B17_deterministic", init="pca",
                                        deterministic_dropout=True,
                                        atoms=["PCA init + fixed mask"]),
         "CEILING — randomness removed, not absorbed"),
        ("B18_bag_init", base.copy(name="B18_bag_init", init="bag", atoms=["bagged data frame"]),
         "novel-ish prior: bootstrap-averaged frame"),
        ("B19_known_combo", base.copy(name="B19_known_combo", init="pca", ema=0.8,
                                      atoms=["PCA init + EMA weights"]),
         "PRIOR-ART COMBINATION — the bar a novel method must beat"),
        ("B20_ceiling_floor", base.copy(name="B20_ceiling_floor", init="pca", batch=144,
                                        deterministic_dropout=True,
                                        atoms=["PCA init + full batch + fixed mask"]),
         "FLOOR — every seed source removed; what nothing can beat here"),
    ]


def main() -> None:
    LOGS.mkdir(exist_ok=True)
    CSV.mkdir(parents=True, exist_ok=True)
    JSON.mkdir(parents=True, exist_ok=True)
    tee = Tee(LOGS / "m3_baselines.log")
    sys.stdout = tee
    print("=" * 100)
    print("M3 — BASELINE SLATE (CPU proxy). Not encoder evidence. Blocked by A1 for any real claim.")
    print(f"numpy {np.__version__} · seeds {L.SEARCH_SEEDS[0]}-{L.SEARCH_SEEDS[-1]} "
          f"· budget {L.BUDGET_STEPS} steps · batch {L.BATCH} · eps {L.EPS}")
    print("=" * 100)

    worlds = {f: L.World(f) for f in L.FAMILIES}
    base = L.Genome(name="B01_raw", atoms=["train at the fair budget"])
    slate = baseline_slate(base)

    results = {}
    for name, g, note in slate:
        if name == "B00_m1_anchor":
            res = m1_anchor(worlds)
            summ = {k: float(np.mean([r[k] for r in res["rows"]])) for k in
                    ("pip", "rho", "jaccard@10", "overlap@10", "class_nn_purity", "fidelity",
                     "effective_rank", "hubness_skew@10")}
        elif name.startswith("B06") or name.startswith("B07"):
            rows = []
            for fam, w in worlds.items():
                raw = [w.run(s, base) for s in L.SEARCH_SEEDS]
                how = "random" if name.startswith("B06") else "central"
                runs = [landmark(Z, how, seed=0) for Z in raw]
                pairs = [L.pair_metrics(runs[i], runs[j], w.G_ref)
                         for i in range(len(runs)) for j in range(i + 1, len(runs))]
                qs = [L.quality(Z, w.labels, w.G_ref) for Z in runs]
                rows.append({"family": fam,
                             "pip": float(np.mean([p["pip"] for p in pairs])),
                             "rho": float(np.nanmean([p["rho"] for p in pairs])),
                             "jaccard@10": float(np.mean([p["jaccard@10"] for p in pairs])),
                             "overlap@10": float(np.mean([p["overlap@10"] for p in pairs])),
                             "class_nn_purity": float(np.mean([q["class_nn_purity"] for q in qs])),
                             "fidelity": float(np.mean([q["fidelity"] for q in qs])),
                             "effective_rank": float(np.mean([q["effective_rank"] for q in qs])),
                             "hubness_skew@10": float(np.mean([q["hubness_skew@10"] for q in qs]))})
            res = {"method": name, "atoms": [note], "rows": rows}
            summ = {k: float(np.mean([r[k] for r in rows])) for k in rows[0] if k != "family"}
        else:
            res = L.evaluate(g, worlds, floor=True)
            summ = L.summarise(res)
        results[name] = {"summary": summ, "rows": res["rows"], "note": note}
        print(f"\n{name:<22} {note}")
        print(f"  pip {summ['pip']:.4f} · rho {summ['rho']:.4f} · J@10 {summ['jaccard@10']:.4f} "
              f"· classNN {summ['class_nn_purity']:.4f} · fidelity {summ['fidelity']:.4f} "
              f"· rank {summ['effective_rank']:.2f} · hub {summ['hubness_skew@10']:.2f}"
              + (f" · W_paths {summ['w_paths']:.2e}" if "w_paths" in summ and
                 not np.isnan(summ.get("w_paths", float("nan"))) else ""))

    ref = results["B01_raw"]["summary"]
    best = min(r["summary"]["pip"] for r in results.values())
    print("\n" + "=" * 100)
    print(f"REFERENCE raw pip {ref['pip']:.4f} · best baseline pip {best:.4f} "
          f"({100 * (ref['pip'] - best) / ref['pip']:.1f}% below raw)")
    graded = [(n, r) for n, r in results.items() if n != "B00_m1_anchor"]
    graded.sort(key=lambda kv: kv[1]["summary"]["pip"])
    print(f"\n{'rank':<5}{'baseline':<22}{'pip':>8}{'vs raw':>9}{'rho':>8}{'J@10':>8}"
          f"{'classNN':>9}{'fidelity':>10}{'rank_eff':>10}")
    for i, (n, r) in enumerate(graded, 1):
        s = r["summary"]
        print(f"{i:<5}{n:<22}{s['pip']:>8.4f}{100 * (s['pip'] - ref['pip']) / ref['pip']:>8.1f}%"
              f"{s['rho']:>8.4f}{s['jaccard@10']:>8.4f}{s['class_nn_purity']:>9.4f}"
              f"{s['fidelity']:>10.4f}{s['effective_rank']:>10.2f}")

    order = [n for n, _ in graded] + ["B00_m1_anchor"]
    (JSON / "m3_baselines.json").write_text(json.dumps(
        {"config": {"budget_steps": L.BUDGET_STEPS, "batch": L.BATCH, "eps": L.EPS,
                    "seeds": list(L.SEARCH_SEEDS), "families": list(L.FAMILIES),
                    "numpy": np.__version__},
         "ranked": order, "results": results}, indent=1), encoding="utf-8")

    cols = ["method", "family", "pip", "rho", "jaccard@10", "overlap@10", "class_nn_purity",
            "fidelity", "effective_rank", "hubness_skew@10", "w_paths"]
    lines = [",".join(cols)]
    for n in order:
        for row in results[n]["rows"]:
            vals = [n] + [row.get("family", "")] + [
                (f"{row[k]:.10g}" if isinstance(row.get(k), (int, float)) else "") for k in cols[2:]]
            lines.append(",".join(vals))
    (CSV / "m3_baselines.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {CSV / 'm3_baselines.csv'} · {JSON / 'm3_baselines.json'} · {LOGS / 'm3_baselines.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
