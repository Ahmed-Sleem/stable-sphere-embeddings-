"""M5 cycle 2 — ten more generations, seeded with cycle 1's finalists plus new arithmetic.

What changed from cycle 1:
  * new atoms, all post-training arithmetic on the *geometry* rather than the model:
        gram_power   spectral sharpening of the averaged Gram (G -> G^p via eigenvalues)
        gram_clip    keep only the top-r eigen-components of the averaged Gram
        head_agg     mean | sign | procrustes | gram_mean | median | trimmed | agree
                     (how independent heads are collapsed - averaging coordinates without aligning the
                      gauge is the mistake this tests)
        row_scale    unit | softmax re-pinning of row magnitudes
  * bounded mutation: numeric knobs are clamped to their valid ranges, so the operators stop wasting
    slots on genomes that diverge (cycle 1 mutated `ema` to 1.28 and destroyed itself);
  * the population is seeded with cycle 1's five finalists, so cycle 2 can only be judged against them.

Writes: logs/m5_campaign2.log · results/json/m5_campaign2.json ·
        results/csv/m5_generations.csv · results/csv/m5_final_holdout.csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))

import stability_lab as L  # noqa: E402
from m4_campaign import KNOBS, Scorer, Tee, merge, crossover, mutate, inject, signature  # noqa: E402

NEW_KNOBS = KNOBS + ["head_agg", "head_init", "gram_power", "gram_clip", "row_scale"]
CSV, JSON, LOGS = ROOT / "results" / "csv", ROOT / "results" / "json", ROOT / "logs"
N_GENERATIONS, POP, SURVIVORS = 10, 10, 5

BOUNDS = {
    "ema": (0.0, 0.95), "view_consistency": (0.0, 4.0), "quantise_bits": (0.0, 8.0),
    "heads": (1.0, 6.0), "aug_views": (1.0, 3.0), "grad_accum": (1.0, 3.0),
    "lr_decay": (0.5, 1.0), "target_smooth_r": (0.0, 20.0), "target_mix_frame": (0.0, 0.9),
    "frame_denoise": (0.0, 3.0), "anchor_tying": (0.0, 1.0), "spectral_r": (0.0, 12.0),
    "batch": (16.0, 144.0), "bag_frames": (0.0, 16.0), "gram_power": (1.0, 3.0),
    "gram_clip": (0.0, 12.0),
}
CHOICES = {"head_agg": ["mean", "sign", "procrustes", "gram_mean", "median", "trimmed", "agree"],
           "head_init": ["shared", "independent"],
           "row_scale": ["none", "unit", "softmax"],
           "init": ["pca", "bag", "denoise", "seed"]}


def clamp(g: L.Genome) -> L.Genome:
    for k, (lo, hi) in BOUNDS.items():
        v = getattr(g, k)
        if k in ("quantise_bits", "heads", "gram_clip", "spectral_r", "target_smooth_r",
                 "bag_frames", "batch", "aug_views", "grad_accum"):
            v = int(round(min(hi, max(lo, v))))
        elif isinstance(v, bool):
            continue
        else:
            v = float(min(hi, max(lo, v)))
        setattr(g, k, v)
    if g.head_agg not in CHOICES["head_agg"]:
        g.head_agg = "mean"
    if g.head_init not in CHOICES["head_init"]:
        g.head_init = "shared"
    if g.row_scale not in CHOICES["row_scale"]:
        g.row_scale = "none"
    g.steps = int(g.steps)
    g.lr = float(g.lr)
    while L.work(g) > L.WORK_BUDGET and g.steps > 1:
        g.steps -= 1
    return g


def sig(g: L.Genome) -> tuple:
    return tuple(getattr(g, k) for k in NEW_KNOBS)


def seed_population() -> list[L.Genome]:
    """Cycle 1's five finalists + five new arithmetic ideas."""
    prev = json.loads((JSON / "m4_refined.json").read_text(encoding="utf-8"))["final5"]
    P = []
    for i, r in enumerate(prev[:3], 1):
        g = L.Genome(name=f"C2_prev{i}")
        for k in KNOBS:
            if k in r["genome"]:
                setattr(g, k, r["genome"][k])
        g.atoms = ["pca_init", "ema", "view_consistency", "heads"]
        g.note = f"cycle-1 finalist #{i} ({r['method']}), unchanged"
        P.append(clamp(g))

    base = dict(steps=1, heads=6, init="pca", ema=0.8, view_consistency=2.0)
    g = L.Genome(name="N1_sharp12", atoms=["heads", "gram_sharpen"], **base,
                 gram_power=1.2, head_agg="procrustes")
    g.note = "sharpen the averaged Gram: G -> G^1.2 through its eigenvalues"
    P.append(clamp(g))

    g = L.Genome(name="N2_sharp12_clip10", atoms=["heads", "gram_sharpen", "gram_clip"], **base,
                 gram_power=1.2, gram_clip=10, head_agg="procrustes")
    g.note = "sharpen, then keep only the top-10 eigen-components"
    P.append(clamp(g))

    g = L.Genome(name="N3_sign_agg", atoms=["heads", "sign_agg"], **base, head_agg="sign")
    g.note = "average heads after a column-sign gauge fix"
    P.append(clamp(g))

    g = L.Genome(name="N4_gram_mean", atoms=["heads", "gram_mean"], **base, head_agg="gram_mean")
    g.note = "average the heads' Grams, then re-embed by classical MDS"
    P.append(clamp(g))

    g = L.Genome(name="N5_sharp14_clip11", atoms=["heads", "gram_sharpen", "gram_clip"], **base,
                 gram_power=1.4, gram_clip=11, head_agg="procrustes")
    g.note = "stronger sharpening with a looser clip"
    P.append(clamp(g))
    return P


