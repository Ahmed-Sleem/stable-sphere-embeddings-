"""Offline bench for `spex.select`: what the selector does on the data we already have, and where it can fail.

No GPU, no training, deterministic. Three tiers, because one of them alone would be misleading:

1. **model tier** — the two ladders whose `neff` curve was actually measured (agnews: six temperatures at matched
   drift 0.1007, probe G; bbc-news: five temperatures, of which three are drift-matched, probe L). The selector's
   `q_probe` is the measured ladder itself, so this tier tests the model, not the arithmetic.
2. **algorithm tier** — synthetic quality curves with a known answer, so the loop can be judged separately from the
   law it is built on. This is where "does it converge to the optimum of the stated objective" is answered.
3. **noise tier** — the same two ladders with per-arm class-NN noise, because a slope from two arms at one seed is
   the noisiest thing in the whole procedure and pretending otherwise would be the weakest part of the claim.
A fifth corpus tier was tried and dropped: three of the five corpora have only three measured temperatures and no
recorded `neff`, so their spread axis has to be synthesised from their own PIP curve, and at that resolution the
ladder's own normalisation (a max and a min over three arms) moves further than the method does. Those cells are not
evidence in either direction, and the honest place to test generality across corpora is a live run (`probe M`), not
an interpolation.

The metric is **regret**, not distance. The harmony surface is flat near its top, so "the pick is 1.06x the
argmax" and "the pick scores within 2 % of the best score available" are different statements and the second is the
one that matters: a temperature 2x away can be worth nothing at all.

Run: python3 probes/select_bench.py
"""
import math
import sys

import numpy as np

sys.path.insert(0, ".")

from spex import select as S                                    # noqa: E402
from spex.data import ARMS                                      # noqa: E402
from spex.harmony import ladder_harmony                         # noqa: E402
from spex.recipe import _at_drift                               # noqa: E402

BAND = (0.005, 1.0)

# probe G, agnews, 18 arms x 3 seeds, six temperatures at matched drift 0.1007
# agnews, probe G's six rows (0.005-0.3) plus the three probe G2 measured (0.5 / 0.8 / 1.0). The row that used to sit
# at T = 1.0 holding class-NN 0.596 was probe G's T = 0.1 anomaly mis-keyed (A67, fixed in the probe 2026-12-19 and
# here now); the truncated six-row table is what made 0.300 look like an interior argmax. neff at 0.1 and at the three
# new rows is interpolated from the free-half curve (the price is flat there: 0.143 at 0.1 against 0.131 at 1.0), not
# measured -- the agnews neff column is unverified anyway (A66).
AG = dict(T=[0.005, 0.01, 0.02, 0.05, 0.10, 0.30, 0.50, 0.80, 1.00],
          q=[0.741, 0.740, 0.738, 0.701, 0.596, 0.692, 0.7286, 0.7501, 0.7558],
          pip=[0.499, 0.487, 0.483, 0.432, 0.143, 0.139, 0.1404, 0.1319, 0.1309],
          neff=[1.0, 1.0, 1.0, 1.01, 13.0, 25.9, 29.9, 30.6, 30.9])
# probe L, bbc-news, 5 temperatures. neff is usable from all five; QUALITY only from the drift-matched triple
# (0.20 / 0.288 / 0.80 at drift 0.077-0.080). The two quieter arms moved half as far, so their class-NN is not
# comparable and must not be fed to the quality probe.
BBC = dict(T=[0.005, 0.05, 0.2, 0.288, 0.8],
           neff=[1.2, 6.6, 27.6, 29.4, 30.8],
           q=[None, None, 0.6694, 0.7136, 0.8104],
           pip=[None, None, 0.0729, 0.0778, 0.0753])


# --------------------------------------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------------------------------------

def q_probe(temps, qs, sigma=0.0, rng=None):
    """A measured ladder, as the selector sees it: interpolate in log T, clamp at the ends, optional arm noise."""
    xs, ys = np.log(np.asarray(temps, float)), np.asarray(qs, float)

    def f(T):
        v = float(np.interp(math.log(float(T)), xs, ys))
        return v + (float(rng.normal(0.0, sigma)) if sigma else 0.0)
    return f


