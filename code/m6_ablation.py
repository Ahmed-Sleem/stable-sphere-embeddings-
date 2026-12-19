"""Ablation and mechanism analysis for SPEX (spectrum exchange).

Two jobs:
  1. every part of the method, removed one at a time, on both seed sets;
  2. the measurement the method was designed from: how much of the run-to-run geometric difference is
     *subspace rotation* and how much is *spectrum*, per family.

Writes logs/m6_ablation.log · results/csv/m6_ablation.csv · results/json/m6_ablation.json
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

ROWS = [
    ("raw sphere", dict(steps=6), "baseline"),
    ("data-frame init", dict(steps=6, init="pca"), "baseline"),
    ("+ EMA", dict(steps=6, init="pca", ema=0.8), "prior-art combo (the bar)"),
    ("6 heads x 1 step", BASE, "cycle-1 winner: the ensemble alone"),
    ("+ spectrum exchange only", {**BASE, "spectrum_mode": "frame"}, "exchange without the clip"),
    ("+ clip 10 only", {**BASE, "gram_clip": 10}, "clip without the exchange (rank fails)"),
    ("**SPEX** (clip 10 + exchange)", SPEX, "the method"),
    ("SPEX, 1 head x 6 steps", {**SPEX, "heads": 1, "steps": 6}, "same arithmetic, no ensemble"),
    ("SPEX at budget 2", {**SPEX, "heads": 2, "steps": 1}, "half the compute"),
    ("SPEX, independent head seeds", {**SPEX, "head_init": "independent"}, "are the heads doing anything?"),
]


def split(Ga: np.ndarray, Gb: np.ndarray) -> tuple[float, float, float]:
    """Total / rotation-only / spectrum-only Frobenius distance between two Gram matrices."""
    la, Va = np.linalg.eigh((Ga + Ga.T) / 2)
    oa = np.argsort(-la)
    la, Va = la[oa], Va[:, oa]
    lb, Vb = np.linalg.eigh((Gb + Gb.T) / 2)
    ob = np.argsort(-lb)
    lb, Vb = lb[ob], Vb[:, ob]
    lam_bar = (la + lb) / 2
    rot = float(np.linalg.norm((Va * lam_bar) @ Va.T - (Vb * lam_bar) @ Vb.T))
    P = (Va @ Va.T + Vb @ Vb.T) / 2
    lp, Vp = np.linalg.eigh(P)
    Vp = Vp[:, np.argsort(-lp)]
    spec = float(np.linalg.norm((Vp * la) @ Vp.T - (Vp * lb) @ Vp.T))
    return float(np.linalg.norm(Ga - Gb)), rot, spec


def main() -> None:
    tee = Tee(LOGS / "m6_ablation.log")
    sys.stdout = tee
    print("=" * 108)
    print("SPEX — ablation and mechanism analysis (CPU proxy; not encoder evidence)")
    print("=" * 108)

    out = []
    for tag, seeds in (("search", L.SEARCH_SEEDS), ("holdout", L.HOLDOUT_SEEDS)):
        worlds = {f: L.World(f) for f in L.FAMILIES}
        raw_res = L.evaluate(L.Genome(name=f"raw@{tag}", steps=6), worlds, seeds=seeds, floor=False)
        raw = L.summarise(raw_res)
        raw_by_fam = {r["family"]: r for r in raw_res["rows"]}
        print(f"\n--- {tag.upper()} seeds ({len(seeds)} seeds) · raw {raw['pip']:.4f}")
        print(f"{'method':<32}{'PIP':>8}{'vs raw':>9}{'rho':>8}{'J@10':>8}{'classNN':>9}"
              f"{'fidelity':>9}{'rank':>6}{'rmin':>6}{'ok':>5}")
        for label, kw, note in ROWS:
            g = L.Genome(name=f"{label}@{tag}".replace(" ", "_").replace("*", ""), **kw)
            res = L.evaluate(g, worlds, seeds=seeds, floor=True)
            s = L.summarise(res)
            ok = True
            for r in res["rows"]:
                b = raw_by_fam[r["family"]]
                ok &= (r["effective_rank"] >= 0.75 * b["effective_rank"]
                       and r["class_nn_purity"] >= b["class_nn_purity"] - 0.03
                       and r["fidelity"] <= b["fidelity"] + 0.05
                       and r["rho"] >= b["rho"] - 0.01
                       and r["jaccard@10"] >= b["jaccard@10"] - 0.01)
            print(f"{label:<32}{s['pip']:>8.4f}{100 * (raw['pip'] - s['pip']) / raw['pip']:>8.1f}%"
                  f"{s['rho']:>8.4f}{s['jaccard@10']:>8.4f}{s['class_nn_purity']:>9.4f}"
                  f"{s['fidelity']:>9.3f}{s['effective_rank']:>6.2f}{s['rank_min_family']:>6.2f}"
                  f"{'ok' if ok else 'FAIL':>5}")
            out.append({"seeds": tag, "kind": "ablation", "method": label, "note": note,
                        "pip": s["pip"], "vs_raw": (raw["pip"] - s["pip"]) / raw["pip"],
                        "rho": s["rho"], "jaccard10": s["jaccard@10"],
                        "class_nn": s["class_nn_purity"], "fidelity": s["fidelity"],
                        "rank": s["effective_rank"], "rank_min": s["rank_min_family"],
                        "guardrails": bool(ok), "w": s.get("w_paths", float("nan"))})

    # ------------------------------------------------------------------ single-knob sweeps
    worlds = {f: L.World(f) for f in L.FAMILIES}
    print("\n--- CLIP SWEEP (r directions kept, spectrum always exchanged)")
    print(f"{'r':<4}{'search':>9}{'holdout':>9}{'rank':>7}{'rmin_h':>8}{'classNN':>9}{'fid':>7}")
    for r in (12, 11, 10, 9, 8, 7, 6):
        g = L.Genome(name=f"clip{r}", **{**BASE, "gram_clip": r if r < 12 else 0,
                                         "spectrum_mode": "frame"})
        s = L.summarise(L.evaluate(g, worlds, seeds=L.SEARCH_SEEDS, floor=False))
        h = L.summarise(L.evaluate(g, worlds, seeds=L.HOLDOUT_SEEDS, floor=False))
        print(f"{r:<4}{s['pip']:>9.4f}{h['pip']:>9.4f}{h['effective_rank']:>7.2f}"
              f"{h['rank_min_family']:>8.2f}{h['class_nn_purity']:>9.4f}{h['fidelity']:>7.3f}")
        out.append({"seeds": "both", "kind": "clip_sweep", "method": f"clip{r}",
                    "note": "search & holdout in the sweep columns", "pip": s["pip"],
                    "vs_raw": float("nan"), "rank": h["effective_rank"],
                    "rank_min": h["rank_min_family"], "class_nn": h["class_nn_purity"],
                    "fidelity": h["fidelity"], "holdout_pip": h["pip"], "guardrails": True})

    print("\n--- SPECTRUM MIX (beta = weight on the data's spectrum; clip fixed at 10)")
    print(f"{'beta':<6}{'search':>9}{'holdout':>9}{'rank':>7}{'rmin_h':>8}")
    for b in (0.0, 0.25, 0.5, 0.75, 1.0):
        kw = {**BASE, "gram_clip": 10}
        if b > 0:
            kw.update(spectrum_mode="frame" if b == 1.0 else "blend", spectrum_param=b)
        g = L.Genome(name=f"beta{b}", **kw)
        s = L.summarise(L.evaluate(g, worlds, seeds=L.SEARCH_SEEDS, floor=False))
        h = L.summarise(L.evaluate(g, worlds, seeds=L.HOLDOUT_SEEDS, floor=False))
        print(f"{b:<6}{s['pip']:>9.4f}{h['pip']:>9.4f}{h['effective_rank']:>7.2f}"
              f"{h['rank_min_family']:>8.2f}")
        out.append({"seeds": "both", "kind": "beta_sweep", "method": f"beta{b}", "note": "",
                    "pip": s["pip"], "holdout_pip": h["pip"], "rank": h["effective_rank"],
                    "rank_min": h["rank_min_family"], "vs_raw": float("nan"), "guardrails": True})

    # ------------------------------------------------------------------ mechanism: rotation vs spectrum
    print("\n--- MECHANISM: share of the run-to-run difference that is subspace rotation vs spectrum")
    print(f"{'family':<20}{'method':<24}{'total':>8}{'rotation':>10}{'spectrum':>10}{'rot %':>8}")
    for fam in L.FAMILIES:
        w = L.World(fam)
        for label, kw in (("raw sphere", dict(steps=6)),
                          ("prior-art combo", dict(steps=6, init="pca", ema=0.8)),
                          ("6 heads", BASE),
                          ("SPEX", SPEX)):
            g = L.Genome(name=label.replace(" ", "_"), **kw)
            Zs = [w.run(s, g) for s in L.SEARCH_SEEDS[:5]]
            Gs = [L.gram(Z) for Z in Zs]
            tot, rot, spec = np.mean([split(Gs[i], Gs[j])
                                      for i in range(len(Gs)) for j in range(i + 1, len(Gs))], axis=0)
            print(f"{fam:<20}{label:<24}{tot:>8.3f}{rot:>10.3f}{spec:>10.3f}{100 * rot / tot:>7.0f}%")
            out.append({"seeds": "search", "kind": "decomposition", "method": f"{fam}:{label}",
                        "note": "", "pip": float(tot), "rotation": float(rot),
                        "spectrum": float(spec), "rot_share": float(rot / tot),
                        "vs_raw": float("nan"), "guardrails": True})

    (JSON / "m6_ablation.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    cols = ["kind", "seeds", "method", "pip", "holdout_pip", "vs_raw", "rho", "jaccard10",
            "class_nn", "fidelity", "rank", "rank_min", "guardrails"]
    lines = [",".join(cols)]
    for r in out:
        lines.append(",".join([f"\"{r.get('kind', '')}\"", f"\"{r.get('seeds', '')}\"",
                               f"\"{r['method']}\""] +
                              [f"{r.get(c, float('nan')):.6g}" for c in cols[3:]]))
    (CSV / "m6_ablation.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwrote {CSV / 'm6_ablation.csv'} · {JSON / 'm6_ablation.json'} · {LOGS / 'm6_ablation.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
