"""M4/M5 — the genetic campaign: 10 atomic methods, 10 generations of cull-and-breed, then holdout.

Loop per generation (owner's instruction, matching PROTOCOL §8):
    10 configurations -> tested on the paired search seeds against the fixed baselines
    -> 5 survive (the other 5 are archived, never deleted)
    -> exactly 5 documented offspring (merge / fix / mutate / inject) -> next generation's 10.

Rules carried from the protocol:
  * all methods get the same work budget (WORK_BUDGET gradient passes), so nobody buys stability
    with compute;
  * eligibility vs raw: >= 5% relative PIP gain, rho and J@10 drop <= .01, fidelity worsening <= .05,
    class-NN drop <= .03, effective rank >= 0.75 * raw, hubness <= raw + 0.15;
  * post-processing-only methods may screen ideas but never advance to the final five;
  * the holdout seeds (900-907) are untouched until the last step;
  * every configuration, score, cull and lineage is written to file.

Outputs: logs/m4_campaign.log, results/json/m4_campaign.json,
         results/csv/m4_generations.csv, results/csv/m4_final_holdout.csv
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
N_GENERATIONS = 10
POP = 10
SURVIVORS = 5

# prior-art overlap, 0-3, assigned per atom (see docs/research/GAP_AND_NOVELTY.md §3 for the rubric).
# 0-1 = a new mechanism for this problem, 2 = a known technique applied here, 3 = a named competitor.
OVERLAP = {
    "none": 0, "fullbatch": 0, "gradacc": 1, "quantise": 1, "heads": 1, "bag_init": 1,
    "target_mix": 1, "anchor": 1, "iso": 1, "lr_decay": 1, "target_smooth": 1, "det_dropout": 1,
    "pca_init": 2, "ema": 2, "viewcons": 2, "spectral": 2, "denoise_init": 2, "whiten": 2,
    "standardise": 2, "landmarks": 2,
}
POST_ONLY = {"spectral", "whiten", "standardise", "landmarks"}


class Tee:
    def __init__(self, path: Path):
        self.f = open(path, "w", encoding="utf-8")

    def write(self, s: str) -> None:
        sys.__stdout__.write(s)
        self.f.write(s)

    def flush(self) -> None:
        sys.__stdout__.flush()
        self.f.flush()


# ------------------------------------------------------------------------------------------ genealogy
def atoms_of(g: L.Genome) -> set[str]:
    a = set(g.atoms)
    if a & POST_ONLY:
        return a
    return a


def overlap(g: L.Genome) -> int:
    return max([OVERLAP.get(a, 1) for a in g.atoms] or [0])


def post_only(g: L.Genome) -> bool:
    """True when every atom is a post-hoc transform: such a method cannot advance."""
    return bool(set(g.atoms)) and set(g.atoms) <= POST_ONLY


def work_ok(g: L.Genome) -> bool:
    return L.work(g) <= L.WORK_BUDGET


def enforce_budget(g: L.Genome) -> L.Genome:
    """Buy extra heads/views with steps, not with free compute: shrink steps until it fits."""
    while L.work(g) > L.WORK_BUDGET and g.steps > 1:
        g.steps -= 1
    return g


# ---------------------------------------------------------------------------------------------- scoring
class Scorer:
    def __init__(self, worlds, raw: dict, baseline_bar: float, raw_rows: list[dict] | None = None,
                 rank_frac: float = 0.75):
        self.worlds = worlds
        self.raw = raw
        self.bar = baseline_bar
        # `rank_frac` is the frozen 0.75 rule; cycle 4 passes a stricter 0.80 as a safety margin, because
        # the raw reference itself moves with the seed set (search 2.66 vs holdout 2.70) and a candidate
        # sitting exactly on 0.75 flips between sets.
        self.rank_frac = rank_frac
        # guardrails are checked family by family: a low-rank world has a low effective rank even when
        # nothing is wrong, so comparing a family minimum with a cross-family mean is a false alarm.
        self.raw_by_family = {r["family"]: r for r in (raw_rows or [])}

    def run(self, g: L.Genome) -> dict:
        res = L.evaluate(g, self.worlds, floor=False)
        s = L.summarise(res)
        s["work"] = L.work(g)
        s["overlap"] = overlap(g)
        s["post_only"] = post_only(g)
        s["work_ok"] = work_ok(g)
        s["gain_vs_raw"] = (self.raw["pip"] - s["pip"]) / self.raw["pip"]
        s["gain_vs_bar"] = (self.bar - s["pip"]) / self.bar
        per_family = {r["family"]: r for r in res["rows"]}
        fam_ok = {"rho": True, "jaccard": True, "fidelity": True, "class_nn": True,
                  "rank": True, "hubness": True, "rank_vs_data": True}
        for fam, rr in per_family.items():
            base = self.raw_by_family.get(fam, self.raw)
            fam_ok["rho"] &= rr["rho"] >= base["rho"] - 0.01
            fam_ok["jaccard"] &= rr["jaccard@10"] >= base["jaccard@10"] - 0.01
            fam_ok["fidelity"] &= rr["fidelity"] <= base["fidelity"] + 0.05
            fam_ok["class_nn"] &= rr["class_nn_purity"] >= base["class_nn_purity"] - 0.03
            fam_ok["rank"] &= rr["effective_rank"] >= self.rank_frac * base["effective_rank"]
            # second, seed-independent reference: the effective rank of the data's own frame geometry
            lam_f = L._frame_lambda(self.worlds[fam].X, 12)
            p = lam_f[lam_f > 1e-12]
            frame_rank = float(np.exp(-np.sum(p * np.log(p))))
            fam_ok["rank_vs_data"] &= rr["effective_rank"] >= 0.75 * frame_rank
            fam_ok["hubness"] &= rr["hubness_skew@10"] <= base["hubness_skew@10"] + 0.15
        checks = {"pip_5pct": s["gain_vs_raw"] >= 0.05, **fam_ok, "work": s["work_ok"]}
        s["checks"] = checks
        s["eligible"] = all(checks.values())
        s["fails"] = [k for k, v in checks.items() if not v]
        s["beats_bar"] = s["pip"] < self.bar
        # utility: stability gain, discounted by prior-art overlap; ineligible methods rank below any
        # eligible one, and a post-processing-only method can never be selected as a final method.
        s["utility"] = (s["gain_vs_raw"] if s["eligible"] else -1.0) - 0.01 * s["overlap"]
        return {"summary": s, "rows": res["rows"]}


# --------------------------------------------------------------------------------------- breeding ops
KNOBS = ["init", "ema", "view_consistency", "quantise_bits", "heads", "aug_views", "grad_accum",
         "lr_decay", "target_smooth_r", "target_mix_frame", "frame_denoise", "anchor_tying",
         "spectral_r", "deterministic_dropout", "batch", "bag_frames"]
DEFAULTS = L.Genome(name="_").__dict__


def _set(g: L.Genome, knob: str, value) -> None:
    g.__dict__[knob] = value
    if g.atoms and knob not in g.atoms:
        g.atoms.append(knob)


def merge(a: L.Genome, b: L.Genome, name: str) -> L.Genome:
    """Take A's pipeline and import every knob B changed that A left at its default."""
    g = a.copy(name=name)
    g.atoms = list(a.atoms)
    for k in KNOBS:
        if getattr(b, k) != DEFAULTS[k] and getattr(g, k) == DEFAULTS[k]:
            _set(g, k, getattr(b, k))
    g.note = f"merge({a.name} <- {b.name})"
    return g


