"""M6 — ablation of the campaign winner: which part is doing the work?

Two questions, both answered on the same frozen worlds:
  1. add-one-in: raw -> +data-frame init -> +EMA -> +two-view consistency -> +heads
  2. leave-one-out from the winner: remove each atom and watch the gain disappear (or not).

The winner's genome is read from `results/json/m4_campaign.json`, so this file cannot drift from the
campaign that produced it. A reproduction check asserts the recorded pip to 1e-9 before any ablation runs.

Writes: logs/m4_ablation.log · results/csv/m4_ablation.csv · results/json/m4_ablation.json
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


def genome_from(d: dict, name: str, note: str = "") -> L.Genome:
    g = L.Genome(name=name)
    for k, v in d.items():
        setattr(g, k, v)
    g.note = note
    return g


def main() -> None:
    LOGS.mkdir(exist_ok=True)
    tee = Tee(LOGS / "m4_ablation.log")
    sys.stdout = tee
    print("=" * 96)
    print("M6 — ABLATION of the campaign winner (CPU proxy, not encoder evidence)")
    print("=" * 96)

    camp = json.loads((JSON / "m4_campaign.json").read_text(encoding="utf-8"))
    final = camp["final_search"]
    best = final[0]
    winner = genome_from(best["genome"], "W_winner")
    bar = camp["config"]["bar"]["pip"]

    search_w = {f: L.World(f) for f in L.FAMILIES}
    hold_w = {f: L.World(f) for f in L.FAMILIES}

    def score(g: L.Genome, seeds, worlds) -> dict:
        s = L.summarise(L.evaluate(g, worlds, seeds=seeds, floor=False))
        return s

    # ---- reproduction check: the file's number must come back exactly
    repro = score(winner, L.SEARCH_SEEDS, search_w)
    print(f"\nREPRODUCTION: campaign recorded pip {best['summary']['pip']:.10f} · "
          f"recomputed {repro['pip']:.10f} · delta {abs(repro['pip'] - best['summary']['pip']):.2e}")
    assert abs(repro["pip"] - best["summary"]["pip"]) < 1e-9, "winner does not reproduce — stop"

    base = L.Genome(name="raw")
    steps = [
        ("raw (no mechanism)", base),
        ("+data-frame init", base.copy(name="A1", init="pca")),
        ("+data-frame init, +EMA", base.copy(name="A2", init="pca", ema=0.8)),
        ("+data-frame init, +EMA, +two-view consistency",
         base.copy(name="A3", init="pca", ema=0.8, view_consistency=winner.view_consistency)),
        ("= WINNER (what the campaign kept)",
         base.copy(name="A4", init="pca", ema=0.8, view_consistency=winner.view_consistency,
                   heads=winner.heads, frame_denoise=winner.frame_denoise)),
        ("PROBE over budget: +2 heads, 6 steps (work 12)",
         base.copy(name="P1", init="pca", ema=0.8, view_consistency=winner.view_consistency, heads=2,
                   frame_denoise=winner.frame_denoise)),
        ("PROBE budget-neutral: 2 heads, 3 steps (work 6)",
         base.copy(name="P2", steps=3, init="pca", ema=0.8,
                   view_consistency=winner.view_consistency, heads=2,
                   frame_denoise=winner.frame_denoise)),
    ]
    drops = [
        ("winner", winner),
        ("- data-frame init (seed init instead)", winner.copy(name="D1", init="seed")),
        ("- EMA", winner.copy(name="D2", ema=0.0)),
        ("- two-view consistency", winner.copy(name="D3", view_consistency=0.0)),
        ("- heads (1 head)", winner.copy(name="D4", heads=1)),
        ("- frame denoise", winner.copy(name="D5", frame_denoise=0.0)),
        ("inert probe: same genome, redundant knobs at 0", winner.copy(name="D6")),
    ]

    rows = []
    print(f"\n{'step / ablation':<48}{'work':>5}{'search pip':>11}{'holdout pip':>12}{'rho':>8}"
          f"{'classNN':>9}{'fid':>7}{'rank':>6}")
    for label, g in steps + drops[1:]:
        s = score(g, L.SEARCH_SEEDS, search_w)
        h = score(g, L.HOLDOUT_SEEDS, hold_w)
        rows.append({"step": label, "search_pip": s["pip"], "holdout_pip": h["pip"],
                     "rho": s["rho"], "jaccard10": s["jaccard@10"],
                     "class_nn": s["class_nn_purity"], "fidelity": s["fidelity"],
                     "effective_rank": s["effective_rank"], "gain_vs_raw": 1 - s["pip"] / rows[0]["search_pip"]
                     if rows else 0.0, "gain_vs_bar": (bar - s["pip"]) / bar,
                     "work": L.work(g), "genome": {k: getattr(g, k) for k in
                                ["init", "ema", "view_consistency", "heads", "frame_denoise"]}})
        print(f"{label:<48}{L.work(g):>5}{s['pip']:>11.4f}{h['pip']:>12.4f}{s['rho']:>8.4f}"
              f"{s['class_nn_purity']:>9.4f}{s['fidelity']:>7.3f}{s['effective_rank']:>6.2f}")

    w_raw = rows[0]["holdout_pip"]
    print(f"\nholdout raw pip {w_raw:.4f} · bar (prior-art combo, holdout) "
          f"{camp['holdout_baselines']['B19_known_combo']['pip']:.4f} · "
          f"floor {camp['holdout_baselines']['B20_ceiling_floor']['pip']:.4f}")

    # ---- verdict: which atoms survive removal
    winner_pip = repro["pip"]
    print("\nLEAVE-ONE-OUT (search seeds; a part earns its place only if removing it hurts)")
    for r in rows[len(steps) - 1:]:
        delta = r["search_pip"] - winner_pip
        verdict = "carries the gain" if delta > 0.002 else ("inert" if abs(delta) <= 0.002 else "hurts")
        print(f"  {r['step']:<44} pip {r['search_pip']:.4f}  delta {delta:+.4f}  {verdict}")

    (JSON / "m4_ablation.json").write_text(json.dumps(
        {"winner": best["summary"], "bar_search": bar, "rows": rows,
         "holdout_baselines": camp["holdout_baselines"]}, indent=1, default=float), encoding="utf-8")
    lines = ["step,work,search_pip,holdout_pip,rho,jaccard10,class_nn,fidelity,effective_rank,gain_vs_bar"]
    for r in rows:
        lines.append(f"\"{r['step']}\",{r['work']},{r['search_pip']:.6g},{r['holdout_pip']:.6g},{r['rho']:.6g},"
                     f"{r['jaccard10']:.6g},{r['class_nn']:.6g},{r['fidelity']:.6g},"
                     f"{r['effective_rank']:.6g},{r['gain_vs_bar']:.6g}")
    (CSV / "m4_ablation.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {CSV / 'm4_ablation.csv'} · {JSON / 'm4_ablation.json'} · {LOGS / 'm4_ablation.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
