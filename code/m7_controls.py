"""Controls: is SPEX better for the reason we say, or for a boring one?

Four placebo versions of the method, each keeping everything else fixed:

  random subspace   keep 10 directions, but chosen at random instead of by support
  bottom subspace   keep the 10 *least* supported directions
  reversed spectrum the data's spectrum, assigned to the wrong directions (largest to smallest)
  uniform spectrum  the same total variance, spread evenly over the kept directions

Plus three things the earlier suites did not cover:
  * two fresh evaluation-seed sets (200-207, 300-307) — every previous number used 100-107
  * the head-count sweep (1..6 heads at a fixed 6-pass budget)
  * a paired bootstrap confidence interval on the twelve-draw gain

Writes logs/m7_controls.log · results/csv/m7_controls.csv · results/json/m7_controls.json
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
SPEX = {**BASE, "gram_clip": 10, "spectrum_mode": "frame"}
COMBO = dict(steps=6, init="pca", ema=0.8)


def world() -> dict:
    return {f: L.World(f) for f in L.FAMILIES}


def run(kw: dict, name: str, seeds) -> dict:
    g = L.Genome(name=name, **kw)
    return L.summarise(L.evaluate(g, world(), seeds=seeds, floor=True))


def main() -> None:
    tee = Tee(LOGS / "m7_controls.log")
    sys.stdout = tee
    print("=" * 106)
    print("CONTROLS — four placebos, two fresh seed sets, the head sweep, and a bootstrap interval")
    print("=" * 106)
    out = []

    # ---------------------------------------------------------------- 1. placebos
    print("\n1. PLACEBO CONTROLS (search seeds, data seed 31, budget 6 everywhere)")
    print(f"{'variant':<38}{'PIP':>8}{'vs raw':>8}{'rank':>7}{'rmin':>7}{'classNN':>9}{'fid':>7}")
    raw = run(dict(steps=6), "raw", L.SEARCH_SEEDS)
    plate = [
        ("prior-art combo (reference)", COMBO, ""),
        ("**SPEX** (support-ordered subspace)", SPEX, ""),
        ("placebo: random 10-dim subspace", {**SPEX, "clip_rule": "random"}, ""),
        ("placebo: bottom (least-supported) 10", {**SPEX, "clip_rule": "bottom"}, ""),
        ("placebo: data spectrum, reversed", {**SPEX, "placebo": "reversed"}, ""),
        ("placebo: data spectrum, uniform", {**SPEX, "placebo": "uniform"}, ""),
        ("no truncation, real exchange", {**BASE, "spectrum_mode": "frame"}, ""),
        ("real truncation, no exchange", {**BASE, "gram_clip": 10}, ""),
    ]
    for label, kw, note in plate:
        s = run(kw, label.replace(" ", "_").replace("*", "").replace(",", ""), L.SEARCH_SEEDS)
        print(f"{label:<38}{s['pip']:>8.4f}{100 * (raw['pip'] - s['pip']) / raw['pip']:>7.1f}%"
              f"{s['effective_rank']:>7.2f}{s['rank_min_family']:>7.2f}"
              f"{s['class_nn_purity']:>9.4f}{s['fidelity']:>7.3f}")
        out.append({"test": "placebo", "variant": label, "pip": s["pip"],
                    "vs_raw": (raw["pip"] - s["pip"]) / raw["pip"], "rank": s["effective_rank"],
                    "rank_min": s["rank_min_family"], "class_nn": s["class_nn_purity"],
                    "fidelity": s["fidelity"], "note": note})

    # ---------------------------------------------------------------- 2. fresh seed sets
    print("\n2. FRESH EVALUATION SEEDS — every earlier number used seeds 100-107")
    print(f"{'seed set':<12}{'raw':>9}{'combo':>9}{'cycle-1':>9}{'SPEX':>9}{'vs combo':>10}{'rmin':>7}")
    for label, seeds in (("100-107", (100, 101, 102, 103, 104, 105, 106, 107)),
                         ("200-207", tuple(range(200, 208))),
                         ("300-307", tuple(range(300, 308))),
                         ("400-415", tuple(range(400, 416)))):
        r = run(dict(steps=6), "raw_" + label, seeds)
        c = run(COMBO, "combo_" + label, seeds)
        c1 = run(BASE, "c1_" + label, seeds)
        m = run(SPEX, "spex_" + label, seeds)
        print(f"{label:<12}{r['pip']:>9.4f}{c['pip']:>9.4f}{c1['pip']:>9.4f}{m['pip']:>9.4f}"
              f"{100 * (c['pip'] - m['pip']) / c['pip']:>9.1f}%{m['rank_min_family']:>7.2f}")
        out.append({"test": "seed_set", "variant": label, "pip": m["pip"],
                    "vs_raw": (r["pip"] - m["pip"]) / r["pip"],
                    "gain_vs_combo": (c["pip"] - m["pip"]) / c["pip"],
                    "combo": c["pip"], "raw": r["pip"], "cycle1": c1["pip"],
                    "rank": m["effective_rank"], "rank_min": m["rank_min_family"],
                    "class_nn": m["class_nn_purity"], "fidelity": m["fidelity"], "note": ""})

    # ---------------------------------------------------------------- 3. head sweep
    print("\n3. HEAD-COUNT SWEEP (budget fixed at 6 passes: heads x steps = 6)")
    print(f"{'heads':<7}{'steps':>7}{'PIP':>9}{'vs combo':>10}{'rank':>7}{'rmin':>7}{'classNN':>9}")
    combo_s = run(COMBO, "combo_sweep", L.SEARCH_SEEDS)["pip"]
    for h in (1, 2, 3, 6):
        steps = 6 // h
        kw = {**SPEX, "heads": h, "steps": steps}
        s = run(kw, f"h{h}", L.SEARCH_SEEDS)
        print(f"{h:<7}{steps:>7}{s['pip']:>9.4f}{100 * (combo_s - s['pip']) / combo_s:>9.1f}%"
              f"{s['effective_rank']:>7.2f}{s['rank_min_family']:>7.2f}{s['class_nn_purity']:>9.4f}")
        out.append({"test": "heads", "variant": f"{h} heads x {steps}", "pip": s["pip"],
                    "gain_vs_combo": (combo_s - s["pip"]) / combo_s, "rank": s["effective_rank"],
                    "rank_min": s["rank_min_family"], "class_nn": s["class_nn_purity"],
                    "fidelity": s["fidelity"], "vs_raw": float("nan"), "note": ""})

    # ---------------------------------------------------------------- 4. bootstrap on the 12 draws
    rep = json.loads((JSON / "m7_replication.json").read_text(encoding="utf-8"))
    gains = np.array([(r["prior-art combo"] - r["SPEX (r=10)"]) / r["prior-art combo"]
                      for r in rep["rows"]])
    rng = np.random.default_rng(7)
    boot = np.array([np.mean(rng.choice(gains, size=len(gains), replace=True)) for _ in range(20000)])
    lo, hi = np.percentile(boot, [2.5, 97.5])
    print(f"\n4. PAIRED BOOTSTRAP over the twelve draws (20 000 resamples)")
    print(f"   mean gain {100 * gains.mean():.1f} %   95 % CI [{100 * lo:.1f} %, {100 * hi:.1f} %]"
          f"   P(gain > 0) = {100 * float(np.mean(boot > 0)):.1f} %")
    out.append({"test": "bootstrap", "variant": "12 draws", "pip": float(gains.mean()),
                "gain_vs_combo": float(gains.mean()), "ci_lo": float(lo), "ci_hi": float(hi),
                "p_positive": float(np.mean(boot > 0)), "vs_raw": float("nan"),
                "rank": float("nan"), "rank_min": float("nan"), "class_nn": float("nan"),
                "fidelity": float("nan"), "note": "20k resamples"})

    (JSON / "m7_controls.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    cols = ["test", "variant", "pip", "vs_raw", "gain_vs_combo", "rank", "rank_min", "class_nn",
            "fidelity"]
    lines = [",".join(cols)]
    for r in out:
        lines.append(",".join([f"\"{r['test']}\"", f"\"{r['variant']}\""] +
                              [f"{r.get(c, float('nan')):.6g}" for c in cols[2:]]))
    (CSV / "m7_controls.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {CSV / 'm7_controls.csv'} · {JSON / 'm7_controls.json'} · {LOGS / 'm7_controls.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