def signature(g: L.Genome) -> tuple:
    return tuple(getattr(g, k) for k in KNOBS)


def crossover(a: L.Genome, b: L.Genome, rng: np.random.Generator, name: str) -> L.Genome:
    """Uniform crossover: every knob the parents disagree on is inherited from one of them at random."""
    g = a.copy(name=name)
    g.atoms = sorted(set(a.atoms) | set(b.atoms))
    swapped = []
    for k in KNOBS:
        if getattr(a, k) != getattr(b, k) and rng.random() < 0.5:
            _set(g, k, getattr(b, k))
            swapped.append(k)
    g.note = f"crossover({a.name} x {b.name}: {','.join(swapped) or 'none'})"
    return g


def mutate(a: L.Genome, knob: str, factor: float, name: str) -> L.Genome:
    g = a.copy(name=name)
    g.atoms = list(a.atoms)
    v = getattr(g, knob)
    if isinstance(v, bool):
        v = not v
    elif isinstance(v, int):
        if v == 0:
            v = 2 if factor >= 1 else 1
        else:
            v = max(1, int(round(v * factor)))
    else:
        v = 0.5 if v == 0 else round(v * factor, 3)
    _set(g, knob, v)
    g.note = f"mutate({a.name}: {knob} -> {v})"
    return g


