"""Section 5.1 synthetic unit tests for When Driving Is No Longer an Option (Draft 2).

Uses constructed synthetic numbers only — zero study outcomes.
Must pass 100% before any PUMS data processing.
"""
from __future__ import annotations

import math
import unittest
from unittest.mock import patch

import sdr_wrapper as sw


def _make_81(base: float, delta: float) -> list[float]:
    """Construct [base, base+delta, base-delta, ...] (80 replicates, 40 +delta, 40 -delta).

    Exact SDR SE = sqrt((4/80) * 80 * delta^2) = 2 * |delta|.
    """
    reps = [base + delta if i % 2 == 0 else base - delta for i in range(80)]
    return [base] + reps


class TestSection51SyntheticUnit(unittest.TestCase):
    def test_01_pbstats_pin_verified(self):
        info = sw.verify_pbstats_pin()
        self.assertEqual(info["version"], "0.1.0")
        self.assertEqual(info["tree_sha256"], sw.EXPECTED_TREE_SHA256)
        self.assertEqual(info["git_commit"], sw.EXPECTED_GIT_COMMIT)

    def test_02_exact_sdr_count_hand_calculated(self):
        # base = 1000, delta = 25 -> SE = sqrt(4/80 * 80 * 625) = sqrt(2500) = 50.0
        vals = _make_81(1000.0, 25.0)
        res = sw.evaluate_count(vals, n_unweighted=100)
        self.assertAlmostEqual(res["estimate"], 1000.0, places=12)
        self.assertAlmostEqual(res["se"], 50.0, places=12)
        self.assertAlmostEqual(res["moe90"], 1.645 * 50.0, places=12)
        self.assertAlmostEqual(res["ci95_low"], 1000.0 - 1.96 * 50.0, places=12)
        self.assertAlmostEqual(res["ci95_high"], 1000.0 + 1.96 * 50.0, places=12)
        self.assertAlmostEqual(res["cv"], 0.05, places=12)
        self.assertEqual(res["tier"], "Reported")
        self.assertEqual(res["display_estimate"], "1,000")
        self.assertEqual(res["display_moe90"], "±82")

    def test_03_exact_sdr_share_hand_calculated(self):
        # Constant denominator D = 2000; numerator N = 500 +/- 10 -> p_r = 0.25 +/- 0.005
        # Exact SE(p) = 2 * 0.005 = 0.01; CV(p) = 0.01 / 0.25 = 0.04
        num = _make_81(500.0, 10.0)
        den = _make_81(2000.0, 0.0)
        res = sw.evaluate_share(num, den, n_num=60, n_den=200)
        self.assertAlmostEqual(res["estimate"], 0.25, places=12)
        self.assertAlmostEqual(res["se"], 0.01, places=12)
        self.assertAlmostEqual(res["moe90"], 1.645 * 0.01, places=12)
        self.assertAlmostEqual(res["cv"], 0.04, places=12)
        self.assertEqual(res["tier"], "Reported")
        self.assertEqual(res["display_estimate"], "25.0%")
        self.assertEqual(res["display_moe90"], "±1.6 pp")

    def test_04_unrounded_smr_2026_boundaries(self):
        # Boundary 1: CV = 0.3000001 (rounds to 0.30 at 2dp, MUST be Indicative, NOT Reported)
        # SE = 2 * delta -> delta = 0.5 * CV * base
        base = 1000.0
        vals_just_above_30 = _make_81(base, 0.5 * 0.3000001 * base)
        res1 = sw.evaluate_count(vals_just_above_30, n_unweighted=100)
        self.assertGreater(res1["cv"], 0.30)
        self.assertEqual(res1["tier"], "Indicative")

        # Exact 0.30 -> Reported
        vals_exact_30 = _make_81(base, 0.5 * 0.30 * base)
        res2 = sw.evaluate_count(vals_exact_30, n_unweighted=100)
        self.assertAlmostEqual(res2["cv"], 0.30, places=12)
        self.assertEqual(res2["tier"], "Reported")

        # Boundary 2: CV = 0.5000001 (rounds to 0.50 at 2dp, MUST be Suppressed, NOT Indicative)
        vals_just_above_50 = _make_81(base, 0.5 * 0.5000001 * base)
        res3 = sw.evaluate_count(vals_just_above_50, n_unweighted=100)
        self.assertGreater(res3["cv"], 0.50)
        self.assertEqual(res3["tier"], "Suppressed")

        # Sample size boundaries: 29 -> Suppressed, 30 -> Indicative, 49 -> Indicative, 50 -> Reported
        low_cv_vals = _make_81(1000.0, 10.0)  # CV = 0.02
        self.assertEqual(sw.evaluate_count(low_cv_vals, 29)["tier"], "Suppressed")
        self.assertEqual(sw.evaluate_count(low_cv_vals, 30)["tier"], "Indicative")
        self.assertEqual(sw.evaluate_count(low_cv_vals, 49)["tier"], "Indicative")
        self.assertEqual(sw.evaluate_count(low_cv_vals, 50)["tier"], "Reported")

    def test_05_wd4_invalid_denominator_full_zero_or_neg(self):
        num = _make_81(10.0, 1.0)
        den_zero = [0.0] + [100.0] * 80
        den_neg = [-5.0] + [100.0] * 80
        with patch.object(sw.pbstats, "sdr_se", side_effect=AssertionError("sdr_se must NOT be called")):
            r0 = sw.evaluate_share(num, den_zero, n_num=0, n_den=0)
            rn = sw.evaluate_share(num, den_neg, n_num=5, n_den=10)
        for r in (r0, rn):
            self.assertEqual(r["tier"], "Suppressed")
            self.assertEqual(r["edge_flag"], "invalid replicate denominator")
            self.assertEqual(r["display_estimate"], "— (sample too small)")
            self.assertIsNone(r["se"])

    def test_06_wd4_invalid_replicate_denominator_zero_and_negative(self):
        num = _make_81(100.0, 5.0)
        den_rep_zero = _make_81(500.0, 10.0)
        den_rep_zero[17] = 0.0
        den_rep_neg = _make_81(500.0, 10.0)
        den_rep_neg[42] = -0.5
        with patch.object(sw.pbstats, "sdr_se", side_effect=AssertionError("sdr_se must NOT be called")):
            r0 = sw.evaluate_share(num, den_rep_zero, n_num=60, n_den=200)
            rn = sw.evaluate_share(num, den_rep_neg, n_num=60, n_den=200)
        for r in (r0, rn):
            self.assertEqual(r["tier"], "Suppressed")
            self.assertEqual(r["edge_flag"], "invalid replicate denominator")
            self.assertEqual(r["display_estimate"], "— (sample too small)")
            self.assertIsNone(r["se"])

    def test_07_wd4_small_denominator_and_denominator_cv_bands(self):
        # Small denominator n_den = 29 -> Suppressed
        num = _make_81(100.0, 2.0)
        den = _make_81(200.0, 2.0)
        r_small = sw.evaluate_share(num, den, n_num=20, n_den=29)
        self.assertEqual(r_small["tier"], "Suppressed")

        # Denominator 30 <= n_den < 50 -> at most Indicative
        r_ind_n = sw.evaluate_share(num, den, n_num=35, n_den=45)
        self.assertEqual(r_ind_n["tier"], "Indicative")

        # Denominator CV in (0.30, 0.50] with share CV == 0 (numerator scales identically with denominator)
        # num = 0.5 * den -> share is constant 0.50 (share CV = 0), n_num = 60, n_den = 100
        # den CV = 0.35 -> den_tier = Indicative, num_tier = Indicative -> final = Indicative
        den_cv35 = _make_81(1000.0, 0.5 * 0.35 * 1000.0)
        num_scaled = [0.5 * v for v in den_cv35]
        r_dencv35 = sw.evaluate_share(num_scaled, den_cv35, n_num=60, n_den=100)
        self.assertAlmostEqual(r_dencv35["cv"], 0.0, places=12)
        self.assertEqual(r_dencv35["den_tier"], "Indicative")
        self.assertEqual(r_dencv35["tier"], "Indicative")

        # Denominator CV > 0.50 -> Suppressed even if share CV == 0 and n >= 50
        den_cv55 = _make_81(1000.0, 0.5 * 0.55 * 1000.0)
        num_scaled55 = [0.5 * v for v in den_cv55]
        r_dencv55 = sw.evaluate_share(num_scaled55, den_cv55, n_num=60, n_den=100)
        self.assertEqual(r_dencv55["den_tier"], "Suppressed")
        self.assertEqual(r_dencv55["tier"], "Suppressed")

    def test_08_wd4_zero_numerator_valid_and_small_denominator(self):
        den = _make_81(1000.0, 20.0)
        num_all_zero = [0.0] * 81
        r_z_valid = sw.evaluate_share(num_all_zero, den, n_num=0, n_den=60)
        self.assertEqual(r_z_valid["tier"], "Suppressed")
        self.assertEqual(r_z_valid["edge_flag"], "zero-count")
        self.assertEqual(r_z_valid["se"], 0.0)
        self.assertIsNone(r_z_valid["cv"])
        self.assertEqual(r_z_valid["display_estimate"], "— (sample too small; zero sample count)")

        # N = 0 with valid denominator n_den = 30 and one non-zero replicate N_1 = 50 -> SE > 0 via SDR
        num_one_rep = [0.0] + [50.0] + [0.0] * 79
        r_z_rep = sw.evaluate_share(num_one_rep, den, n_num=0, n_den=30)
        self.assertEqual(r_z_rep["tier"], "Suppressed")
        self.assertEqual(r_z_rep["edge_flag"], "zero-count")
        expected_se = math.sqrt((4.0 / 80.0) * ((50.0 / den[1]) ** 2))
        self.assertAlmostEqual(r_z_rep["se"], expected_se, places=12)
        self.assertIsNone(r_z_rep["cv"])
        self.assertEqual(r_z_rep["display_estimate"], "— (sample too small; zero sample count)")

        # N = 0 with small denominator n_den = 29 -> Suppressed, NO zero-count statement
        r_z_small = sw.evaluate_share(num_all_zero, den, n_num=0, n_den=29)
        self.assertEqual(r_z_small["tier"], "Suppressed")
        self.assertEqual(r_z_small["edge_flag"], "")
        self.assertEqual(r_z_small["display_estimate"], "— (sample too small)")

    def test_09_typehugq_exclusion_and_join_integrity(self):
        base_weights = {"PWGTP": 10}
        for r in range(1, 81):
            base_weights[f"PWGTP{r}"] = 10

        housing = [
            # Valid solo 65+ no-vehicle housing unit
            {"SERIALNO": "H1", "STATE": "10", "PUMA": "00101", "TYPEHUGQ": "1", "NP": "1", "VEH": "0"},
            # Group quarters with NP=1 (MUST be excluded!)
            {"SERIALNO": "GQ1", "STATE": "10", "PUMA": "00101", "TYPEHUGQ": "2", "NP": "1", "VEH": ""},
            # Non-institutional GQ with NP=1 (MUST be excluded!)
            {"SERIALNO": "GQ2", "STATE": "10", "PUMA": "00101", "TYPEHUGQ": "3", "NP": "1", "VEH": ""},
            # Housing unit with NP=2 (not solo, included in pop_65plus_cd only)
            {"SERIALNO": "H2", "STATE": "10", "PUMA": "00101", "TYPEHUGQ": "1", "NP": "2", "VEH": "0"},
            # Housing unit solo with 1 vehicle (included in pop_65plus_cd and solo_65plus, NOT noveh)
            {"SERIALNO": "H3", "STATE": "10", "PUMA": "00101", "TYPEHUGQ": "1", "NP": "1", "VEH": "1"},
        ]
        persons = [
            {"SERIALNO": "H1", "SPORDER": "1", "STATE": "10", "PUMA": "00101", "AGEP": "72", "RELSHIPP": "20", "DPHY": "1", "DOUT": "2", "DEYE": "2", "DIS": "1", **base_weights},
            {"SERIALNO": "GQ1", "SPORDER": "1", "STATE": "10", "PUMA": "00101", "AGEP": "80", "RELSHIPP": "37", "DPHY": "1", "DOUT": "1", "DEYE": "1", "DIS": "1", **base_weights},
            {"SERIALNO": "GQ2", "SPORDER": "1", "STATE": "10", "PUMA": "00101", "AGEP": "70", "RELSHIPP": "38", "DPHY": "1", "DOUT": "1", "DEYE": "1", "DIS": "1", **base_weights},
            {"SERIALNO": "H2", "SPORDER": "1", "STATE": "10", "PUMA": "00101", "AGEP": "68", "RELSHIPP": "20", "DPHY": "1", "DOUT": "1", "DEYE": "1", "DIS": "1", **base_weights},
            {"SERIALNO": "H3", "SPORDER": "1", "STATE": "10", "PUMA": "00101", "AGEP": "75", "RELSHIPP": "20", "DPHY": "1", "DOUT": "1", "DEYE": "1", "DIS": "1", **base_weights},
        ]
        counts = sw.validate_and_classify_records(housing, persons)
        self.assertEqual(counts["pop_65plus_cd"], 3)
        self.assertEqual(counts["solo_65plus"], 2)
        self.assertEqual(counts["solo_noveh_65plus"], 1)
        self.assertEqual(counts["primary_dphy"], 1)
        self.assertEqual(counts["sec_dout"], 0)
        self.assertEqual(counts["sec_deye"], 0)
        self.assertEqual(counts["sec_dis"], 1)
        self.assertEqual(counts["sec_dphy_or_dout"], 1)

        # Unmatched SERIALNO raises
        bad_p = dict(persons[0], SERIALNO="MISSING")
        with self.assertRaises(ValueError):
            sw.validate_and_classify_records(housing, [bad_p])

        # PUMA mismatch raises
        bad_puma = dict(persons[0], PUMA="99999")
        with self.assertRaises(ValueError):
            sw.validate_and_classify_records(housing, [bad_puma])


if __name__ == "__main__":
    unittest.main(verbosity=2)
