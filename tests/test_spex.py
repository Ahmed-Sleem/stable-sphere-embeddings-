"""Every number the README quotes is pinned here. Run: python -m unittest discover -s tests -v"""
import ast
import pathlib
import unittest

import numpy as np

import spex
from spex import metrics as M
from spex.recipe import frontier


G_LADDER = [  # probe G, agnews, six temperatures at matched drift 0.1007 -- the ladder the rule is built on
    dict(lever="t005", t=0.005, pip=0.499, cnn=0.741), dict(lever="t010", t=0.010, pip=0.487, cnn=0.740),
    dict(lever="t020", t=0.020, pip=0.483, cnn=0.738), dict(lever="t050", t=0.050, pip=0.432, cnn=0.701),
    dict(lever="t300", t=0.300, pip=0.139, cnn=0.692), dict(lever="t100", t=1.000, pip=0.143, cnn=0.596),
]


class TestStaticIntegrity(unittest.TestCase):
    """A missing import cost a Kaggle round once. It must not cost another."""

    def test_no_unbound_names_in_shipped_python(self):
        import ast
        import builtins
        root = pathlib.Path(__file__).resolve().parents[1]
        files = sorted(root.glob("spex/*.py")) + [root / "probes/spex_probe.py"] + sorted(root.glob("tests/*.py"))
        bad = {}
        for f in files:
            tree = ast.parse(f.read_text())
            bound = set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__package__"}
            for n in ast.walk(tree):
                if isinstance(n, (ast.Import, ast.ImportFrom)):
                    for a in n.names:
                        bound.add((a.asname or a.name).split(".")[0])
                elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    bound.add(n.name)
                elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                    bound.add(n.id)
                elif isinstance(n, ast.arg):
                    bound.add(n.arg)
                elif isinstance(n, ast.ExceptHandler) and n.name:
                    bound.add(n.name)
                elif isinstance(n, ast.comprehension):
                    for t in ast.walk(n.target):
                        if isinstance(t, ast.Name):
                            bound.add(t.id)
                elif isinstance(n, ast.Global):
                    bound.update(n.names)
            used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
            miss = sorted(used - bound)
            if miss:
                bad[str(f.relative_to(root))] = miss
        self.assertEqual(bad, {}, f"names used but never bound: {bad}")


class TestHarmony(unittest.TestCase):
    """The score, and the scale-free rule built on it. Nothing here is a claim about a real corpus."""

    def setUp(self):
        rng = np.random.default_rng(0)
        x = rng.normal(size=(32, 64))
        x /= np.linalg.norm(x, axis=1, keepdims=True)
        self.s = x @ x.T

    def test_neff_runs_from_one_to_the_batch(self):
        s = self.s
        self.assertLess(spex.neff(s, 1e-4), 1.2)          # one-hot: the weighting is on a single negative
        self.assertGreater(spex.neff(s, 50.0), 30.0)      # uniform: every one of the 31 others counts
        vals = [spex.neff(s, t) for t in (0.005, 0.02, 0.1, 0.5)]
        self.assertEqual(vals, sorted(vals))              # monotone in T, which is why bisection is legal

    def test_solve_temperature_inverts_neff(self):
        for k in (4, 8, 16, 24):
            t, ach, sat = spex.solve_temperature(self.s, k)
            self.assertFalse(sat)
            self.assertAlmostEqual(ach, k, delta=0.02 * k)
            self.assertAlmostEqual(spex.neff(self.s, t), k, delta=0.02 * k)

    def test_solve_temperature_admits_saturation(self):
        _, _, sat = spex.solve_temperature(self.s, 999)
        self.assertTrue(sat)                              # an unreachable target must say so, not clip silently

    def test_harmony_normalises_both_axes(self):
        self.assertAlmostEqual(spex.harmony(0.7, 0.1, 0.6, 0.7, 0.1, 0.3, lam=1.0), 1.0)
        self.assertAlmostEqual(spex.harmony(0.6, 0.3, 0.6, 0.7, 0.1, 0.3, lam=1.0), -1.0)
        self.assertAlmostEqual(spex.harmony(0.7, 0.1, 0.6, 0.7, 0.1, 0.3, lam=0.0), 1.0)

    def test_measured_ladder_switches_ends_at_the_stated_exchange_rate(self):
        # the only substantive claim in the module: with lam small the quality end wins, with lam large the
        # spread end wins, and the crossover is a property of the measured ladder rather than of a knob
        sharp, _, _ = spex.ladder_harmony([dict(p) for p in G_LADDER], lam=0.2)
        soft, _, _ = spex.ladder_harmony([dict(p) for p in G_LADDER], lam=0.5)
        self.assertLess(sharp["t"], 0.05)
        self.assertAlmostEqual(soft["t"], 0.30)
        self.assertAlmostEqual(soft["harmony"], 0.662, places=3)

    def test_ladder_rejects_a_degenerate_axis(self):
        flat = [dict(lever="a", t=0.01, pip=0.3, cnn=0.7), dict(lever="b", t=0.3, pip=0.3, cnn=0.7)]
        with self.assertRaises(ValueError):
            spex.ladder_harmony(flat)


