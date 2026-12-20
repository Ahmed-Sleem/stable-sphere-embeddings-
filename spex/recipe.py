"""The horizon rule: choose the temperature from the goal, then the step size from the drift you will accept.

The rule, in the form we can defend:

  1. Temperature is a CHOICE, not a search. It picks a point on a frontier that is already measured:
     T = 0.005 buys quality and pays spread; T = 0.30 buys spread and pays nothing measurable.
     T = 0.10 is excluded -- it is a hole, not an interpolation point (bimodal, see results).
  2. Learning rate sets how far the run moves (drift). Pick it by targeting drift, not by tuning loss:
     two runs with the same drift are comparable; two runs with the same lr are not.
  3. Stop at the drift you targeted. Drift is the controlling variable; steps and lr are two ways to buy it.

`recommend()` does not fit a curve to that. It looks up the measured grid, interpolates inside a lever's own
drift window in log-lr, and refuses to leave the window.
"""
import math

from .data import ARMS
from .metrics import matched as _matched

TABLE_VERSION = "probes H, I, J, L = 59 measured arms, all-MiniLM-L6-v2, 150 steps, batch 32, 3 seeds"

GOALS = {
    "accuracy": "t005",
    "reproducibility": "t300",
    "default": "t050",
}
#: short, honest one-liners used by the CLI and the README
GOAL_TEXT = {
    "t005": "quality end: best class-NN, most spread. Use when one run is enough and accuracy is the point.",
    "t050": "the old default. Dominated at both ends: neither the best quality nor the cheapest spread.",
    "t300": "reproducibility end: 5-8x less spread at matched drift, quality unchanged. Use when seeds must agree.",
    "anneal": "schedule 0.30 -> 0.01. Loses to a constant 0.30 where quality has headroom; do not use.",
}


#: what each corpus can and cannot show. Measured, not assumed -- see docs/RESULTS.md.
CORPUS_NOTES = {
    "agnews": "4 topics, 16000 rows. Quality has headroom: the temperature reorders class-NN by 0.039.",
    "20ng": "6 categories, long documents truncated to 64 tokens. The largest quality headroom measured (0.15).",
    "emotion": ("6 fuzzy affect classes, short tweets. NO quality headroom: all 12 arms land in class-NN "
                "0.383-0.414 whatever the temperature or drift, so this corpus can test the spread axis only."),
    "bbc": ("5 news categories, only 1225 rows so the split was scaled to 980/196/49. QUALITY AXIS REVERSES: "
            "at matched drift class-NN RISES with temperature (0.669 at 0.20 to 0.810 at 0.80), the opposite of "
            "every larger corpus here. Its query set is 49 rows, so a 0.04 quality difference is at the noise "
            "edge. Drift was matched only across the three softest arms."),
    "yelp": ("5-way star rating, reviews truncated to 64 tokens. NO quality headroom (trained class-NN "
             "0.256-0.273 against a frozen 0.261), but the strongest spread result in the whole table: at "
             "matched drift the soft temperature is 86 % below the default. Spread axis only, same as emotion."),
}


def _lever_rows(corpus, lever):
    return [a for a in ARMS if a["corpus"] == corpus and a["lever"] == lever]


def _interp_lr(rows, drift_target):
    """Log-lr interpolation inside one lever's measured drift window. Returns None outside it."""
    rs = sorted(rows, key=lambda r: r["lr"])
    xs = [r["drift"] for r in rs]
    if not (xs[0] <= drift_target <= xs[-1]):
        return None
    logs = [math.log(r["lr"]) for r in rs]
    return math.exp(float(_interp(drift_target, xs, logs)))   # log-lr is the smooth coordinate, not lr


def _interp(x, xs, ys):
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            if xs[i + 1] == xs[i]:
                return ys[i]
            w = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + w * (ys[i + 1] - ys[i])
    return ys[-1] if x > xs[-1] else ys[0]