def regret(points, lam, T):
    """How much harmony the answered temperature gives up against the ladder's own best arm.

    Returned as a fraction of the ladder's harmony span, so 0.0 is "the measured argmax" and 1.0 is "the worst
    arm measured". Distances between temperatures are reported beside it but never instead of it.
    """
    best, table, _ = ladder_harmony([dict(p) for p in points], lam=lam)
    tab = sorted(table, key=lambda r: r["t"])
    xs = np.log([r["t"] for r in tab])
    ys = [r["harmony"] for r in tab]
    span = max(ys) - min(ys)
    got = float(np.interp(math.log(float(T)), xs, ys))
    return best["t"], best["harmony"], (best["harmony"] - got) / max(span, 1e-12), span


def _unused_oracle_model(temps, pips, ceiling=31, beta=S.PIP_BETA):
    """A table model whose p_hat *is* the measured normalised PIP.

    For the corpora with no recorded `neff`, invert `spread_cost` so the free axis reproduces the measured spread
    curve exactly. That isolates the algorithm from the model: it is the best case for the free half, not evidence
    that the free half is right.
    """
    pip = np.asarray(pips, float)
    pn = (pip - pip.min()) / max(pip.max() - pip.min(), 1e-12)
    lo = float(ceiling) ** (-beta)
    n = (pn * (1.0 - lo) + lo) ** (-1.0 / beta)
    return S.model_from_table(temps, n, ceiling, beta=beta, smooth=True)


# --------------------------------------------------------------------------------------------------------------------
# tier 1: the two ladders with a measured neff curve
# --------------------------------------------------------------------------------------------------------------------

def tier_model():
    print("=== 1. model tier: real neff, real ladder, lambda sweep ===")
    print("    lambda is the ladder's own dimensionless rate and select()'s, because select() calibrates")
    print("    its rate on the quality range it measures at the two ends of the band.")
    print("    regret = harmony given up, as a fraction of the ladder's harmony span.")
    rows = []
    # agnews: all six arms are drift-matched, so quality and neff both come from the ladder
    mdl = S.model_from_table(AG["T"], AG["neff"], 31)
    pts = [dict(lever=i, t=AG["T"][i], pip=AG["pip"][i], cnn=AG["q"][i]) for i in range(len(AG["T"]))]
    dq = max(AG["q"]) - min(AG["q"])
    for lam_lad in (0.2, 0.5, 1.0, 2.0, 4.0):
        r = S.select(mdl, q_probe(AG["T"], AG["q"]), lam=lam_lad, band=BAND)
        best, _, reg, _ = regret(pts, lam_lad, r["T"])
        rows.append(("agnews", lam_lad, best, r["T"], r["edge"], reg, r["arms"], r["q_range"]))
    # bbc: neff from all five, quality from the matched triple only
    mdl = S.model_from_table(BBC["T"], BBC["neff"], 31)
    idx = [2, 3, 4]
    pts = [dict(lever=i, t=BBC["T"][i], pip=BBC["pip"][i], cnn=BBC["q"][i]) for i in idx]
    dq = max(BBC["q"][i] for i in idx) - min(BBC["q"][i] for i in idx)
    for lam_lad in (0.2, 0.5, 1.0, 2.0, 4.0):
        r = S.select(mdl, q_probe([BBC["T"][i] for i in idx], [BBC["q"][i] for i in idx]), lam=lam_lad, band=BAND)
        best, _, reg, _ = regret(pts, lam_lad, r["T"])
        rows.append(("bbc", lam_lad, best, r["T"], r["edge"], reg, r["arms"], r["q_range"]))
    print(f"    {'corpus':8s} {'lam':>5s} {'measured':>9s} {'pick':>8s} {'edge':>6s} {'regret':>7s} "
          f"{'arms':>4s} {'q_range':>7s}")
    for corpus, lam_lad, best, pick, edge, reg, arms, qr in rows:
        print(f"    {corpus:8s} {lam_lad:5.2f} {best:9.4f} {pick:8.4f} {str(edge):>6s} {reg:+7.3f} "
              f"{arms:4d} {qr:7.3f}")
    return rows