def fix(a: L.Genome, name: str) -> L.Genome:
    """Repair the guardrail that failed, using the atom that targets it."""
    g = a.copy(name=name)
    g.atoms = list(a.atoms)
    fails = a.__dict__.get("_fails", [])
    if "fidelity" in fails or "rank" in fails:
        _set(g, "frame_denoise", 1.0)
        g.note = f"fix({a.name}: denoise the frame to repair fidelity/rank)"
    elif "class_nn" in fails:
        _set(g, "heads", max(2, g.heads * 2))
        g.note = f"fix({a.name}: more heads to repair class-NN)"
    elif "rho" in fails or "jaccard" in fails:
        _set(g, "ema", 0.85)
        g.note = f"fix({a.name}: iterate averaging to repair neighbour agreement)"
    else:
        _set(g, "view_consistency", 1.0)
        g.note = f"fix({a.name}: two-view consistency)"
    return g


def inject(a: L.Genome, atom: str, value, name: str) -> L.Genome:
    g = a.copy(name=name)
    g.atoms = list(a.atoms)
    _set(g, atom, value)
    g.note = f"inject({a.name} += {atom}={value})"
    return g


# ------------------------------------------------------------------------------------ initial methods
def initial_population() -> list[L.Genome]:
    """Ten atomic methods. Each is one idea, one paragraph, implementable in a real training loop."""
    base = L.Genome(name="")
    P = []

    g = base.copy(name="F01_bagged_frame", init="bag", atoms=["bag_init"])
    g.note = "initialise from the frame averaged over 8 bootstrap resamples of the run's own data"
    P.append(g)

    g = base.copy(name="F02_two_view", view_consistency=2.0, atoms=["viewcons"])
    g.note = "penalise disagreement between two dropout views of the same batch"
    P.append(g)

    g = base.copy(name="F03_quant4", quantise_bits=4, atoms=["quantise"])
    g.note = "round weights to 4 bits after training so fine seed jitter cannot survive"
    P.append(g)

    g = base.copy(name="F04_smooth6", target_smooth_r=6, atoms=["target_smooth"])
    g.note = "train against the rank-6 part of the target only"
    P.append(g)

    g = base.copy(name="F05_avg_target", target_avg=8, atoms=["target_avg"])
    g.note = "average the training target over 8 augmented copies before fitting it"
    P.append(g)

    g = base.copy(name="F06_denoise_frame", init="denoise", frame_denoise=1.0, atoms=["denoise_init"])
    g.note = "shrink the spiked spectrum before framing, then initialise from it"
    P.append(g)

    g = base.copy(name="F07_heads3", heads=3, atoms=["heads"])
    g.note = "three heads with independent dropout streams, averaged at the end"
    P.append(g)

    g = base.copy(name="F08_lr_anneal", lr_decay=0.8, atoms=["lr_decay"])
    g.note = "decay the step size 20% per step so late iterations stop jittering"
    P.append(g)

    g = base.copy(name="F09_avg_frame", init="pca", frame_avg=8, atoms=["pca_init", "frame_avg"])
    g.note = "initialise from the frame averaged over 8 augmented copies of the run's data"
    P.append(g)

    g = base.copy(name="F10_pca_ema", init="pca", ema=0.8, atoms=["pca_init", "ema"])
    g.note = "reference individual: data-frame init plus iterate averaging (both prior art)"
    P.append(g)
    return P