def breed(survivors, gen, rng, taken):
    tag = f"c2g{gen + 1}"
    A, B, C, D = (survivors + survivors)[:4]
    cands = [merge(A, B, f"S01_{tag}_merge"), crossover(A, B, rng, f"S02_{tag}_cross")]
    # arithmetic crossover: always inject one *geometric* atom nobody in the pool has
    geo = [("gram_power", float(rng.choice([1.1, 1.2, 1.3, 1.5, 2.0]))),
           ("gram_clip", int(rng.choice([0, 9, 10, 11, 12]))),
           ("head_agg", str(rng.choice(["sign", "procrustes", "gram_mean", "median", "trimmed",
                                        "agree"]))),
           ("row_scale", str(rng.choice(["none", "unit"])))]
    atom, val = geo[int(rng.integers(0, len(geo)))]
    cands.append(inject(C, atom, val, f"S03_{tag}_geo"))
    # numeric mutation on a knob that can move
    knobs = ["ema", "view_consistency", "gram_power", "gram_clip", "heads"]
    cands.append(mutate(A, knobs[int(rng.integers(0, len(knobs)))],
                        [0.8, 1.2, 1.5][int(rng.integers(0, 3))], f"S04_{tag}_mut"))
    cands.append(crossover(C, D, rng, f"S05_{tag}_cross2"))

    out = []
    for c in cands:
        cur = clamp(c)
        for attempt in range(10):
            if L.work(cur) <= L.WORK_BUDGET and sig(cur) not in taken:
                break
            cur = clamp(mutate(cur, "ema" if attempt % 2 else "gram_power",
                               [1.2, 0.9, 1.5][attempt % 3], f"{cur.name}_n{attempt + 1}"))
            cur.note = f"{c.note} | nudged x{attempt + 1}"
        if L.work(cur) <= L.WORK_BUDGET and sig(cur) not in taken:
            taken.add(sig(cur))
            out.append(cur)
    return out