# --------------------------------------------------------------------------------------------------------------------
# tier 2: synthetic quality curves, known answer
# --------------------------------------------------------------------------------------------------------------------

def synthetic(n=400, seed=0):
    """Draw quality curves of the measured shape on a random spread axis and return (regret, arms, ratio, at_end).

    The shape class is the measured one: |slope| <= 0.05 class-NN per log T (agnews -0.027, bbc +0.019), a gentle
    convexity worth at most 0.09 over the band, a hinge anywhere, and a rate spanning four decades. The objective is
    the one `select` optimises -- quality divided by the range it measures at the two ends, spread in [0, 1] --
    because comparing against a differently-scaled objective would be a bug, not a result.
    """
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(int(n)):
        a, b = rng.uniform(3.0, 7.0), rng.uniform(1.2, 3.0)
        mdl = dict(neff=lambda T, a=a, b=b: 1.0 + 30.0 / (1.0 + math.exp(-(a + b * math.log(float(T))))),
                   ceiling=31, beta=S.PIP_BETA)
        x0, slope = rng.uniform(-5.3, 0.0), rng.uniform(-0.05, 0.05)
        curv = rng.uniform(0.0, 0.01)

        def qf(T, x0=x0, slope=slope, curv=curv):
            x = math.log(float(T)) - x0
            return 0.70 + slope * x + curv * x * x

        lam = float(np.exp(rng.uniform(np.log(0.05), np.log(4.0))))
        xs = np.linspace(math.log(BAND[0]), math.log(BAND[1]), 4000)
        ps = S.spread_cost([mdl["neff"](math.exp(x)) for x in xs], 31)
        qq = np.array([qf(math.exp(x)) for x in xs])
        qn = (qq - qq[0]) / max(abs(qq[-1] - qq[0]), 5e-3)
        h = qn - lam * ps
        true = float(math.exp(xs[int(np.argmax(h))]))
        r = S.select(mdl, qf, lam=lam, band=BAND)
        span = float(h.max() - h.min())
        reg = float(h.max() - h[int(np.argmin(np.abs(xs - math.log(r["T"]))))]) / max(span, 1e-12)
        # ablation: what if the two end arms were not bought, i.e. the answer had to come from the loop's own
        # probes only? Same objective, same trace, smaller candidate set.
        rng_q = max(abs(qq[-1] - qq[0]), 5e-3)
        inner = [t["T"] for t in r["trace"]]
        h_in = [(qf(T) - qq[0]) / rng_q - lam * float(np.interp(math.log(T), xs, ps)) for T in inner]
        reg_in = float(h.max() - max(h_in)) / max(span, 1e-12)
        out.append((reg, r["arms"], max(true, r["T"]) / min(true, r["T"]),
                    true <= BAND[0] * 1.001 or true >= BAND[1] * 0.999, reg_in))
    return out


def tier_algorithm(n=400, seed=0):
    print("\n=== 2. algorithm tier: synthetic quality curves, %d draws ===" % n)
    out = synthetic(n, seed)
    regs = np.array([o[0] for o in out])
    arms = np.array([o[1] for o in out])
    ratios = np.array([o[2] for o in out])
    ends = np.array([o[3] for o in out])
    print(f"    median regret {np.median(regs):+.4f}   90th pct {np.percentile(regs, 90):+.4f}   "
          f"share < 0.02: {(regs < 0.02).mean():.0%}")
    print(f"    median arms {np.median(arms):.0f}   median distance ratio {np.median(ratios):.2f}x   "
          f"share within 1.5x: {(ratios < 1.5).mean():.0%}")
    print(f"    the objective's own optimum is at a band end in {ends.mean():.0%} of draws; on those the pick "
          f"is right {100 * (regs[ends] < 0.02).mean():.0f}% of the time")
    print(f"    on the {100 * (~ends).mean():.0f}% with an interior optimum: median regret "
          f"{np.median(regs[~ends]):+.4f}, 90th pct {np.percentile(regs[~ends], 90):+.4f}, "
          f"share < 0.02: {(regs[~ends] < 0.02).mean():.0%}")
    inner = np.array([o[4] for o in out])
    print(f"    ABLATION, drop the two end arms: share < 0.02 falls {100 * (regs < 0.02).mean():.0f}% -> "
          f"{100 * (inner < 0.02).mean():.0f}%, median regret {np.median(regs):+.4f} -> {np.median(inner):+.4f}")
    return regs, arms


