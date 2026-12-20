"""Command line: `spex-recipe` answers 'what should I run', `spex-export` rewrites the repo's result tables.

    python -m spex.cli recipe --corpus agnews --goal reproducibility --drift 0.08
    python -m spex.cli recipe --list
    python -m spex.cli compare --corpus 20ng
    python -m spex.cli export --out results/tables
"""
import argparse
import csv
import json
import pathlib
import sys

from .data import ARMS, CORPORA
from .metrics import matched
from .recipe import frontier, recommend, TABLE_VERSION


def _fmt(v, nd=4):
    return "n/a" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def cmd_recipe(args):
    if args.list:
        print(f"table: {TABLE_VERSION}\n")
        print(f"{'corpus':10s} {'lever':7s} {'drift window':>18s} {'PIP window':>18s} {'class-NN window':>18s}")
        for c in CORPORA:
            for lev in sorted({a['lever'] for a in ARMS if a['corpus'] == c}):
                rs = [a for a in ARMS if a['corpus'] == c and a['lever'] == lev]
                print(f"{c:10s} {lev:7s} "
                      f"{min(r['drift'] for r in rs):8.4f}-{max(r['drift'] for r in rs):8.4f} "
                      f"{min(r['pip'] for r in rs):8.4f}-{max(r['pip'] for r in rs):8.4f} "
                      f"{min(r['class_nn'] for r in rs):8.3f}-{max(r['class_nn'] for r in rs):8.3f}")
        return 0
    try:
        r = recommend(args.corpus, args.goal, args.drift, args.steps)
    except ValueError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(f"recipe · {r['corpus']} · goal {r['goal']} · target drift {r['target_drift']:.3f}\n")
    print(f"  temperature   {_fmt(r['temperature'])}  ({r['temp_mode']})")
    print(f"  learning rate {r['lr']:.2e}")
    print(f"  steps         {r['steps']}  batch 32")
    print(f"  expected      PIP {_fmt(r['expected_pip'])}  class-NN {_fmt(r['expected_class_nn'], 3)}")
    if "vs_default_dpip" in r:
        print(f"  vs T=0.05 at matched drift: dPIP {r['vs_default_dpip']:+.1%}  "
              f"dclass-NN {r['vs_default_dclass_nn']:+.3f}")
    print(f"\n  {r['note']}")
    if r.get("corpus_note") and "NO quality headroom" in r["corpus_note"]:
        print(f"  !! {r['corpus_note']}")
    print(f"\n  measured window: drift {r['measured_window'][0]:.4f}-{r['measured_window'][1]:.4f}"
          f"  ·  table {TABLE_VERSION}")
    print("\n  Stop when drift reaches the target: drift, not loss, is the comparable quantity.")
    return 0


def cmd_compare(args):
    dom, allp = frontier(args.corpus)
    print(f"matched-drift comparison · {args.corpus} · reference T=0.05\n")
    print(f"  {'lever':8s} {'dPIP':>9s} {'dclass-NN':>10s}  verdict")
    rows = [dict(a, lever=a["lever"]) for a in ARMS if a["corpus"] == args.corpus]
    m = matched(rows, ref="t050")
    for lev, (dp, dq, n) in sorted(m.items(), key=lambda kv: kv[1][0]):
        verdict = ("genuine stabiliser" if dp <= -0.10 and dq >= -0.005 else
                   "stability bought with quality" if dp <= -0.10 else
                   "same as training less" if abs(dp) < 0.10 else
                   "quality end: pays spread" if dq > 0.005 else
                   "hurts: more spread, no quality")
        print(f"  {lev:8s} {dp:+9.1%} {dq:+10.3f}  {verdict}   ({n} matched points)")
    print(f"\n  non-dominated levers (mean over their own arms, no interpolation): "
          + ", ".join(p["lever"] for p in dom))
    return 0


def cmd_export(args):
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    f = out / "temperature_arms.csv"
    with f.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ARMS[0]))
        w.writeheader()
        w.writerows(ARMS)
    meta = out / "temperature_table.json"
    meta.write_text(json.dumps({"table": TABLE_VERSION, "arms": list(ARMS)}, indent=1))
    print(f"wrote {f} and {meta}  ({len(ARMS)} measured arms)")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="spex", description="The measured temperature horizon for "
                                                         "sphere-constrained contrastive fine-tuning.")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("recipe", help="what to run, given a goal and a drift budget")
    r.add_argument("--corpus", default="agnews", choices=list(CORPORA))
    r.add_argument("--goal", default="reproducibility", choices=["accuracy", "reproducibility", "default"])
    r.add_argument("--drift", type=float, default=0.08)
    r.add_argument("--steps", type=int, default=150)
    r.add_argument("--list", action="store_true", help="print every measured window")
    r.set_defaults(func=cmd_recipe)
    c = sub.add_parser("compare", help="matched-drift comparison of every lever on a corpus")
    c.add_argument("--corpus", default="agnews", choices=list(CORPORA))
    c.set_defaults(func=cmd_compare)
    e = sub.add_parser("export", help="rewrite the repository's result tables from the measured data")
    e.add_argument("--out", default="results/tables")
    e.set_defaults(func=cmd_export)
    a = p.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    raise SystemExit(main())
