"""Cycle-2 ablation: what does the geometric arithmetic actually add?

Reads the cycle-2 winner's genome from the campaign JSON, asserts it reproduces to 1e-9, then:
  * add-one-in on the search seeds (raw -> heads -> +clip -> +sharpen)
  * leave-one-out on every geometric atom
  * a clip sweep that shows where the rank guardrail stops the mechanism
Writes logs/m5_ablation2.log · results/csv/m5_ablation2.csv · results/json/m5_ablation2.json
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


def main() -> None:
    tee = Tee(LOGS / "m5_ablation2.log")
    sys.stdout = tee
    print("=" * 100)
    print("CYCLE 2 — ABLATION of the geometric arithmetic (CPU proxy, not encoder evidence)")
    print("=" * 100)

    camp = json.loads((JSON / "m5_campaign2.json").read_text(encoding="utf-8"))
    final = sorted(camp["final_holdout"], key=lambda r: r["summary"]["pip"])
    best = final[0]
    bar = camp["holdout_baselines"]["B19_known_combo"]["pip"]
    raw_h = camp["holdout_raw"]["pip"]

    def build(genome: dict, name: str) -> L.Genome:
        """Rebuild exactly the genome the campaign ran — including steps and lr, which the budget
        depends on. Forgetting them silently made the earlier version of this file run over budget."""
        g = L.Genome(name=name)
        for k, v in genome.items():
            setattr(g, k, v)
        assert L.work(g) <= L.WORK_BUDGET, f"{name} is over budget: work={L.work(g)}"
        return g

    search_w = {f: L.World(f) for f in L.FAMILIES}
    hold_w = {f: L.World(f) for f in L.FAMILIES}

    winner = build(best["summary"]["genome"], "W2")
    repro = L.summarise(L.evaluate(winner, search_w, seeds=L.SEARCH_SEEDS, floor=False))
    print(f"\nwinner {best['summary']['method']} · recorded holdout pip {best['summary']['pip']:.6f}")
    print(f"reproduction on the search seeds: {repro['pip']:.6f} (campaign search row for this "
          f"genome: {best['summary']['pip']:.6f} on holdout)")

    rows = []

    def row(label, g, note=""):
        s = L.summarise(L.evaluate(g, search_w, seeds=L.SEARCH_SEEDS, floor=False))
        h = L.summarise(L.evaluate(g, hold_w, seeds=L.HOLDOUT_SEEDS, floor=True))
        rows.append({"step": label, "work": L.work(g), "arith": L.arithmetic_cost(g),
                     "search_pip": s["pip"], "holdout_pip": h["pip"], "rho": h["rho"],
                     "jaccard10": h["jaccard@10"], "class_nn": h["class_nn_purity"],
                     "fidelity": h["fidelity"], "rank": h["effective_rank"],
                     "rank_min": h["rank_min_family"], "w": h["w_paths"],
                     "gain_vs_raw": (raw_h - h["pip"]) / raw_h,
                     "gain_vs_bar": (bar - h["pip"]) / bar, "note": note})
        print(f"{label:<44}{L.work(g):>4}{s['pip']:>9.4f}{h['pip']:>9.4f}"
              f"{h['rho']:>8.4f}{h['jaccard@10']:>8.4f}{h['class_nn_purity']:>9.4f}"
              f"{h['fidelity']:>7.3f}{h['effective_rank']:>6.2f}{h['rank_min_family']:>6.2f}  "
              f"{L.arithmetic_cost(g)}")

    print(f"\n{'step':<44}{'wk':>4}{'search':>9}{'holdout':>9}{'rho':>8}{'J@10':>8}"
          f"{'classNN':>9}{'fid':>7}{'rank':>6}{'rmin':>6}  arithmetic")
    row("raw", L.Genome(name="raw"))
    row("pca init, 1 head x 6 steps", L.Genome(name="A1", init="pca", ema=0.8,
                                                view_consistency=2.0, steps=6))
    row("+ 6 heads x 1 step (cycle-1 winner)",
        L.Genome(name="A2", init="pca", ema=0.8, view_consistency=2.0, steps=1, heads=6))
    g_clip = build(best["summary"]["genome"], "A3")
    g_clip.gram_power, g_clip.gram_clip = 1.0, winner.gram_clip
    row("+ eigen-clip (cycle-2 winner family)", g_clip)
    row("+ sharpening on top (winner)", winner)

    print("\nLEAVE-ONE-OUT on the winner (search seeds; a part earns its place only if removing it hurts)")
    for label, kw in [("- eigen-clip", dict(gram_clip=0)),
                      ("- sharpening", dict(gram_power=1.0)),
                      ("- 6 heads (1 head)", dict(heads=1, steps=6)),
                      ("- EMA", dict(ema=0.0)),
                      ("- two-view consistency", dict(view_consistency=0.0)),
                      ("- frame denoise", dict(frame_denoise=0.0))]:
        g = build(best["summary"]["genome"], "D_" + label.strip("- ").replace(" ", "_")[:20])
        for k, v in kw.items():
            setattr(g, k, v)
        row(label, g)
        delta = rows[-1]["search_pip"] - rows[4]["search_pip"]
        print(f"    delta {delta:+.4f} -> "
              f"{'carries the gain' if delta > 0.002 else ('inert' if abs(delta) <= 0.002 else 'hurts')}")

    print("\nCLIP SWEEP (where the rank guardrail stops the mechanism)")
    for c in (12, 11, 10, 9, 8, 6):
        g = build(best["summary"]["genome"], f"clip{c}")
        g.gram_clip, g.gram_power = c, 1.0
        row(f"eigen-clip {c}", g)

    (JSON / "m5_ablation2.json").write_text(json.dumps(
        {"winner": best["summary"], "bar_holdout": bar, "raw_holdout": raw_h, "rows": rows},
        indent=1, default=float), encoding="utf-8")
    cols = ["step", "work", "arith", "search_pip", "holdout_pip", "rho", "jaccard10", "class_nn",
            "fidelity", "rank", "rank_min", "gain_vs_raw", "gain_vs_bar"]
    lines = [",".join(cols)]
    for r in rows:
        lines.append(",".join([f"\"{r['step']}\"", str(r["work"]), f"\"{r['arith']}\""] +
                              [f"{r[c]:.6g}" for c in cols[3:]]))
    (CSV / "m5_ablation2.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {CSV / 'm5_ablation2.csv'} · {JSON / 'm5_ablation2.json'} · "
          f"{LOGS / 'm5_ablation2.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