# --------------------------------------------------------------------------------------------------------------------
# tier 3: arm noise
# --------------------------------------------------------------------------------------------------------------------

def tier_noise(sigma=0.01, n=200, seed=1):
    print(f"\n=== 3. noise tier: class-NN noise {sigma} per arm (the repository's per-arm noise), {n} draws ===")
    rng = np.random.default_rng(seed)
    out = []
    mdl = S.model_from_table(AG["T"], AG["neff"], 31)
    pts = [dict(lever=i, t=AG["T"][i], pip=AG["pip"][i], cnn=AG["q"][i]) for i in range(len(AG["T"]))]
    dq = max(AG["q"]) - min(AG["q"])
    for _ in range(n):
        r = S.select(mdl, q_probe(AG["T"], AG["q"], sigma, rng), lam=1.0, band=BAND)
        _, _, reg, _ = regret(pts, 1.0, r["T"])
        out.append((r["T"], reg, r["arms"]))
    T = np.array([o[0] for o in out])
    reg = np.array([o[1] for o in out])
    print(f"    geomean T {math.exp(np.mean(np.log(T))):.4f}   T range [{T.min():.3f}, {T.max():.3f}]   "
          f"10-90 pct [{np.percentile(T, 10):.3f}, {np.percentile(T, 90):.3f}]")
    print(f"    regret: median {np.median(reg):+.4f}  90th pct {np.percentile(reg, 90):+.4f}   "
          f"share < 0.05: {(reg < 0.05).mean():.0%}   arms {np.median([o[2] for o in out]):.0f}")
    return T, reg


# --------------------------------------------------------------------------------------------------------------------
# tier 4: the two parameters, and the probe width
# --------------------------------------------------------------------------------------------------------------------

def tier_parameters():
    print("\n=== 4. are the parameters actually needed? agnews, lam = 1 ===")
    print(f"    {'beta':>5s} {'hinge':>7s} {'pick':>8s} {'edge':>6s} {'regret':>7s} "
          f"{'pick@h=.5':>10s} {'regret':>7s}")
    pts = [dict(lever=i, t=AG["T"][i], pip=AG["pip"][i], cnn=AG["q"][i]) for i in range(len(AG["T"]))]
    rows = []
    for beta in (0.2, 0.3, 0.4, 0.55):
        mdl = S.model_from_table(AG["T"], AG["neff"], 31, beta=beta)
        r = S.select(mdl, q_probe(AG["T"], AG["q"]), lam=1.0, band=BAND, beta=beta)
        _, _, reg, _ = regret(pts, 1.0, r["T"])
        h = S.hinge_temperature(mdl, BAND, beta)
        rh = S.select(mdl, q_probe(AG["T"], AG["q"]), lam=1.0, band=BAND, beta=beta, h=0.5)
        _, _, reg2, _ = regret(pts, 1.0, rh["T"])
        rows.append((beta, h, r["T"], r["edge"], reg, rh["T"], reg2))
    for beta, h, pick, edge, reg, pick2, reg2 in rows:
        print(f"    {beta:5.2f} {h:7.4f} {pick:8.4f} {str(edge):>6s} {reg:+7.3f} "
              f"{pick2:10.4f} {reg2:+7.3f}")
    return rows