AG_LADDER = dict(T=[0.005, 0.01, 0.02, 0.05, 0.30, 1.0], q=[0.741, 0.740, 0.738, 0.701, 0.692, 0.596],
                 neff=[1.0, 1.0, 1.0, 1.01, 25.9, 30.9])
BBC_LADDER = dict(T=[0.005, 0.05, 0.2, 0.288, 0.8], q=[0.7845, 0.7202, 0.6694, 0.7136, 0.8104],
                  neff=[1.2, 6.6, 27.6, 29.4, 30.8])


class TestSelector(unittest.TestCase):
    """The selector, checked against the only two ladders that exist. n=2, and one of them is where beta came from."""

    @staticmethod
    def _model(lad, **kw):
        return spex.select.model_from_table(lad["T"], lad["neff"], 31, **kw)

    @staticmethod
    def _q(lad):
        return lambda T: float(np.interp(np.log(T), np.log(lad["T"]), lad["q"]))

    def _regret(self, lad, pip, lam, T):
        from spex.harmony import ladder_harmony
        pts = [dict(lever=i, t=t, pip=p, cnn=q) for i, (t, p, q) in enumerate(zip(lad["T"], lad["neff" if pip is None else "T"],
                                                                               lad["q"]))]
        pts = [dict(lever=i, t=lad["T"][i], pip=pip[i], cnn=lad["q"][i]) for i in range(len(lad["T"]))]
        best, table, _ = ladder_harmony(pts, lam=lam)
        tab = sorted(table, key=lambda r: r["t"])
        ys = [r["harmony"] for r in tab]
        got = float(np.interp(np.log(T), np.log([r["t"] for r in tab]), ys))
        return (best["harmony"] - got) / (max(ys) - min(ys))

    def test_spread_cost_is_normalised(self):
        self.assertAlmostEqual(float(spex.select.spread_cost(1.0, 31.0)), 1.0, places=6)
        self.assertAlmostEqual(float(spex.select.spread_cost(31.0, 31.0)), 0.0, places=6)
        self.assertGreater(float(spex.select.spread_cost(5.0, 31.0)),
                           float(spex.select.spread_cost(20.0, 31.0)))

    def test_power_law_fits_both_measured_ladders(self):
        # PIP ~ c * neff^-beta. This is the law the first attempt at one (PIP*sqrt(neff) constant) failed to be.
        for lad, pip in ((AG_LADDER, [0.499, 0.487, 0.483, 0.432, 0.139, 0.143]),
                         (BBC_LADDER, [0.2751, 0.3818, 0.0729, 0.0778, 0.0753])):
            n = np.log(np.array(lad["neff"], float))
            y = np.log(np.array(pip, float))
            keep = np.ones(len(n), bool)
            if lad is BBC_LADDER:
                keep[1] = False                        # drift 0.064 vs 0.041: unmatched, excluded
            b, a = np.polyfit(n[keep], y[keep], 1)
            pred = np.exp(a + b * n[keep])
            r2 = 1 - ((y[keep] - np.log(pred)) ** 2).sum() / ((y[keep] - y[keep].mean()) ** 2).sum()
            self.assertLess(-b, 0.55)                  # exponent between 0 and 0.55
            self.assertGreater(-b, 0.25)
            self.assertGreater(r2, 0.95)               # and the fit is tight

    def test_the_spread_price_is_a_bump_and_the_hinge_is_inside_the_band(self):
        # the free half: p_hat never increases with T, and its price has one peak -- which is where the search
        # starts, because that is the cheapest place to buy stability
        for lad, lo, hi in ((AG_LADDER, 0.10, 0.20), (BBC_LADDER, 0.01, 0.05)):
            m = self._model(lad)
            xs = np.linspace(np.log(0.005), np.log(1.0), 200)
            ps = [float(spex.select.spread_cost(m["neff"](np.exp(x)), 31)) for x in xs]
            self.assertTrue(all(a >= b - 1e-9 for a, b in zip(ps, ps[1:])), "p_hat must not increase with T")
            h = spex.select.hinge_temperature(m, (0.005, 1.0))
            self.assertGreater(h, lo)
            self.assertLess(h, hi)
            self.assertGreater(spex.select.spread_price(m, h, (0.005, 1.0)),      # the price peaks at the hinge
                               spex.select.spread_price(m, 1.0, (0.005, 1.0)))

    def test_lands_within_five_percent_of_the_measured_optimum_on_agnews(self):
        # development corpus: measured harmony argmax 0.300 (probe G). Regret, not distance: the surface is flat
        # near the top, so "1.5x away" and "0.5 % of the score" can be the same thing.
        r = spex.select.select(self._model(AG_LADDER), self._q(AG_LADDER), lam=1.0, band=(0.005, 1.0))
        self.assertLess(r["T"], 0.45)
        self.assertGreater(r["T"], 0.20)
        self.assertIsNone(r["edge"])
        self.assertAlmostEqual(r["q_range"], 0.145, places=2)      # the rate is calibrated on the real range
        self.assertLess(self._regret(AG_LADDER, [0.499, 0.487, 0.483, 0.432, 0.139, 0.143], 1.0, r["T"]), 0.05)

    def test_says_soft_on_bbc_where_the_optimum_is_outside_the_band(self):
        # quality rises monotonically to the last measured temperature: the honest answer is the edge, not an
        # interior point that looks confident
        r = spex.select.select(self._model(BBC_LADDER), self._q(BBC_LADDER), lam=1.0, band=(0.005, 1.0))
        self.assertEqual(r["edge"], "soft")
        self.assertGreater(r["T"], 0.5)

    def test_says_sharp_when_quality_is_the_only_thing_you_care_about(self):
        # lam = 0.2 is a mild rate; on agnews the sharp end wins there, and that is the measured argmax too
        r = spex.select.select(self._model(AG_LADDER), self._q(AG_LADDER), lam=0.2, band=(0.005, 1.0))
        self.assertEqual(r["edge"], "sharp")
        self.assertAlmostEqual(r["T"], 0.005, places=6)

    def test_the_answer_moves_one_way_as_the_rate_rises(self):
        picks = [spex.select.select(self._model(AG_LADDER), self._q(AG_LADDER), lam=l, band=(0.005, 1.0))["T"]
                 for l in (0.2, 0.5, 1.0, 2.0)]
        self.assertEqual(picks, sorted(picks), f"a higher spread rate must not buy a sharper temperature: {picks}")
        self.assertLess(max(picks[1:]) / min(picks[1:]), 1.2)      # and past the knee it barely moves

    def test_beta_does_not_need_to_be_known(self):
        # the exponent only rescales the price, so an exponent wrong by a factor of two still buys the same
        # temperature -- which is why a constant measured on two corpora is enough
        picks = [spex.select.select(self._model(AG_LADDER, beta=b), self._q(AG_LADDER), lam=1.0,
                                    band=(0.005, 1.0), beta=b)["T"] for b in (0.3, 0.4, 0.55)]
        self.assertLess(max(picks) / min(picks), 1.15)

    def test_costs_less_than_a_ladder(self):
        # two ends plus two arms per iteration: a six-temperature ladder at three seeds is eighteen runs
        for lad in (AG_LADDER, BBC_LADDER):
            r = spex.select.select(self._model(lad), self._q(lad), lam=1.0, band=(0.005, 1.0))
            self.assertLessEqual(r["arms"], 9)

    def test_works_from_a_similarity_matrix_and_not_only_from_a_table(self):
        # the shipped path: neff is computed from the frozen Gram matrix, no measured neff curve anywhere
        rng = np.random.default_rng(3)
        y = np.repeat(np.arange(4), 8)
        z = rng.normal(size=(32, 24)) * 0.4 + rng.normal(size=(4, 24))[y] * 2.0
        z /= np.linalg.norm(z, axis=1, keepdims=True)
        sims = z @ z.T
        m = spex.select.model_from_sims(sims)
        h = spex.select.hinge_temperature(m, (0.01, 2.0))
        self.assertTrue(0.01 < h < 2.0)
        self.assertGreater(spex.select.spread_price(m, h, (0.01, 2.0)), 0.0)
        # a quality curve that falls faster at the soft end (convex in log T), which is the measured shape
        def q(T):
            x = np.log(T)
            return 0.72 - 0.004 * x - 0.012 * x * x
        r = spex.select.select(m, q, lam=1.0, band=(0.01, 2.0))
        self.assertTrue(0.01 <= r["T"] <= 2.0)
        self.assertLess(r["T"], 2.0)                       # it found an interior point, not the soft edge
        self.assertLessEqual(r["arms"], 11)                # 2 ends + 2 per iteration + 1, capped by iters
        self.assertIn(r["edge"], (None, "sharp", "soft"))