def _at_drift(rows, drift_target, key):
    rs = sorted(rows, key=lambda r: r["drift"])
    xs = [r["drift"] for r in rs]
    if not (xs[0] <= drift_target <= xs[-1]):
        return None
    return _interp(drift_target, xs, [r[key] for r in rs])


def recommend(corpus="agnews", goal="reproducibility", drift=0.08, steps=150):
    """The recipe for `corpus` at the requested goal and drift, with what it is expected to cost.

    Raises ValueError rather than extrapolating: if the requested drift is outside the measured window for
    that temperature on that corpus, the window is reported and nothing is recommended.
    """
    if corpus not in {a["corpus"] for a in ARMS}:
        raise ValueError(f"corpus {corpus!r} not measured; available: "
                         + ", ".join(sorted({a['corpus'] for a in ARMS})))
    lever = GOALS.get(goal, goal)
    rows = _lever_rows(corpus, lever)
    if not rows:
        raise ValueError(f"lever {lever!r} not measured on {corpus!r}")
    lr = _interp_lr(rows, drift)
    if lr is None:
        lo, hi = min(r["drift"] for r in rows), max(r["drift"] for r in rows)
        if abs(hi - lo) < 1e-9:
            raise ValueError(
                f"{corpus!r} was measured with one seed per arm, so {lever} has a single measured drift "
                f"({lo:.4f}) and no window to interpolate inside. Its arms are recorded as evidence (see "
                f"docs/RESULTS.md), not offered as recipes; ask for agnews or 20ng instead.")
        raise ValueError(
            f"drift {drift:.4f} is outside the measured window for {lever} on {corpus} "
            f"({lo:.4f}-{hi:.4f}); change the target, or measure the missing arms. Nothing is extrapolated.")
    ref = _lever_rows(corpus, "t050")
    out = {
        "corpus": corpus, "goal": goal, "lever": lever, "temperature": None,
        "temp_mode": rows[0]["temp_mode"], "lr": lr, "steps": steps, "target_drift": drift,
        "expected_drift": drift,
        "expected_pip": _at_drift(rows, drift, "pip"),
        "expected_class_nn": _at_drift(rows, drift, "class_nn"),
        "measured_window": (min(r["drift"] for r in rows), max(r["drift"] for r in rows)),
        "note": GOAL_TEXT.get(lever, ""), "table": TABLE_VERSION,
        "corpus_note": CORPUS_NOTES.get(corpus, ""),
    }
    out["temperature"] = 0.30 if lever == "t300" else (
        0.005 if lever == "t005" else (0.05 if lever == "t050" else None))
    if ref:
        m = _matched([dict(r, lever="t050") for r in ref]
                     + [dict(r, lever=lever) for r in rows], ref="t050")
        if lever in m:
            out["vs_default_dpip"] = m[lever][0]
            out["vs_default_dclass_nn"] = m[lever][1]
    return out


def matched(rows, ref="t050"):
    """Thin re-export so callers can compare any family at matched drift without importing metrics."""
    return _matched(rows, ref=ref)


def frontier(corpus="agnews"):
    """The non-dominated (spread, quality) levers of a corpus, as measured -- no interpolation at all."""
    levers = sorted({a["lever"] for a in ARMS if a["corpus"] == corpus})
    pts = []
    for lev in levers:
        rs = _lever_rows(corpus, lev)
        pts.append(dict(lever=lev, pip=sum(r["pip"] for r in rs) / len(rs),
                        class_nn=sum(r["class_nn"] for r in rs) / len(rs)))
    dom = [p for p in pts if not any(q["pip"] <= p["pip"] and q["class_nn"] >= p["class_nn"]
                                     and (q["pip"] < p["pip"] or q["class_nn"] > p["class_nn"])
                                     for q in pts if q is not p)]
    return sorted(dom, key=lambda p: -p["class_nn"]), pts