# --------------------------------------------------------------------------------------------------------------------
# replay: the live probe-M ladder on 20ng (results/tables/probe_M_20ng.csv), scored offline
# --------------------------------------------------------------------------------------------------------------------
# These are PASTED MEASUREMENTS, not a re-measurement. The ladder is probe M's 3-seed table on a corpus outside every
# fit; the point of the replay is that the live verdict can be re-derived from the repository without a GPU.
# neff is the free half exactly as the probe printed it (frozen sims, ceiling 31). T = 0.02 and T = 2.0 were not
# printed, so the table carries the four points the run reported rather than inventing two.
NG = dict(T=[0.005, 0.05, 0.2, 0.8], neff=[1.1, 6.8, 27.7, 30.8])
NG_LADDER = dict(T=[0.005, 0.02, 0.2, 0.8, 2.0],
                 q=[0.7543333333, 0.7376666667, 0.7083333333, 0.7816111111, 0.7941111111],
                 pip=[0.7092804313, 0.5945623418, 0.0778727929, 0.0979366178, 0.0964541634])
NG_LIVE = dict(pick=2.0, edge="soft", arms=5, lr_solves=5)


def ng_replay():
    """The live result, re-derived offline: does the shipped selector land on the ladder the run measured?"""
    print("\n=== 5. replay of probe M · 20ng · live pick T=2.0, edge='soft', 15 runs (5 arms + 5 lr solves) ===")
    mdl = S.model_from_table(NG["T"], NG["neff"], 31)
    print(f"    free half from the printed neff table: hinge {S.hinge_temperature(mdl):.4f} "
          f"(the live probe computed 0.0341 from the frozen sims themselves)")
    qf = lambda T: float(np.interp(math.log(T), np.log(NG_LADDER["T"]), NG_LADDER["q"]))
    # the live probe ran the module's own band (0.005, 2.0); the tiers above deliberately use the narrower
    # (0.005, 1.0) because the agnews ladder stops at 1.0. A replay that quietly changed the band would be
    # answering a different question -- and it does: with (0.005, 1.0) the soft edge is 1.0, not 2.0.
    r = S.select(mdl, qf, lam=1.0, band=S.BAND)
    pts = [dict(lever=f"t{T:g}", t=T, pip=p, cnn=q)
           for T, p, q in zip(NG_LADDER["T"], NG_LADDER["pip"], NG_LADDER["q"])]
    print(f"    {'lam':>5s} {'ladder argmax':>14s} {'replay pick':>12s} {'live pick':>10s} {'regret':>8s}  reading")
    out = []
    for lam in (0.2, 0.5, 1.0, 2.0):
        bt, bh, reg, _ = regret(pts, lam, r["T"])
        out.append((lam, bt, r["T"], reg))
        print(f"    {lam:5.1f} {bt:14.4f} {r['T']:12.4f} {NG_LIVE['pick']:10.4f} {reg:+8.3f}  "
              f"{'agree' if abs(r['T'] - NG_LIVE['pick']) < 1e-6 else 'REPLAY DISAGREES WITH THE RUN'}")
    print(f"    live arm count {NG_LIVE['arms']} + {NG_LIVE['lr_solves']} lr solves; replay spent {r['arms']} arms")
    return out


# --------------------------------------------------------------------------------------------------------------------
# tier 6: the price of quality is calibrated on the two END arms -- what that costs (A65)
# --------------------------------------------------------------------------------------------------------------------
# `select` reads the corpus's quality range off its two end arms and prices quality with it. When a corpus's quality
# curve dips in the MIDDLE and its ends sit close together, that range is far too small, so `lam` (the user's stated
# exchange rate) is silently divided by a big number and stability is under-weighted. Two questions, two blocks:
#   (a) on the real probe-M arms, does the mispricing change the answer?      (measured arms, so: this is evidence)
#   (b) on a curve where the two axes CONFLICT and the middle dips, does it?   (constructed, so: this is a warning)
NG_ARMS = [(0.005, 0.7791666666666667), (0.016921396732651115, 0.7685), (0.034075508484558245, 0.7651666666666667),
           (0.06861964746921237, 0.677), (2.0, 0.7938333333333333)]


