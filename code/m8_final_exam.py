"""Final exam: four tests the method has never been asked to pass.

  A  noise sweep — the mechanism is variance reduction, so its gain must *grow* with the size of the
     per-run data noise. If the gain were a metric artefact it would not care.
  B  output dimension — d_out = 8 / 12 / 16, with the truncation scaled to r = d_out - 2.
  C  two **new worlds** (G4 heavy-tailed, G5 nested) that no search ever saw. This is the closest thing
     to a fresh test set the project has without a real encoder.
  D  rank against the *data's own* rank, per family: the raw pipeline is above the data's rank (it carries
     noise dimensions), the method should sit on it.

Plus standard errors on the holdout comparison, which the earlier tables did not carry.

Writes logs/m8_final_exam.log · results/csv/m8_final_exam.csv · results/json/m8_final_exam.json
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

BASE = dict(steps=1, heads=6, init="pca", ema=0.8, view_consistency=2.0)
COMBO = dict(steps=6, init="pca", ema=0.8)
EXAM_WORLDS = ("G4_heavy_tail", "G5_nested")


def spex(d_out: int = L.D_OUT) -> dict:
    return {**BASE, "gram_clip": max(2, d_out - 2), "spectrum_mode": "frame"}


def ev(kw: dict, name: str, families, seeds, eta=None) -> dict:
    worlds = {f: L.World(f, eta=eta) for f in families}
    g = L.Genome(name=name, **kw)
    return L.summarise(L.evaluate(g, worlds, seeds=seeds, floor=False))


def guardrails(kw: dict, name: str, families, seeds) -> tuple[bool, list[str]]:
    """Frozen guardrails, family by family, against the raw pipeline in the same world."""
    worlds = {f: L.World(f) for f in families}
    raw = L.evaluate(L.Genome(name="raw_gr", steps=6), worlds, seeds=seeds, floor=False)["rows"]
    res = L.evaluate(L.Genome(name=name, **kw), worlds, seeds=seeds, floor=False)["rows"]
    fails = []
    for r, b in zip(res, raw):
        if r["effective_rank"] < 0.75 * b["effective_rank"]:
            fails.append(f"rank[{r['family']}] {r['effective_rank']:.2f}<{0.75 * b['effective_rank']:.2f}")
        if r["class_nn_purity"] < b["class_nn_purity"] - 0.03:
            fails.append(f"class_nn[{r['family']}]")
        if r["fidelity"] > b["fidelity"] + 0.05:
            fails.append(f"fidelity[{r['family']}]")
        if r["rho"] < b["rho"] - 0.01:
            fails.append(f"rho[{r['family']}]")
        if r["jaccard@10"] < b["jaccard@10"] - 0.01:
            fails.append(f"jaccard[{r['family']}]")
    return (not fails), fails


def main() -> None:
    tee = Tee(LOGS / "m8_final_exam.log")
    sys.stdout = tee
    print("=" * 104)
    print("FINAL EXAM — four tests the method has never been asked to pass")
    print("=" * 104)
    out = []

    # ---------------------------------------------------------------- A. noise sweep
    print("\nA. NOISE SWEEP — the gain should grow with the per-run data noise (it is variance reduction)")
    print(f"{'eta':<7}{'raw':>8}{'combo':>8}{'SPEX':>8}{'vs combo':>10}{'rank':>7}{'classNN':>9}")
    for eta in (0.010, 0.020, 0.030, 0.050, 0.080):
        r = ev(dict(steps=6), f"raw{eta}", L.FAMILIES, L.SEARCH_SEEDS, eta)
        c = ev(COMBO, f"combo{eta}", L.FAMILIES, L.SEARCH_SEEDS, eta)
        m = ev(spex(), f"spex{eta}", L.FAMILIES, L.SEARCH_SEEDS, eta)
        g = (c["pip"] - m["pip"]) / c["pip"]
        print(f"{eta:<7.3f}{r['pip']:>8.4f}{c['pip']:>8.4f}{m['pip']:>8.4f}{100 * g:>9.1f}%"
              f"{m['effective_rank']:>7.2f}{m['class_nn_purity']:>9.4f}")
        out.append({"test": "noise", "condition": f"eta={eta}", "raw": r["pip"], "combo": c["pip"],
                    "spex": m["pip"], "gain_vs_combo": g, "rank": m["effective_rank"],
                    "class_nn": m["class_nn_purity"]})

    # ---------------------------------------------------------------- B. d_out sweep
    print("\nB. OUTPUT DIMENSION — truncation scaled with it (r = d_out - 2)")
    print(f"{'d_out':<7}{'raw':>8}{'combo':>8}{'SPEX':>8}{'vs combo':>10}{'rank':>7}{'classNN':>9}")
    d0 = L.D_OUT
    for d in (8, 12, 16):
        L.D_OUT = d
        r = ev(dict(steps=6), f"rawd{d}", L.FAMILIES, L.SEARCH_SEEDS)
        c = ev(COMBO, f"combod{d}", L.FAMILIES, L.SEARCH_SEEDS)
        m = ev(spex(d), f"spexd{d}", L.FAMILIES, L.SEARCH_SEEDS)
        g = (c["pip"] - m["pip"]) / c["pip"]
        print(f"{d:<7}{r['pip']:>8.4f}{c['pip']:>8.4f}{m['pip']:>8.4f}{100 * g:>9.1f}%"
              f"{m['effective_rank']:>7.2f}{m['class_nn_purity']:>9.4f}")
        out.append({"test": "d_out", "condition": f"d={d}", "raw": r["pip"], "combo": c["pip"],
                    "spex": m["pip"], "gain_vs_combo": g, "rank": m["effective_rank"],
                    "class_nn": m["class_nn_purity"]})
    L.D_OUT = d0

    # ---------------------------------------------------------------- C. new worlds
    print("\nC. NEW WORLDS — G4 (heavy tails) and G5 (nested), never used by any search")
    print(f"{'world':<20}{'method':<14}{'PIP':>8}{'vs raw':>8}{'rank':>7}{'rmin':>7}{'classNN':>9}{'fid':>7}")
    for fam in EXAM_WORLDS:
        r = ev(dict(steps=6), f"raw_{fam}", (fam,), L.SEARCH_SEEDS)
        c = ev(COMBO, f"combo_{fam}", (fam,), L.SEARCH_SEEDS)
        c1 = ev(BASE, f"c1_{fam}", (fam,), L.SEARCH_SEEDS)
        m = ev(spex(), f"spex_{fam}", (fam,), L.SEARCH_SEEDS)
        ok, fails = guardrails(spex(), f"spex_gr_{fam}", (fam,), L.SEARCH_SEEDS)
        for label, s in (("raw", r), ("prior-art combo", c), ("6 heads", c1), ("**SPEX**", m)):
            print(f"{fam:<20}{label:<14}{s['pip']:>8.4f}"
                  f"{100 * (r['pip'] - s['pip']) / r['pip']:>7.1f}%{s['effective_rank']:>7.2f}"
                  f"{s['rank_min_family']:>7.2f}{s['class_nn_purity']:>9.4f}{s['fidelity']:>7.3f}")
            out.append({"test": "new_world", "condition": fam, "method": label, "raw": r["pip"],
                        "combo": c["pip"], "spex": m["pip"],
                        "gain_vs_combo": (c["pip"] - s["pip"]) / c["pip"],
                        "rank": s["effective_rank"], "rank_min": s["rank_min_family"],
                        "class_nn": s["class_nn_purity"], "fidelity": s["fidelity"],
                        "guardrails": ok if label == "**SPEX**" else None,
                        "fails": "|".join(fails) if label == "**SPEX**" else ""})
        print(f"{'':20}SPEX guardrails: {'PASS' if ok else 'FAIL ' + '; '.join(fails)}")

    # ---------------------------------------------------------------- D. rank vs the data's own rank
    print("\nD. RANK AGAINST THE DATA'S OWN RANK — raw should be *above* it, the method on it")
    print(f"{'family':<20}{'data rank':>10}{'raw':>8}{'raw/data':>10}{'SPEX':>8}{'SPEX/data':>11}")
    worlds = {f: L.World(f) for f in L.FAMILIES}
    for fam in L.FAMILIES:
        lam = L._frame_lambda(worlds[fam].X, 12)
        p = lam[lam > 1e-12]
        data_rank = float(np.exp(-np.sum(p * np.log(p))))
        r = L.evaluate(L.Genome(name=f"raw_{fam}", steps=6), {fam: worlds[fam]},
                       seeds=L.SEARCH_SEEDS, floor=False)["rows"][0]
        m = L.evaluate(L.Genome(name=f"spex_{fam}", **spex()), {fam: worlds[fam]},
                       seeds=L.SEARCH_SEEDS, floor=False)["rows"][0]
        print(f"{fam:<20}{data_rank:>10.2f}{r['effective_rank']:>8.2f}"
              f"{r['effective_rank'] / data_rank:>10.2f}{m['effective_rank']:>8.2f}"
              f"{m['effective_rank'] / data_rank:>11.2f}")
        out.append({"test": "rank_vs_data", "condition": fam, "data_rank": data_rank,
                    "raw": r["effective_rank"], "spex": m["effective_rank"],
                    "raw_ratio": r["effective_rank"] / data_rank,
                    "spex_ratio": m["effective_rank"] / data_rank})

    # ---------------------------------------------------------------- E. standard errors
    print("\nE. STANDARD ERRORS — holdout, over the 3 families x 28 seed pairs")
    print(f"{'method':<22}{'PIP':>9}{'SE':>8}{'95% CI':>22}")
    for label, kw in (("raw", dict(steps=6)), ("prior-art combo", COMBO),
                      ("6 heads", BASE), ("SPEX", spex())):
        worlds = {f: L.World(f) for f in L.FAMILIES}
        res = L.evaluate(L.Genome(name=label.replace(" ", "_"), **kw), worlds,
                         seeds=L.HOLDOUT_SEEDS, floor=False)
        rows = [r["pip"] for r in res["rows"]]
        mean = float(np.mean(rows))
        se = float(np.std(rows, ddof=1) / np.sqrt(len(rows)))
        print(f"{label:<22}{mean:>9.4f}{se:>8.4f}{'[' + f'{mean - 1.96 * se:.4f}, {mean + 1.96 * se:.4f}' + ']':>22}")
        out.append({"test": "se", "condition": label, "pip": mean, "se": se,
                    "ci_lo": mean - 1.96 * se, "ci_hi": mean + 1.96 * se})

    (JSON / "m8_final_exam.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    keys = ["test", "condition", "method", "raw", "combo", "spex", "gain_vs_combo", "rank",
            "class_nn", "fidelity"]
    lines = [",".join(keys)]
    for r in out:
        lines.append(",".join([f"\"{r.get('test', '')}\"", f"\"{r.get('condition', '')}\"",
                               f"\"{r.get('method', '')}\""] +
                              [f"{r.get(k, float('nan')):.6g}" if isinstance(r.get(k), (int, float))
                               else f"\"{r.get(k, '')}\"" for k in keys[3:]]))
    (CSV / "m8_final_exam.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {CSV / 'm8_final_exam.csv'} · {JSON / 'm8_final_exam.json'} · "
          f"{LOGS / 'm8_final_exam.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