def main() -> None:
    LOGS.mkdir(exist_ok=True)
    tee = Tee(LOGS / "m5_campaign2.log")
    sys.stdout = tee
    print("=" * 112)
    print("M5 CYCLE 2 — ten more generations, seeded with cycle 1's finalists plus geometric arithmetic")
    print(f"numpy {np.__version__} · budget {L.WORK_BUDGET} gradient passes · pop {POP} · "
          f"generations {N_GENERATIONS} · holdout {L.HOLDOUT_SEEDS[0]}-{L.HOLDOUT_SEEDS[-1]}")
    print("=" * 112)

    worlds = {f: L.World(f) for f in L.FAMILIES}
    raw_res = L.evaluate(L.Genome(name="raw_ref"), worlds, floor=False)
    raw = L.summarise(raw_res)
    bl = json.loads((JSON / "m3_baselines.json").read_text(encoding="utf-8"))
    bar_name, bar = None, 1e9
    for n, r in bl["results"].items():
        if n in ("B00_m1_anchor", "B20_ceiling_floor"):
            continue
        if r["summary"]["pip"] < bar:
            bar_name, bar = n, r["summary"]["pip"]
    print(f"\nraw {raw['pip']:.4f} · bar to beat {bar_name} {bar:.4f} · floor "
          f"{bl['results']['B20_ceiling_floor']['summary']['pip']:.4f}")

    scorer = Scorer(worlds, raw, bar, raw_res["rows"])
    rng = np.random.default_rng(2024)
    population = seed_population()
    generations, genealogy = [], []

    for gen in range(N_GENERATIONS + 1):
        rows = []
        for g in population:
            clamp(g)
            if L.work(g) > L.WORK_BUDGET:
                continue
            r = scorer.run(g)
            r["summary"]["note"] = g.note
            r["summary"]["arith"] = L.arithmetic_cost(g)
            rows.append(r)
        # ties are exact and common (many genomes are arithmetically identical), so break them by
        # name: otherwise a 1e-16 jitter in the BLAS reduction re-orders the population and the
        # whole genealogy diverges.
        rows.sort(key=lambda r: (not r["summary"]["eligible"],
                                 round(r["summary"]["pip"], 12), r["summary"]["method"]))
        for i, r in enumerate(rows, 1):
            r["summary"]["rank"] = i

        print(f"\n{'=' * 112}\nGENERATION {gen}  ({len(rows)} tested)")
        print(f"{'rk':<4}{'method':<22}{'pip':>8}{'vs raw':>9}{'vs bar':>9}{'rho':>8}{'J@10':>8}"
              f"{'classNN':>9}{'fid':>7}{'rank':>6}{'elig':>6}  arithmetic")
        for r in rows:
            s = r["summary"]
            print(f"{s['rank']:<4}{s['method']:<22}{s['pip']:>8.4f}"
                  f"{100 * s['gain_vs_raw']:>8.1f}%{100 * s['gain_vs_bar']:>8.1f}%"
                  f"{s['rho']:>8.4f}{s['jaccard@10']:>8.4f}{s['class_nn_purity']:>9.4f}"
                  f"{s['fidelity']:>7.3f}{s['effective_rank']:>6.2f}"
                  f"{'yes' if s['eligible'] else 'NO':>6}  {s['arith']}")

        generations.append({"generation": gen,
                            "rows": [{k: v for k, v in r["summary"].items()} for r in rows]})

        pool = [r for r in rows if r["summary"]["eligible"] and not r["summary"]["post_only"]]
        pool = pool if len(pool) >= SURVIVORS else rows
        survivors = [next(g for g in population if g.name == r["summary"]["method"])
                     for r in pool[:SURVIVORS]]
        culled = [r["summary"]["method"] for r in pool[SURVIVORS:]]
        print(f"  survivors: {[g.name for g in survivors]}")
        print(f"  culled   : {culled or '—'}")

        if gen == N_GENERATIONS:
            final = survivors
            break

        taken = {sig(g) for g in survivors}
        offspring = breed(survivors, gen, rng, taken)
        population = survivors + offspring
        k = 0
        while len(population) < POP and k < 40:
            k += 1
            cand = clamp(mutate(survivors[k % SURVIVORS],
                                ["ema", "heads", "gram_power", "gram_clip"][k % 4],
                                [1.2, 0.8, 1.5, 0.9][k % 4], f"S{k % 9 + 6}_c2g{gen + 1}_top"))
            if L.work(cand) <= L.WORK_BUDGET and sig(cand) not in taken:
                taken.add(sig(cand))
                population.append(cand)
        population = population[:POP]
        genealogy.append({"generation": gen, "survivors": [g.name for g in survivors],
                          "culled": culled,
                          "offspring": [{"name": g.name, "note": g.note} for g in offspring]})

    # ------------------------------------------------------------------ holdout
    print("\n" + "=" * 112)
    print("HOLDOUT — seeds 900-907")
    hold_w = {f: L.World(f) for f in L.FAMILIES}
    hold_raw = L.summarise(L.evaluate(L.Genome(name="raw"), hold_w, seeds=L.HOLDOUT_SEEDS, floor=False))
    hold_bl = {}
    for name, g in {"B04_pca_init": L.Genome(name="B04_pca_init", init="pca"),
                    "B19_known_combo": L.Genome(name="B19_known_combo", init="pca", ema=0.8),
                    "B20_ceiling_floor": L.Genome(name="B20_ceiling_floor", init="pca", batch=144,
                                                  deterministic_dropout=True)}.items():
        hold_bl[name] = L.summarise(L.evaluate(g, hold_w, seeds=L.HOLDOUT_SEEDS, floor=False))
    prev5 = json.loads((JSON / "m4_refined.json").read_text(encoding="utf-8"))["final5"]

    final_rows = []
    for g in final:
        r = L.evaluate(g, hold_w, seeds=L.HOLDOUT_SEEDS, floor=True)
        s = L.summarise(r)
        s["method"] = g.name
        s["note"] = g.note
        s["arith"] = L.arithmetic_cost(g)
        s["genome"] = {**{k: getattr(g, k) for k in NEW_KNOBS},
                       "steps": g.steps, "lr": g.lr}
        s["gain_vs_raw_holdout"] = (hold_raw["pip"] - s["pip"]) / hold_raw["pip"]
        s["gain_vs_bar_holdout"] = (hold_bl["B19_known_combo"]["pip"] - s["pip"]) / hold_bl["B19_known_combo"]["pip"]
        final_rows.append({"summary": s, "rows": r["rows"]})

    print(f"{'method':<22}{'pip':>8}{'vs raw':>9}{'vs combo':>10}{'rho':>8}{'J@10':>8}"
          f"{'classNN':>9}{'fid':>7}{'rank':>6}")
    for n, s in [("raw", hold_raw)] + list(hold_bl.items()):
        print(f"{n:<22}{s['pip']:>8.4f}"
              f"{100 * (hold_raw['pip'] - s['pip']) / hold_raw['pip']:>8.1f}%"
              f"{100 * (hold_bl['B19_known_combo']['pip'] - s['pip']) / hold_bl['B19_known_combo']['pip']:>9.1f}%"
              f"{s['rho']:>8.4f}{s['jaccard@10']:>8.4f}{s['class_nn_purity']:>9.4f}"
              f"{s['fidelity']:>7.3f}{s['effective_rank']:>6.2f}  baseline")
    for r in sorted(final_rows, key=lambda r: r["summary"]["pip"]):
        s = r["summary"]
        print(f"{s['method']:<22}{s['pip']:>8.4f}{100 * s['gain_vs_raw_holdout']:>8.1f}%"
              f"{100 * s['gain_vs_bar_holdout']:>9.1f}%{s['rho']:>8.4f}{s['jaccard@10']:>8.4f}"
              f"{s['class_nn_purity']:>9.4f}{s['fidelity']:>7.3f}{s['effective_rank']:>6.2f}"
              f"  {s['arith']}")

    (JSON / "m5_campaign2.json").write_text(json.dumps(
        {"config": {"work_budget": L.WORK_BUDGET, "generations": N_GENERATIONS,
                    "search_seeds": list(L.SEARCH_SEEDS), "holdout_seeds": list(L.HOLDOUT_SEEDS),
                    "bar": {"name": bar_name, "pip": bar}, "raw": raw},
         "generations": generations, "genealogy": genealogy,
         "final_search": [{k: v for k, v in f.items() if k != "rows"} for f in final_rows],
         "final_holdout": final_rows, "holdout_baselines": hold_bl, "holdout_raw": hold_raw,
         "cycle1_final5": prev5}, indent=1, default=float), encoding="utf-8")

    lines = ["generation,rank,method,pip,rho,jaccard10,class_nn,fidelity,effective_rank,hubness,"
             "gain_vs_raw,gain_vs_bar,eligible,fails,arith,note"]
    for g_ in generations:
        for r in g_["rows"]:
            lines.append(",".join([
                str(g_["generation"]), str(r["rank"]), r["method"], f"{r['pip']:.6g}",
                f"{r['rho']:.6g}", f"{r['jaccard@10']:.6g}", f"{r['class_nn_purity']:.6g}",
                f"{r['fidelity']:.6g}", f"{r['effective_rank']:.6g}", f"{r['hubness_skew@10']:.6g}",
                f"{r['gain_vs_raw']:.4g}", f"{r['gain_vs_bar']:.4g}", str(r["eligible"]),
                "|".join(r["fails"]), f"\"{r['arith']}\"",
                '"' + (r.get("note") or "").replace(",", ";")[:150] + '"']))
    (CSV / "m5_generations.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    hl = ["method,scope,pip,rho,jaccard10,class_nn,fidelity,effective_rank,hubness,w_paths,arithmetic"]
    for n, s in hold_bl.items():
        hl.append(f"{n},baseline,{s['pip']:.6g},{s['rho']:.6g},{s['jaccard@10']:.6g},"
                  f"{s['class_nn_purity']:.6g},{s['fidelity']:.6g},{s['effective_rank']:.6g},"
                  f"{s['hubness_skew@10']:.6g},,baseline")
    hl.append(f"raw,baseline,{hold_raw['pip']:.6g},{hold_raw['rho']:.6g},{hold_raw['jaccard@10']:.6g},"
              f"{hold_raw['class_nn_purity']:.6g},{hold_raw['fidelity']:.6g},"
              f"{hold_raw['effective_rank']:.6g},{hold_raw['hubness_skew@10']:.6g},,raw")
    for r in final_rows:
        s = r["summary"]
        hl.append(f"{s['method']},candidate,{s['pip']:.6g},{s['rho']:.6g},{s['jaccard@10']:.6g},"
                  f"{s['class_nn_purity']:.6g},{s['fidelity']:.6g},{s['effective_rank']:.6g},"
                  f"{s['hubness_skew@10']:.6g},{s['w_paths']:.6g},\"{s['arith']}\"")
    (CSV / "m5_final_holdout.csv").write_text("\n".join(hl) + "\n", encoding="utf-8")
    print(f"\nwrote {JSON / 'm5_campaign2.json'} · {CSV / 'm5_generations.csv'} · "
          f"{CSV / 'm5_final_holdout.csv'} · {LOGS / 'm5_campaign2.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