def _qf_from(pairs):
    ts = np.log([p[0] for p in pairs])
    qs = np.asarray([p[1] for p in pairs], float)
    return lambda T: float(np.interp(math.log(float(T)), ts, qs))


def tier_pricing():
    print("\n=== 6. the quality range is read off two arms: what that costs (A65) ===")
    mdl = S.model_from_table([0.005, 0.05, 0.2, 0.8], [1.1, 6.8, 27.7, 30.8], 31)
    qf = _qf_from(NG_ARMS)
    ends = abs(qf(2.0) - qf(0.005))
    allr = max(q for _, q in NG_ARMS) - min(q for _, q in NG_ARMS)
    print(f"    real probe-M arms (20ng, 1 seed each): ends {qf(0.005):.4f} / {qf(2.0):.4f} -> range {ends:.4f};"
          f" all arms -> {allr:.4f};  understatement {allr / ends:.1f}x")
    print(f"    {'lam':>6s} {'pick':>8s} {'lam_eff':>9s}   {'pick at the same rate, all-arms calibration':>44s}")
    same = True
    for lam in (0.5, 1.0, 2.0, 4.0):
        r1 = S.select(mdl, qf, lam=lam, band=S.BAND)
        r2 = S.select(mdl, qf, lam=lam * allr / ends, band=S.BAND)
        same &= abs(r1["T"] - r2["T"]) < 1e-9
        print(f"    {lam:6.1f} {r1['T']:8.4f} {r1.get('lam_eff', float('nan')):9.4f}   {r2['T']:44.4f}")
    print(f"    (a) on these arms the pick is {'INVARIANT' if same else 'NOT invariant'} to the mispricing: the arm that"
          f" wins is best on both axes, so there is nothing for the rate to trade")

    # (b) the shape that would bite: the ends nearly tie, the middle dips, and the two axes pull opposite ways --
    # i.e. the quality winner sits at the SHARP end (worst spread) and the spread winner at the soft end.
    ts = np.exp(np.linspace(math.log(0.005), math.log(2.0), 60))

    def q_conf(T):
        return (0.756 - 0.0007 * math.log(T / 0.005)
                - 0.056 * math.exp(-(math.log(T / 0.03)) ** 2 / (2 * 0.45 ** 2)))

    grid = [(t, q_conf(t)) for t in ts]
    qg = _qf_from(grid)
    e2 = abs(qg(2.0) - qg(0.005))
    a2 = max(q for _, q in grid) - min(q for _, q in grid)
    lg = np.log([0.005, 0.05, 0.2, 0.8, 2.0])
    lp = np.log([0.7093, 0.5946, 0.0779, 0.0979, 0.0965])
    pts = [dict(lever=f"t{t:g}", t=t, pip=float(np.interp(math.log(t), lg, lp)), cnn=q_conf(t))
           for t in (0.005, 0.02, 0.1, 0.5, 2.0)]
    print(f"    constructed: ends {qg(0.005):.4f} / {qg(2.0):.4f} -> range {e2:.4f}; middle dip to "
          f"{min(q for _, q in grid):.4f}; all -> {a2:.4f};  understatement {a2 / max(e2, 1e-9):.1f}x")
    print(f"    {'lam':>6s} {'ends-calibrated':>16s} {'all-arms-calibrated':>20s} {'harmony lost':>13s}")
    worst = (0.0, None)
    for lam in (1.0, 5.0, 20.0, 80.0):
        r1 = S.select(mdl, qg, lam=lam, band=S.BAND)
        r2 = S.select(mdl, qg, lam=lam * a2 / max(e2, 1e-9), band=S.BAND)
        _, bh, reg, _ = regret(pts, lam, r1["T"])
        _, _, reg2, _ = regret(pts, lam, r2["T"])
        lost = reg - reg2
        if lost > worst[0]:
            worst = (lost, lam)
        print(f"    {lam:6.1f} {r1['T']:16.4f} {r2['T']:20.4f} {lost:+13.3f}"
              + ("   <- picks differ" if abs(r1["T"] - r2["T"]) > 1e-9 else ""))
    print(f"    (b) worst case above: the ends-calibrated pick gives up {worst[0]:+.3f} of the ladder's harmony span"
          f" at lam {worst[1]}, and it gives it up in one direction -- stability under-served")
    return same, worst[0]