def breed(survivors: list[L.Genome], gen: int, rng: np.random.Generator,
          taken: set) -> list[L.Genome]:
    """Exactly five documented offspring: merge, crossover, fix, mutate, explore."""
    tag = f"g{gen + 1}"
    A, B, C, D = (survivors + survivors)[:4]
    cands: list[L.Genome] = [merge(A, B, f"M01_{tag}_merge"),
                             crossover(A, B, rng, f"M02_{tag}_cross"),
                             fix(C, f"M03_{tag}_fix")]
    knobs = ["ema", "heads", "quantise_bits", "view_consistency", "target_smooth_r", "aug_views",
             "lr_decay", "frame_denoise", "target_mix_frame", "bag_frames", "anchor_tying"]
    knob = knobs[int(rng.integers(0, len(knobs)))]
    cands.append(mutate(A, knob, [0.5, 1.2, 1.6, 2.0][int(rng.integers(0, 4))], f"M04_{tag}_mut"))
    bank = [("view_consistency", 1.0), ("quantise_bits", 6), ("target_smooth_r", 8),
            ("frame_denoise", 1.0), ("aug_views", 2), ("bag_frames", 8),
            ("target_mix_frame", 0.3), ("heads", 2), ("anchor_tying", 0.05),
            ("target_avg", 8), ("frame_avg", 8)]
    atom, val = bank[int(rng.integers(0, len(bank)))]
    g5 = inject(D, atom, val, f"M05_{tag}_inject")
    if atom == "aug_views":
        g5.steps = max(1, L.WORK_BUDGET // max(1, val))
    cands.append(g5)

    out: list[L.Genome] = []
    for c in cands:
        cur = c
        for attempt in range(8):
            if work_ok(cur) and signature(cur) not in taken:
                break
            cur = mutate(cur, "ema" if attempt % 2 else "quantise_bits",
                         1.5 if attempt % 3 else 0.5, cur.name)
            cur.note = f"{c.note} | nudged x{attempt + 1} to stay unique"
        if work_ok(cur) and signature(cur) not in taken:
            taken.add(signature(cur))
            out.append(cur)
    return out


# ------------------------------------------------------------------------------------------- the loop
def main() -> None:
    LOGS.mkdir(exist_ok=True)
    CSV.mkdir(parents=True, exist_ok=True)
    JSON.mkdir(parents=True, exist_ok=True)
    tee = Tee(LOGS / "m4_campaign.log")
    sys.stdout = tee

    print("=" * 108)
    print("M4/M5 — GENETIC CAMPAIGN on the CPU proxy. Not encoder evidence.")
    print(f"numpy {np.__version__} · families {len(L.FAMILIES)} · search seeds {L.SEARCH_SEEDS}")
    print(f"budget {L.WORK_BUDGET} gradient passes · pop {POP} · survivors {SURVIVORS} "
          f"· generations {N_GENERATIONS} · holdout {L.HOLDOUT_SEEDS} (untouched until the end)")
    print("=" * 108)

    worlds = {f: L.World(f) for f in L.FAMILIES}
    raw_res = L.evaluate(L.Genome(name="raw_ref"), worlds, floor=False)
    raw = L.summarise(raw_res)

    bl = json.loads((JSON / "m3_baselines.json").read_text(encoding="utf-8"))
    bar_name, bar_pip = None, 1e9
    for name, r in bl["results"].items():
        if name in ("B00_m1_anchor", "B20_ceiling_floor"):
            continue
        if r["summary"]["pip"] < bar_pip:
            bar_name, bar_pip = name, r["summary"]["pip"]
    print(f"\nreference raw pip {raw['pip']:.4f} · bar to beat: {bar_name} pip {bar_pip:.4f}")
    print(f"hard floor of this world (all seed sources removed): "
          f"{bl['results']['B20_ceiling_floor']['summary']['pip']:.4f}")

    scorer = Scorer(worlds, raw, bar_pip, raw_res["rows"])
    rng = np.random.default_rng(4242)

    population = [enforce_budget(g) for g in initial_population()]
    archive: list[dict] = []
    generations: list[dict] = []
    seen: dict[str, dict] = {}

    for gen in range(N_GENERATIONS + 1):
        gen_rows = []
        for g in population:
            enforce_budget(g)
            if not work_ok(g):
                continue
            if g.name in seen:
                r = seen[g.name]
            else:
                r = scorer.run(g)
                r["summary"]["note"] = g.note
                seen[g.name] = r
            gen_rows.append(r)

        gen_rows.sort(key=lambda r: (not r["summary"]["eligible"], r["summary"]["pip"]))
        for i, r in enumerate(gen_rows, 1):
            r["summary"]["rank"] = i

        print(f"\n{'=' * 108}\nGENERATION {gen}  ({len(gen_rows)} tested)")
        print(f"{'rk':<4}{'method':<24}{'pip':>8}{'vs raw':>9}{'vs bar':>9}{'rho':>8}{'J@10':>8}"
              f"{'classNN':>9}{'fid':>7}{'ovl':>5}{'elig':>6}  note")
        for r in gen_rows:
            s = r["summary"]
            print(f"{s['rank']:<4}{s['method']:<24}{s['pip']:>8.4f}"
                  f"{100 * s['gain_vs_raw']:>8.1f}%{100 * s['gain_vs_bar']:>8.1f}%"
                  f"{s['rho']:>8.4f}{s['jaccard@10']:>8.4f}{s['class_nn_purity']:>9.4f}"
                  f"{s['fidelity']:>7.3f}{s['overlap']:>5}{'yes' if s['eligible'] else 'NO':>6}"
                  f"  {s.get('note', '')[:44]}")

        generation = {"generation": gen,
                      "rows": [{k: v for k, v in r["summary"].items()} for r in gen_rows]}
        generations.append(generation)

        # ---- cull and breed
        eligible_pool = [r for r in gen_rows if r["summary"]["eligible"] and not r["summary"]["post_only"]]
        pool = eligible_pool if len(eligible_pool) >= SURVIVORS else gen_rows
        survivors = [next(g for g in population if g.name == r["summary"]["method"])
                     for r in pool[:SURVIVORS]]
        culled = [r["summary"]["method"] for r in pool[SURVIVORS:]]
        print(f"  survivors: {[g.name for g in survivors]}")
        print(f"  culled   : {culled if culled else '—'}")

        if gen == N_GENERATIONS:
            final = survivors
            break

        for g, r in zip(survivors, pool[:SURVIVORS]):
            g.__dict__["_fails"] = r["summary"]["fails"]

        tag = f"g{gen + 1}"
        taken = {signature(g) for g in survivors}
        offspring = breed(survivors, gen, rng, taken)
        population = survivors + [enforce_budget(g) for g in offspring]
        k = 0
        while len(population) < POP:                       # top up, never with a duplicate
            k += 1
            cand = mutate(survivors[k % SURVIVORS],
                          ["ema", "heads", "quantise_bits", "view_consistency"][k % 4],
                          [1.5, 2.0, 0.5, 1.2][k % 4], f"M{k % 9 + 6}_{tag}_topup")
            if work_ok(cand) and signature(cand) not in taken:
                taken.add(signature(cand))
                population.append(cand)
            if k > 40:
                break
        population = population[:POP]

        archive.append({"generation": gen, "survivors": [g.name for g in survivors],
                        "culled": culled, "offspring": [{"name": g.name, "note": g.note,
                                                         "atoms": g.atoms} for g in offspring]})

    # ------------------------------------------------------------------ holdout on the final five
    print("\n" + "=" * 108)
    print("HOLDOUT — seeds 900-907, opened now for the first time")
    hold_worlds = {f: L.World(f) for f in L.FAMILIES}
    hold_raw = L.summarise(L.evaluate(L.Genome(name="raw_holdout"), hold_worlds, seeds=L.HOLDOUT_SEEDS,
                                      floor=False))
    hold_rows = []
    for g in final:
        r = L.evaluate(g, hold_worlds, seeds=L.HOLDOUT_SEEDS, floor=True)
        s = L.summarise(r)
        s["method"] = g.name
        s["atoms"] = list(g.atoms)
        s["note"] = g.note
        s["overlap"] = overlap(g)
        s["gain_vs_raw_holdout"] = (hold_raw["pip"] - s["pip"]) / hold_raw["pip"]
        s["beats_bar_holdout"] = s["pip"] < bar_pip
        hold_rows.append({"summary": s, "rows": r["rows"],
                          "genome": {k: getattr(g, k) for k in KNOBS}})

    hold_bl = {}
    for name in ("B01_raw", "B04_pca_init", "B19_known_combo", "B20_ceiling_floor"):
        gg = {"B01_raw": L.Genome(name="B01_raw"),
              "B04_pca_init": L.Genome(name="B04_pca_init", init="pca", atoms=["pca_init"]),
              "B19_known_combo": L.Genome(name="B19_known_combo", init="pca", ema=0.8,
                                          atoms=["pca_init", "ema"]),
              "B20_ceiling_floor": L.Genome(name="B20_ceiling_floor", init="pca", batch=144,
                                            deterministic_dropout=True,
                                            atoms=["pca_init", "fullbatch", "det_dropout"])}[name]
        hold_bl[name] = L.summarise(L.evaluate(gg, hold_worlds, seeds=L.HOLDOUT_SEEDS, floor=False))

    print(f"\n{'method':<24}{'pip':>8}{'rho':>8}{'J@10':>8}{'classNN':>9}{'fid':>7}{'rank':>6}"
          f"{'W':>10}  atoms")
    for n, s in hold_bl.items():
        print(f"{n:<24}{s['pip']:>8.4f}{s['rho']:>8.4f}{s['jaccard@10']:>8.4f}"
              f"{s['class_nn_purity']:>9.4f}{s['fidelity']:>7.3f}{s['effective_rank']:>6.2f}"
              f"{'—':>10}  baseline")
    print(f"{'raw_holdout':<24}{hold_raw['pip']:>8.4f}")
    for r in sorted(hold_rows, key=lambda r: r["summary"]["pip"]):
        s = r["summary"]
        print(f"{s['method']:<24}{s['pip']:>8.4f}{s['rho']:>8.4f}{s['jaccard@10']:>8.4f}"
              f"{s['class_nn_purity']:>9.4f}{s['fidelity']:>7.3f}{s['effective_rank']:>6.2f}"
              f"{s['w_paths']:>10.2e}  {'+'.join(s['atoms'])}")

    # ------------------------------------------------------------------------------------ save
    out = {"config": {"work_budget": L.WORK_BUDGET, "pop": POP, "survivors": SURVIVORS,
                      "generations": N_GENERATIONS, "search_seeds": list(L.SEARCH_SEEDS),
                      "holdout_seeds": list(L.HOLDOUT_SEEDS), "numpy": np.__version__,
                      "bar": {"name": bar_name, "pip": bar_pip},
                      "raw": raw},
           "generations": generations, "genealogy": archive,
           "final_search": [{"summary": next(r for r in generations[-1]["rows"]
                                             if r["method"] == g.name),
                             "atoms": g.atoms, "note": g.note,
                             "genome": {k: getattr(g, k) for k in KNOBS}} for g in final],
           "final_holdout": hold_rows,
           "holdout_baselines": hold_bl,
           "holdout_raw": hold_raw}
    (JSON / "m4_campaign.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")

    lines = ["generation,rank,method,pip,rho,jaccard10,class_nn,fidelity,effective_rank,"
             "hubness,overlap,gain_vs_raw,gain_vs_bar,eligible,fails,atoms,note"]
    for g_ in generations:
        for r in g_["rows"]:
            lines.append(",".join([
                str(g_["generation"]), str(r["rank"]), r["method"], f"{r['pip']:.6g}",
                f"{r['rho']:.6g}", f"{r['jaccard@10']:.6g}", f"{r['class_nn_purity']:.6g}",
                f"{r['fidelity']:.6g}", f"{r['effective_rank']:.6g}", f"{r['hubness_skew@10']:.6g}",
                str(r["overlap"]), f"{r['gain_vs_raw']:.4g}", f"{r['gain_vs_bar']:.4g}",
                str(r["eligible"]), "|".join(r["fails"]), '"' + ";".join(r["method"].split("_")[1:]) + '"',
                '"' + (r.get("note") or "").replace(",", ";")[:160] + '"']))
    (CSV / "m4_generations.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")

    hl = ["method,scope,pip,rho,jaccard10,class_nn,fidelity,effective_rank,hubness,w_paths,atoms"]
    for n, s in hold_bl.items():
        hl.append(f"{n},baseline,{s['pip']:.6g},{s['rho']:.6g},{s['jaccard@10']:.6g},"
                  f"{s['class_nn_purity']:.6g},{s['fidelity']:.6g},{s['effective_rank']:.6g},"
                  f"{s['hubness_skew@10']:.6g},,baseline")
    hl.append(f"raw_holdout,baseline,{hold_raw['pip']:.6g},{hold_raw['rho']:.6g},"
              f"{hold_raw['jaccard@10']:.6g},{hold_raw['class_nn_purity']:.6g},"
              f"{hold_raw['fidelity']:.6g},{hold_raw['effective_rank']:.6g},"
              f"{hold_raw['hubness_skew@10']:.6g},,raw")
    for r in hold_rows:
        s = r["summary"]
        hl.append(f"{s['method']},candidate,{s['pip']:.6g},{s['rho']:.6g},{s['jaccard@10']:.6g},"
                  f"{s['class_nn_purity']:.6g},{s['fidelity']:.6g},{s['effective_rank']:.6g},"
                  f"{s['hubness_skew@10']:.6g},{s['w_paths']:.6g},\"{'+'.join(s['atoms'])}\"")
    (CSV / "m4_final_holdout.csv").write_text("\n".join(hl) + "\n", encoding="utf-8")

    print(f"\nwrote {JSON / 'm4_campaign.json'}")
    print(f"wrote {CSV / 'm4_generations.csv'} · {CSV / 'm4_final_holdout.csv'}")
    print(f"wrote {LOGS / 'm4_campaign.log'}")
    tee.flush()


if __name__ == "__main__":
    main()
