"""Maturity suite for the spectrum-exchange method (SPEX).

The question this file answers is the one a reviewer asks: *does the gain survive when you change
everything that is not the method?* Five stress tests, all CPU proxy:

  A  data seed        5 independent draws of the three worlds (the method never sees the eval data)
  B  budget           2, 3, 6, 12 gradient passes — is this a cheap-budget artefact?
  C  size             72/144/288 samples, 10/20/40 input dimensions
  D  matched rank     a raw pipeline truncated to the method's own effective rank: is the gain just rank?
  E  scale            a scale-invariant stability ratio, so norm shrinkage cannot explain the win

Writes logs/m6_maturity.log · results/csv/m6_maturity.csv · results/json/m6_maturity.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
import stability_lab as L  # noqa: E402
from m4_campaign import Tee  # noqa: E402

CSV, JSON, LOGS = ROOT / "results" / "csv", ROOT / "results" / "json", ROOT / "logs"

# the method, fixed exactly as the cycle-4 campaign left it (no re-tuning per condition)
SPEX = dict(steps=1, heads=6, init="pca", ema=0.8, view_consistency=2.0,
            gram_clip=10, spectrum_mode="frame", gram_power=1.0)
CYCLE1 = dict(steps=1, heads=6, init="pca", ema=0.8, view_consistency=2.0)
COMBO = dict(steps=6, init="pca", ema=0.8)
PCA = dict(steps=6, init="pca")


def eval_genome(kw: dict, name: str, seeds, floor: bool = False) -> dict:
    worlds = {f: L.World(f) for f in L.FAMILIES}
    g = L.Genome(name=name, **kw)
    return L.summarise(L.evaluate(g, worlds, seeds=seeds, floor=floor))


def rel_pip(kw: dict, name: str, seeds) -> float:
    """Scale-invariant PIP: ||Ga - Gb|| / mean(||Ga||, ||Gb||). Guards against norm shrinkage."""
    worlds = {f: L.World(f) for f in L.FAMILIES}
    g = L.Genome(name=name, **kw)
    vals = []
    for w in worlds.values():
        Zs = [w.run(s, g) for s in seeds]
        Gs = [L.gram(Z) for Z in Zs]
        vals += [float(np.linalg.norm(Gs[i] - Gs[j]) /
                       (0.5 * (np.linalg.norm(Gs[i]) + np.linalg.norm(Gs[j]))))
                 for i in range(len(Gs)) for j in range(i + 1, len(Gs))]
    return float(np.mean(vals))


def main() -> None:
    tee = Tee(LOGS / "m6_maturity.log")
    sys.stdout = tee
    print("=" * 104)
    print("MATURITY SUITE — spectrum exchange (SPEX) under five changes that are not the method")
    print(f"numpy {np.__version__} · CPU proxy · not encoder evidence")
    print("=" * 104)
    out: list[dict] = []
    N0, D0, S0 = L.N, L.D_IN, L.DATA_SEED

    # ---------------------------------------------------------------- A. data seed
    print("\nA. DATA SEED — five independent draws of the three worlds (search seeds 100-107)")
    print(f"{'data seed':<11}{'raw':>8}{'pca':>8}{'combo':>8}{'cycle-1':>9}{'SPEX':>8}{'vs combo':>10}"
          f"{'rmin':>7}{'classNN':>9}")
    for ds in (31, 41, 51, 61, 71):
        L.DATA_SEED = ds
        r = eval_genome({}, "raw", L.SEARCH_SEEDS)
        p = eval_genome(PCA, "pca", L.SEARCH_SEEDS)
        c = eval_genome(COMBO, "combo", L.SEARCH_SEEDS)
        c1 = eval_genome(CYCLE1, "cycle1", L.SEARCH_SEEDS)
        m = eval_genome(SPEX, "spex", L.SEARCH_SEEDS, floor=False)
        print(f"{ds:<11}{r['pip']:>8.4f}{p['pip']:>8.4f}{c['pip']:>8.4f}{c1['pip']:>9.4f}"
              f"{m['pip']:>8.4f}{100 * (c['pip'] - m['pip']) / c['pip']:>9.1f}%"
              f"{m['rank_min_family']:>7.2f}{m['class_nn_purity']:>9.4f}")
        out.append({"test": "data_seed", "condition": str(ds), "raw": r["pip"], "pca": p["pip"],
                    "combo": c["pip"], "cycle1": c1["pip"], "spex": m["pip"],
                    "gain_vs_combo": (c["pip"] - m["pip"]) / c["pip"],
                    "rank_min": m["rank_min_family"], "class_nn": m["class_nn_purity"],
                    "fidelity": m["fidelity"]})
    L.DATA_SEED = S0

    # ---------------------------------------------------------------- B. budget
    print("\nB. BUDGET — total gradient passes (heads are paid for: heads x steps = budget)")
    print(f"{'budget':<11}{'heads':>7}{'raw':>8}{'combo':>8}{'SPEX':>8}{'vs combo':>10}{'rmin':>7}")
    for budget in (2, 3, 6, 12):
        heads = min(6, budget)
        steps = max(1, budget // heads)
        r = eval_genome(dict(steps=budget, init="seed"), "raw", L.SEARCH_SEEDS)
        c = eval_genome(dict(steps=budget, init="pca", ema=0.8), "combo", L.SEARCH_SEEDS)
        m = eval_genome({**SPEX, "heads": heads, "steps": steps}, "spex", L.SEARCH_SEEDS)
        print(f"{budget:<11}{heads:>7}{r['pip']:>8.4f}{c['pip']:>8.4f}{m['pip']:>8.4f}"
              f"{100 * (c['pip'] - m['pip']) / c['pip']:>9.1f}%{m['rank_min_family']:>7.2f}")
        out.append({"test": "budget", "condition": str(budget), "raw": r["pip"], "combo": c["pip"],
                    "spex": m["pip"], "gain_vs_combo": (c["pip"] - m["pip"]) / c["pip"],
                    "rank_min": m["rank_min_family"], "class_nn": m["class_nn_purity"],
                    "fidelity": m["fidelity"]})

    # ---------------------------------------------------------------- C. size
    print("\nC. SIZE — samples and input dimension (budget 6 everywhere)")
    print(f"{'N':>5}{'d_in':>6}{'raw':>9}{'combo':>9}{'SPEX':>9}{'vs combo':>10}{'rmin':>7}{'classNN':>9}")
    for n in (72, 144, 288):
        for d in (10, 20, 40):
            L.N, L.D_IN = n, d
            r = eval_genome({}, "raw", L.SEARCH_SEEDS)
            c = eval_genome(COMBO, "combo", L.SEARCH_SEEDS)
            m = eval_genome(SPEX, "spex", L.SEARCH_SEEDS)
            print(f"{n:>5}{d:>6}{r['pip']:>9.4f}{c['pip']:>9.4f}{m['pip']:>9.4f}"
                  f"{100 * (c['pip'] - m['pip']) / c['pip']:>9.1f}%{m['rank_min_family']:>7.2f}"
                  f"{m['class_nn_purity']:>9.4f}")
            out.append({"test": "size", "condition": f"N{n}_d{d}", "raw": r["pip"], "combo": c["pip"],
                        "spex": m["pip"], "gain_vs_combo": (c["pip"] - m["pip"]) / c["pip"],
                        "rank_min": m["rank_min_family"], "class_nn": m["class_nn_purity"],
                        "fidelity": m["fidelity"]})
    L.N, L.D_IN = N0, D0

    # ---------------------------------------------------------------- D. matched rank
    print("\nD. MATCHED RANK — truncate a plain pipeline to the method's own effective rank")
    print("   (if rank compression were the whole story, these would match SPEX)")
    m = eval_genome(SPEX, "spex", L.SEARCH_SEEDS)
    target = m["effective_rank"]
    print(f"{'variant':<34}{'PIP':>8}{'rank':>7}{'rmin':>7}{'classNN':>9}{'fidelity':>9}")
    best = None
    for r in range(2, 13):
        g = eval_genome(dict(steps=6, init="pca", ema=0.8, spectral_r=r), f"combo_trunc{r}",
                        L.SEARCH_SEEDS)
        print(f"{'prior-art combo + truncate to ' + str(r):<34}{g['pip']:>8.4f}"
              f"{g['effective_rank']:>7.2f}{g['rank_min_family']:>7.2f}"
              f"{g['class_nn_purity']:>9.4f}{g['fidelity']:>9.3f}")
        out.append({"test": "matched_rank", "condition": f"trunc{r}", "raw": float("nan"),
                    "combo": g["pip"], "spex": m["pip"], "gain_vs_combo": float("nan"),
                    "rank_min": g["rank_min_family"], "class_nn": g["class_nn_purity"],
                    "fidelity": g["fidelity"], "effective_rank": g["effective_rank"]})
        if best is None or abs(g["effective_rank"] - target) < abs(best[1] - target):
            best = (r, g["effective_rank"], g["pip"])
    print(f"   SPEX itself: PIP {m['pip']:.4f} at effective rank {target:.2f}; "
          f"closest truncated baseline {best[2]:.4f} at rank {best[1]:.2f} "
          f"-> {100 * (best[2] - m['pip']) / best[2]:.0f}% worse than SPEX at matched rank")

    # ---------------------------------------------------------------- E. scale-invariant
    print("\nE. SCALE-INVARIANT STABILITY — ||Ga-Gb|| / mean(||Ga||,||Gb||), norm shrinkage removed")
    print(f"{'method':<24}{'PIP (as reported)':>19}{'relative PIP':>15}{'rank':>7}")
    base = eval_genome({}, "raw", L.SEARCH_SEEDS)
    rows = [("raw", {}, base), ("prior-art combo", COMBO, eval_genome(COMBO, "c", L.SEARCH_SEEDS)),
            ("6 heads (cycle 1)", CYCLE1, eval_genome(CYCLE1, "c1", L.SEARCH_SEEDS)),
            ("SPEX", SPEX, m)]
    for label, kw, s in rows:
        rp = rel_pip(kw, label.replace(" ", "_"), L.SEARCH_SEEDS)
        print(f"{label:<24}{s['pip']:>19.4f}{rp:>15.4f}{s['effective_rank']:>7.2f}")
        out.append({"test": "relative", "condition": label, "raw": base["pip"], "combo": s["pip"],
                    "spex": rp, "gain_vs_combo": rp, "rank_min": s["rank_min_family"],
                    "class_nn": s["class_nn_purity"], "fidelity": s["fidelity"],
                    "effective_rank": s["effective_rank"]})

    (JSON / "m6_maturity.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    cols = ["test", "condition", "raw", "combo", "spex", "gain_vs_combo", "rank_min", "class_nn",
            "fidelity"]
    lines = [",".join(cols)]
    for r in out:
        lines.append(",".join([f"\"{r['test']}\"", f"\"{r['condition']}\""] +
                              [f"{r.get(c, float('nan')):.6g}" for c in cols[2:]]))
    (CSV / "m6_maturity.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {CSV / 'm6_maturity.csv'} · {JSON / 'm6_maturity.json'} · "
          f"{LOGS / 'm6_maturity.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