# --------------------------------------------------------------------------------------------------------------------
# the law, corpus by corpus, with its provenance stated (A66)
# --------------------------------------------------------------------------------------------------------------------
# The exponent was quoted as 0.36 (agnews) and 0.41 (bbc-news) with R^2 0.98 and 1.00. Auditing the tables that
# produced those numbers turned up two problems: (i) the agnews table's neff column has no traceable provenance --
# the record's neff table is a SYNTHETIC 32x32 similarity matrix (GPU_PROBES 13.1), not that corpus; (ii) the
# bbc-news ladder has no lever arm at all in its usable points (every neff within 27.6-30.8), so it cannot pin an
# exponent and 0.41 must have come from points we can no longer reconstruct. What we can defend is below, and the
# 20ng row is the first fit where BOTH columns come from the same run.
LAW = dict(
    agnews=dict(neff=[1.0, 1.0, 1.0, 1.01, 25.9, 30.9], pip=[0.499, 0.487, 0.483, 0.432, 0.139, 0.143],
                provenance="bench table; neff UNVERIFIED (no traceable record)"),
    bbc=dict(neff=[27.6, 29.4, 30.8], pip=[0.0729, 0.0778, 0.0753],
             provenance="3 usable soft points only -- no lever arm, an exponent cannot be pinned"),
    ng=dict(neff=[1.1, 27.7, 30.8], pip=[0.7093, 0.0779, 0.0979],
            provenance="probe M: neff printed by the same run that measured PIP (verified)"),
)


def law_fits():
    print("\n=== 7. the exponent, corpus by corpus, with provenance (A66) ===")
    out = {}
    for name, d in LAW.items():
        x, y = np.log(d["neff"]), np.log(d["pip"])
        b, a = np.polyfit(x, y, 1)
        r2 = 1 - ((y - (a + b * x)) ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-12)
        out[name] = (-b, r2)
        print(f"    {name:7s} n={len(x)} beta={-b:6.3f} R2={r2:5.2f}   {d['provenance']}")
    lever = [name for name, d in LAW.items() if max(d["neff"]) / min(d["neff"]) > 5]
    bs = [out[n][0] for n in lever]
    print(f"    fittable (neff spread > 5x): " + ", ".join(f"{n} {out[n][0]:.2f}" for n in lever)
          + f" -> the exponent is corpus-dependent between {min(bs):.2f} and {max(bs):.2f}")
    print("    bbc-news cannot enter that range: all its usable points sit in neff 27.6-30.8. The selector is")
    print("    insensitive to the exponent (tier 4), which is why 0.4 can still be shipped while the law is quoted")
    print("    as a range instead of a constant.")
    return out


# --- tier 8: the recorded probe-N arms, and the calibration defect they expose -------------------------
# probe N run 2 (agnews, drift target 0.10, lam 1, one seed, 15 runs) measured these five arms. The numbers are
# transcriptions of results/raw/probe_N_agnews.json; nothing here re-runs a training.
N_ARMS = [(0.005, 0.7405, 0.1136), (0.02074143820669249, 0.7233333333333334, 0.1149),
          (0.0417681273455586, 0.7143333333333334, 0.1071), (0.08411067952809025, 0.5995, 0.0979),
          (0.49999999977997267, 0.7293333333333333, 0.1012)]
N_LADDER = [(0.005, 0.499, 0.741), (0.010, 0.487, 0.740), (0.020, 0.483, 0.738), (0.050, 0.432, 0.701),
            (0.100, 0.143, 0.596), (0.300, 0.139, 0.692)]
