"""Every number the README quotes is pinned here. Run: python -m unittest discover -s tests -v"""
import pathlib
import unittest

import numpy as np

import spex
from spex import metrics as M
from spex.recipe import frontier


class TestMeasuredTable(unittest.TestCase):
    def test_table_is_the_size_it_claims(self):
        self.assertEqual(len(spex.ARMS), 54)          # probe H 36 + probe I 6 + probe J 12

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