class TestBench(unittest.TestCase):
    """Pins the algorithm tier of probes/select_bench.py -- the claim that the loop solves the stated objective."""

    @staticmethod
    def _bench():
        import importlib.util
        path = pathlib.Path(__file__).resolve().parents[1] / "probes/select_bench.py"
        spec = importlib.util.spec_from_file_location("select_bench", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    def test_the_loop_finds_the_objectives_own_optimum(self):
        out = self._bench().synthetic(n=60, seed=7)
        regs = np.array([o[0] for o in out])
        self.assertGreater((regs < 0.05).mean(), 0.90, f"regrets {np.round(regs, 3)}")
        self.assertLessEqual(int(np.median([o[1] for o in out])), 7)

    def test_the_law_is_a_range_and_bbc_cannot_pin_it(self):
        # A66: the exponent is corpus-dependent, and the bbc-news points have no lever arm at all
        out = self._bench().law_fits()
        self.assertTrue(0.30 < out["agnews"][0] < 0.45, out)
        self.assertTrue(0.50 < out["ng"][0] < 0.80, out)
        self.assertGreater(out["agnews"][1], 0.95)
        self.assertGreater(out["ng"][1], 0.95)
        self.assertLess(out["ng"][0], 1.0)   # a negative exponent on three soft points is not a fit

    def test_the_ends_calibration_is_inert_on_the_real_arms(self):
        # A65/F35: an 8x understatement of the quality range changes no pick on the real probe-M arms, and the
        # constructed worst case stays bounded
        same, worst = self._bench().tier_pricing()
        self.assertTrue(same, "the 8x mispricing changed a pick on the real arms")
        self.assertLessEqual(abs(worst), 0.05, f"worst-case harmony lost {worst:+.3f}")

    def test_the_reference_ladder_was_truncated_and_now_is_not(self):
        # A64/F38: the reference's 'interior argmax at 0.3' was the boundary of a grid that stopped there
        # Parsed rather than imported: the probe needs torch and a GPU, the wiring does not.
        src = (pathlib.Path(__file__).resolve().parents[1] / "probes/spex_probe.py").read_text()
        tree = ast.parse(src)
        def val(node):                     # dict(...) rows, not bare literals
            return eval(compile(ast.Expression(node), "<probe>", "eval"),
                        {"dict": dict, "__builtins__": {}})
        consts = {}
        for node in tree.body:
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)):
                try:
                    consts[node.targets[0].id] = val(node.value)
                except Exception:
                    pass
        self.assertEqual([t for t, _ in consts["G2_LEVERS"]], [0.5, 0.8, 1.0])
        ext = consts["G_LADDER_EXT"]                           # filled by PROBE=G2 on 2026-12-19
        self.assertEqual([r["t"] for r in ext], [0.5, 0.8, 1.0])
        self.assertGreater(ext[-1]["cnn"], 0.718, "the soft arm must beat the frozen encoder it is measured against")
        # F38: the ladder's 'interior argmax at 0.3' was the boundary of a truncated grid
        from spex.harmony import ladder_harmony
        short = [dict(t=r["t"], pip=r["pip"], cnn=r["cnn"]) for r in consts["G_LADDER"]]
        wide = short + [dict(t=r["t"], pip=r["pip"], cnn=r["cnn"]) for r in ext]
        self.assertEqual(ladder_harmony([dict(p) for p in short], lam=1.0)[0]["t"], 0.3)
        self.assertEqual(ladder_harmony([dict(p) for p in wide], lam=1.0)[0]["t"], 1.0)
        self.assertAlmostEqual(consts["G2_DRIFT"], 0.1007, places=4)
        self.assertIn("probe_g2", {n.name for n in tree.body if isinstance(n, ast.FunctionDef)})
        body_n = src.split("def probe_n(")[1].split("def probe_g2(")[0]
        self.assertIn("G_LADDER_EXT", body_n, "probe N must score against the widened reference")

    def test_replay_of_the_live_probe_n_run_agrees_and_the_fix_moves_the_pick(self):
        # probe N run 2 picked T=0.005 (the sharp edge) on these five arms, from the two ends' 0.0112 range.
        # Scored with the range the run could have measured (0.1410) the pick is the 0.500 arm instead.
        out = self._bench().probe_n_replay()
        self.assertAlmostEqual(out["pick_ends"], 0.005, places=4)      # the live run, re-derived
        self.assertAlmostEqual(out["pick_all"], 0.5, places=3)         # A65 fixed
        self.assertGreater(out["range_all"] / out["range_ends"], 10.0)  # 12.6x, not 8x

    def test_replay_of_the_live_probe_m_run_agrees(self):
        # the live run (results/tables/probe_M_20ng.csv) picked T=2.0 with edge="soft" in 15 runs; this is the
        # same decision re-derived from the shipped code and the pasted ladder
        out = self._bench().ng_replay()
        for lam, argmax, pick, reg in out:
            self.assertAlmostEqual(argmax, 2.0, places=6)
            self.assertAlmostEqual(pick, 2.0, places=6, msg=f"lam {lam}")
            self.assertLessEqual(abs(reg), 1e-9, msg=f"lam {lam}")

    def test_noise_tier_still_lands_on_the_answer(self):
        # pins the figure the docs quote: with 0.01 class-NN noise per arm the pick stays at the answer
        T, reg = self._bench().tier_noise(n=200, seed=1)
        geo = float(np.exp(np.mean(np.log(T))))
        self.assertTrue(0.95 < geo < 1.05, f"geomean pick {geo:.4f}")     # the widened argmax is T = 1.0
        self.assertLessEqual(float(T.max()), 1.02)
        self.assertGreaterEqual(float((reg < 0.05).mean()), 0.95)

    def test_dropping_the_two_end_arms_is_worse(self):
        # the ablation the paper quotes: the objective's optimum is an end in most draws, so the ends are candidates
        out = self._bench().synthetic(n=60, seed=7)
        with_ends = np.array([o[0] for o in out])
        without = np.array([o[4] for o in out])
        self.assertGreater((with_ends < 0.02).mean(), 0.90)
        self.assertLess((without < 0.02).mean(), 0.40)
        self.assertGreater(np.median(without), 4 * max(np.median(with_ends), 1e-9))


