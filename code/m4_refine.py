"""Generation 11 — refinement pass driven by the M6 ablation.

What the ablation said: the campaign's family is data-frame init + iterate averaging + two-view
consistency, and "more heads" helps but was over budget at 6 steps. The trade nobody tested is
`steps <-> heads` at *constant* work. This pass sweeps exactly that, plus the two knobs the ablation
left inert (frame denoise) and the EMA decay, and returns the final five.

Writes: logs/m4_refine.log · results/csv/m4_refined_final5.csv · results/json/m4_refined.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))
import stability_lab as L  # noqa: E402

CSV, JSON, LOGS = ROOT / "results" / "csv", ROOT / "results" / "json", ROOT / "logs"


class Tee:
    def __init__(self, path):
        self.f = open(path, "w", encoding="utf-8")

    def write(self, s):
        sys.__stdout__.write(s)
        self.f.write(s)

    def flush(self):
        sys.__stdout__.flush()
        self.f.flush()


def main() -> None:
    LOGS.mkdir(exist_ok=True)
    tee = Tee(LOGS / "m4_refine.log")
    sys.stdout = tee
    print("=" * 96)
    print("GENERATION 11 — refinement of the campaign's family (constant work budget = "
          f"{L.WORK_BUDGET})")
    print("=" * 96)

    camp = json.loads((JSON / "m4_campaign.json").read_text(encoding="utf-8"))
    bar = camp["config"]["bar"]["pip"]
    bar_h = camp["holdout_baselines"]["B19_known_combo"]["pip"]
    floor_h = camp["holdout_baselines"]["B20_ceiling_floor"]["pip"]
    search_w = {f: L.World(f) for f in L.FAMILIES}
    hold_w = {f: L.World(f) for f in L.FAMILIES}

    cands = []
    for heads in (1, 2, 3, 6):
        steps = max(1, L.WORK_BUDGET // heads)
        for vc in (0.0, 1.0, 2.0):
            for ema in (0.8,):
                for fd in (0.0, 0.5):
                    g = L.Genome(name=f"R_h{heads}_s{steps}_vc{vc:g}_ema{ema:g}_fd{fd:g}",
                                 steps=steps, heads=heads, init="pca", view_consistency=vc,
                                 ema=ema, frame_denoise=fd)
                    g.atoms = ["pca_init", "ema", "view_consistency", "heads"]
                    cands.append(g)
    for ema in (0.5, 0.7, 0.9):
        g = L.Genome(name=f"R_h2_s{L.WORK_BUDGET // 2}_vc1_ema{ema:g}_fd0",
                     steps=L.WORK_BUDGET // 2, heads=2, init="pca", view_consistency=1.0, ema=ema)
        g.atoms = ["pca_init", "ema", "view_consistency", "heads"]
        cands.append(g)

    rows = []
    print(f"{'config':<34}{'work':>5}{'pip':>9}{'rho':>8}{'J@10':>8}{'classNN':>9}{'fid':>7}{'rank':>6}")
    for g in cands:
        s = L.summarise(L.evaluate(g, search_w, seeds=L.SEARCH_SEEDS, floor=False))
        rows.append({"method": g.name, "genome": {k: getattr(g, k) for k in
                                                  ["init", "ema", "view_consistency", "heads",
                                                   "steps", "frame_denoise", "atoms"]},
                     "work": L.work(g), "search": s})
        print(f"{g.name:<34}{L.work(g):>5}{s['pip']:>9.4f}{s['rho']:>8.4f}{s['jaccard@10']:>8.4f}"
              f"{s['class_nn_purity']:>9.4f}{s['fidelity']:>7.3f}{s['effective_rank']:>6.2f}")

    rows.sort(key=lambda r: r["search"]["pip"])
    final = rows[:5]
    print(f"\ntop 5 by search-seed pip (bar {bar:.4f}); now the holdout, opened once:")
    print(f"{'config':<34}{'search':>9}{'holdout':>9}{'vs bar':>9}{'vs floor':>10}{'rho':>8}"
          f"{'classNN':>9}{'fid':>7}")
    for r in final:
        g = L.Genome(name=r["method"])
        for k, v in r["genome"].items():
            if k != "atoms":
                setattr(g, k, v)
        h = L.summarise(L.evaluate(g, hold_w, seeds=L.HOLDOUT_SEEDS, floor=True))
        r["holdout"] = h
        r["gain_vs_bar_holdout"] = (bar_h - h["pip"]) / bar_h
        r["gain_vs_raw_holdout"] = (camp["holdout_raw"]["pip"] - h["pip"]) / camp["holdout_raw"]["pip"]
        print(f"{r['method']:<34}{r['search']['pip']:>9.4f}{h['pip']:>9.4f}"
              f"{100 * r['gain_vs_bar_holdout']:>8.1f}%{100 * (floor_h - h['pip']) / floor_h:>9.1f}%"
              f"{h['rho']:>8.4f}{h['class_nn_purity']:>9.4f}{h['fidelity']:>7.3f}")

    best = final[0]
    print(f"\nBEST: {best['method']}")
    print(f"  search pip  {best['search']['pip']:.4f}  (raw {camp['config']['raw']['pip']:.4f}, "
          f"bar {bar:.4f})")
    print(f"  holdout pip {best['holdout']['pip']:.4f}  (raw {camp['holdout_raw']['pip']:.4f}, "
          f"bar {bar_h:.4f}, previous floor {floor_h:.4f})")
    print(f"  gain vs raw {100 * best['gain_vs_raw_holdout']:.1f}% · vs prior-art combo "
          f"{100 * best['gain_vs_bar_holdout']:.1f}%")

    (JSON / "m4_refined.json").write_text(json.dumps(
        {"grid": rows, "final5": final, "bar_search": bar, "bar_holdout": bar_h,
         "floor_holdout": floor_h, "holdout_raw": camp["holdout_raw"]}, indent=1,
        default=float), encoding="utf-8")
    lines = ["rank,config,work,search_pip,holdout_pip,rho_holdout,jaccard10_holdout,"
             "class_nn_holdout,fidelity_holdout,effective_rank_holdout,w_paths,gain_vs_bar_holdout"]
    for i, r in enumerate(final, 1):
        h = r["holdout"]
        lines.append(f"{i},{r['method']},{r['work']},{r['search']['pip']:.6g},{h['pip']:.6g},"
                     f"{h['rho']:.6g},{h['jaccard@10']:.6g},{h['class_nn_purity']:.6g},"
                     f"{h['fidelity']:.6g},{h['effective_rank']:.6g},{h['w_paths']:.6g},"
                     f"{r['gain_vs_bar_holdout']:.6g}")
    (CSV / "m4_refined_final5.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {CSV / 'm4_refined_final5.csv'} · {JSON / 'm4_refined.json'} · "
          f"{LOGS / 'm4_refine.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