N_G2 = [(0.5, 0.1404, 0.7286), (0.8, 0.1319, 0.7501), (1.0, 0.1309, 0.7558)]   # probe G2, 3 seeds, drift 0.1007


def _pick_from_arms(arms, lo, hi, lam=1.0, range_from="ends"):
    """Score the measured arms of one run the way select() scores them: q normalised by a measured range, price
    from a log-linear interpolation between the two end arms, answer = the arm with the best harmony."""
    qs = [a[1] for a in arms]
    rng = (qs[0] - qs[-1]) if range_from == "ends" else (max(qs) - min(qs))
    rng = max(rng, 5e-3)
    x0, x1 = np.log(lo), np.log(hi)
    out = []
    for T, q, _ in arms:
        x = np.log(T)
        qhat = (q - (qs[-1] if range_from == "ends" else min(qs))) / rng
        phat = (x1 - x) / (x1 - x0)                   # price: 1 at the sharp end, 0 at the soft end
        out.append((T, q, qhat - lam * rng * phat))
    return max(out, key=lambda r: r[2]), rng


def probe_n_replay():
    print("\n=== 8. replay of probe N \u00b7 agnews \u00b7 live pick T=0.005 (edge), 15 runs, and the A65 fix ===")
    (T_end, _, h_end), r_end = _pick_from_arms(N_ARMS, 0.005, 0.5, range_from="ends")
    (T_all, _, h_all), r_all = _pick_from_arms(N_ARMS, 0.005, 0.5, range_from="all")
    print(f"    the run's own q range over its five arms: {r_all:.4f}; over the two ends only: {r_end:.4f}"
          f"  ({r_all / r_end:.1f}x)")
    print(f"    scored with the ends only (what shipped): pick {T_end:.4f}  harmony {h_end:+.3f}"
          f"   <- the live run picked 0.0050 at every lambda, so the replay is faithful")
    print(f"    scored with all measured arms (A65 fix): pick {T_all:.4f}  harmony {h_all:+.3f}"
          f"   <- the best quality measured at low spread")
    lad = {t: c for t, _, c in N_LADDER}
    print(f"    measured afterwards (probe G2, 3 seeds, drift 0.1007): T = 0.5 / 0.8 / 1.0 read"
          f" q {N_G2[0][2]:.3f} / {N_G2[1][2]:.3f} / {N_G2[2][2]:.3f}")
    from spex.harmony import ladder_harmony
    short = [dict(t=t, pip=p, cnn=c) for t, p, c in N_LADDER]
    wide = short + [dict(t=t, pip=p, cnn=c) for t, p, c in N_G2]
    a_short = ladder_harmony([dict(p) for p in short], lam=1.0)[0]["t"]
    a_wide = ladder_harmony([dict(p) for p in wide], lam=1.0)[0]["t"]
    print(f"    the ladder's harmony argmax: {a_short:g} on the six rows probe G ran, {a_wide:g} on the widened nine.")
    print(f"    The 0.300 was the boundary of a truncated grid, not an interior optimum (F38): agnews's quality keeps")
    print(f"    rising past the T = 0.1 dip to {N_G2[2][2]:.3f} at the soft end, 0.038 above the frozen encoder (0.718).")
    print(f"    So the corpus has no interior regime to exercise, and probe N's failure was scored against a grid that")
    print(f"    stopped where its answer started -- the probe reports UNTESTED, and the test has no object here.")
    print(f"    the interior dip replicates: live q(0.084) = {N_ARMS[3][1]:.3f} vs ladder q(0.100) = {lad[0.100]:.3f}"
          f" -- the same anomaly, 3 seeds vs 1.")
    return dict(pick_ends=T_end, pick_all=T_all, range_ends=r_end, range_all=r_all)


if __name__ == "__main__":
    tier_model()
    tier_algorithm()
    tier_noise()
    tier_parameters()
    ng_replay()
    tier_pricing()
    law_fits()
    probe_n_replay()