class TestMeasuredTable(unittest.TestCase):
    def test_table_is_the_size_it_claims(self):
        self.assertEqual(len(spex.ARMS), 59)          # probe H 36 + probe I 6 + probe J 12 + probe L 5

    def test_documented_arm_reproduces(self):
        # the number that reproduced across four sessions: T=0.05, lr 3e-5, agnews
        row = [a for a in spex.ARMS if a["corpus"] == "agnews" and a["lever"] == "t050" and a["lr"] == 3e-5][0]
        self.assertAlmostEqual(row["pip"], 0.2761, places=4)
        self.assertAlmostEqual(row["class_nn"], 0.713, places=3)

    def test_headline_replication_is_in_the_table(self):
        # T=0.30 must beat T=0.05 on spread at matched drift, with no quality cost, on all three corpora
        for corpus in ("agnews", "emotion", "20ng"):
            rows = [dict(a) for a in spex.ARMS if a["corpus"] == corpus and a["lever"] in ("t050", "t300")]
            m = M.matched(rows, ref="t050")
            self.assertIn("t300", m, corpus)
            dp, dq, n = m["t300"]
            self.assertLess(dp, -0.60, f"{corpus}: dPIP {dp:+.1%} should be far below zero")
            self.assertGreater(dq, -0.005, f"{corpus}: dclass-NN {dq:+.3f} should not be a quality cost")

    def test_yelp_replicates_harder_than_any_other_corpus(self):
        # a fourth corpus, a different domain and label type: at matched drift the soft temperature is 86 %
        # below the default, and its quality is flat everywhere so there is nothing to pay
        rows = [dict(a) for a in spex.ARMS if a["corpus"] == "yelp" and a["lever"] in ("t005", "t050", "t300")]
        m = M.matched(rows, ref="t050")
        self.assertIn("t300", m)
        self.assertLess(m["t300"][0], -0.80)
        self.assertGreater(m["t300"][1], -0.02)

    def test_quality_can_reverse_on_a_small_corpus(self):
        # probe L: on bbc-news the quality axis runs the other way. At matched drift the soft arm is BOTH the
        # most stable and the most accurate, which is why a stability-only rule cannot choose a temperature.
        rows = {a["lever"]: a for a in spex.ARMS if a["corpus"] == "bbc"}
        soft, mid = rows["t800"], rows["t200"]
        self.assertAlmostEqual(soft["drift"], mid["drift"], delta=0.01)
        self.assertGreater(soft["class_nn"], mid["class_nn"] + 0.10)

    def test_pairwise_fallback_when_the_joint_window_is_empty(self):
        # yelp's t005 stops at drift 0.1855 and its anneal starts at 0.2040: no joint window, but every pair
        # against the reference still overlaps and must still be compared
        rows = [dict(a) for a in spex.ARMS if a["corpus"] == "yelp"]
        m = M.matched(rows, ref="t050")
        self.assertIn("_pairwise", m)
        self.assertIn("t300", m)

    def test_exact_twins_are_a_null_result(self):
        # F27: the adaptive controller is a temperature selector. The twin that holds its temperature must land
        # where its control lands; the ones that walk down must show the spread that sharper temperatures cost.
        import csv
        path = pathlib.Path(__file__).resolve().parents[1] / "results/tables/yelp_adaptive_twins.csv"
        rows = {r["twin"]: r for r in csv.DictReader(path.open())}
        self.assertLess(abs(float(rows["t005"]["dpip_rel"])), 0.05)
        self.assertGreater(float(rows["t300"]["dpip_rel"]), 0.50)
        self.assertGreater(float(rows["t050"]["t_off_mean"]), float(rows["t050"]["t_on_mean"]))

    def test_drift_is_not_sufficient_across_temperatures(self):
        # the crack in the old headline, pinned: on yelp the soft arms move FURTHER and disagree LESS
        yel = [a for a in spex.ARMS if a["corpus"] == "yelp"]
        soft = [a for a in yel if a["lever"] == "t300"]
        sharp = [a for a in yel if a["lever"] == "t005"]
        self.assertGreater(sum(a["drift"] for a in soft) / len(soft),
                           sum(a["drift"] for a in sharp) / len(sharp))
        self.assertLess(sum(a["pip"] for a in soft) / len(soft),
                        sum(a["pip"] for a in sharp) / len(sharp))

    def test_anneal_is_dominated_where_quality_has_headroom(self):
        for corpus in ("agnews", "20ng"):
            rows = [dict(a) for a in spex.ARMS if a["corpus"] == corpus and a["lever"] in ("t050", "t300", "anneal")]
            m = M.matched(rows, ref="t050")
            self.assertGreater(m["anneal"][1], -1, "sanity")
            self.assertLess(m["anneal"][1], m["t300"][1],
                            f"{corpus}: annealing should cost more quality than a constant 0.30")


class TestMetrics(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.y = np.repeat(np.arange(5), 20)
        centres = rng.normal(size=(5, 16)) * 3
        self.z = centres[self.y] + rng.normal(size=(100, 16)) * 0.3
        self.z_ref = self.z + rng.normal(size=self.z.shape) * 0.01

    def test_pip_is_zero_for_the_same_geometry(self):
        g = M.gram(self.z)
        self.assertAlmostEqual(M.pip(g, g), 0.0, places=12)

    def test_pip_is_invariant_to_rotation(self):
        q, _ = np.linalg.qr(np.random.default_rng(1).normal(size=(16, 16)))
        self.assertAlmostEqual(M.pip(M.gram(self.z @ q), M.gram(self.z)), 0.0, places=10)

    def test_drift_is_small_for_a_small_perturbation(self):
        self.assertLess(M.drift(self.z_ref, self.z), 0.01)

    def test_class_nn_finds_clean_clusters(self):
        self.assertGreater(M.class_nn(self.z, self.y), 0.95)

    def test_ndcg_beats_chance(self):
        self.assertGreater(M.ndcg_at_k(self.z, self.z_ref, self.y, self.y), 0.9)

    def test_effective_rank_collapse_is_one(self):
        z = np.ones((50, 8))
        self.assertAlmostEqual(M.effective_rank(z), 1.0, places=6)

    def test_spread_of_identical_runs_is_zero(self):
        g = M.gram(self.z)
        self.assertAlmostEqual(M.spread([g, g, g], g), 0.0, places=12)


class TestRecipe(unittest.TestCase):
    def test_soft_temperature_needs_a_smaller_lr_for_the_same_drift(self):
        soft = spex.recommend("agnews", "reproducibility", 0.06)
        sharp = spex.recommend("agnews", "accuracy", 0.06)
        self.assertLess(soft["lr"], sharp["lr"])

    def test_refuses_to_extrapolate(self):
        with self.assertRaises(ValueError):
            spex.recommend("agnews", "reproducibility", 0.75)

    def test_expected_values_come_from_the_table(self):
        r = spex.recommend("agnews", "reproducibility", 0.0696)      # an actual measured arm
        self.assertAlmostEqual(r["expected_pip"], 0.0795, places=3)

    def test_frontier_is_measured_not_interpolated(self):
        dom, every = frontier("agnews")
        self.assertTrue(dom)
        self.assertTrue(all(k in [p["lever"] for p in every] for k in [p["lever"] for p in dom]))

    def test_every_corpus_has_a_note(self):
        from spex.recipe import CORPUS_NOTES
        for c in spex.CORPORA:
            self.assertIn(c, CORPUS_NOTES)


class TestCLI(unittest.TestCase):
    def test_recipe_writes_a_recipe(self):
        from spex.cli import main
        self.assertEqual(main(["recipe", "--corpus", "20ng", "--drift", "0.07"]), 0)

    def test_out_of_window_is_a_refusal_not_a_crash(self):
        from spex.cli import main
        self.assertEqual(main(["recipe", "--corpus", "agnews", "--goal", "reproducibility",
                               "--drift", "0.9"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
