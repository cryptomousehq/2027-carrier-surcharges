import contextlib
import csv
import io
import json
import unittest

import formulas


class CarrierTests(unittest.TestCase):
    def test_default_results(self):
        expected = {
            "ups": (24.46, 26.30, 1.84, 7.5, 737, 8848, 40.5),
            "fedex": (24.35, 25.96, 1.61, 6.6, 645, 7738, 39.9),
            "usps": (10.26, 11.17, 0.91, 8.8, 363, 4354, 17.2),
        }
        for carrier, e in expected.items():
            with self.subTest(carrier=carrier):
                r = formulas.calculate(carrier)
                self.assertEqual(f"{r['cost_2026']:.2f}", f"{e[0]:.2f}")
                self.assertEqual(f"{r['cost_2027']:.2f}", f"{e[1]:.2f}")
                self.assertEqual(f"{r['increase_per_parcel']:.2f}", f"{e[2]:.2f}")
                self.assertEqual(f"{r['increase_pct']:.1f}", f"{e[3]:.1f}")
                self.assertEqual(r["monthly_margin_hit"], e[4])
                self.assertEqual(r["annual_margin_hit"], e[5])
                self.assertEqual(f"{r['shipping_pct_of_aov_2027']:.1f}", f"{e[6]:.1f}")

    def test_exact_ups_formula(self):
        r = formulas.calculate("ups")
        old = (9.50 + .85 * 6.50 + .25 * 6.55 + .08 * 8.85 + .05 * 33.25) * 1.285
        new = (9.50 * 1.059 + .85 * 7.10 + .25 * 7.15 + .08 * 9.65 + .05 * 36.25) * 1.285
        self.assertAlmostEqual(r["cost_2026"], old)
        self.assertAlmostEqual(r["cost_2027"], new)

    def test_fuel_override(self):
        zero = dict(base=10, residential_pct=0, das_pct=0, extended_das_pct=0, additional_handling_pct=0)
        for carrier in ("ups", "fedex"):
            r = formulas.calculate(carrier, fuel_pct=20, **zero)
            self.assertAlmostEqual(r["cost_2026"], 12)
            self.assertAlmostEqual(r["cost_2027"], 10 * 1.059 * 1.2)
        r = formulas.calculate("usps", fuel_pct=20, **zero)
        self.assertAlmostEqual(r["cost_2026"], 10.8)
        self.assertAlmostEqual(r["cost_2027"], 10 * 1.059 * 1.2)
        self.assertAlmostEqual(formulas.calculate("ups", fuel_pct=0, **zero)["cost_2026"], 10)

    def test_input_limits(self):
        r = formulas.calculate("ups", base=0, monthly_parcels=0, average_order_value=0,
                               residential_pct=-5, das_pct=-1, extended_das_pct=0, additional_handling_pct=0)
        self.assertEqual(r["monthly_parcels"], 1)
        self.assertAlmostEqual(r["cost_2026"], .5 * 1.285)
        self.assertAlmostEqual(r["shipping_pct_of_aov_2027"], r["cost_2027"] * 100)
        high = formulas.calculate("ups", residential_pct=150)
        self.assertEqual(high, formulas.calculate("ups", residential_pct=100))
        self.assertEqual(formulas.calculate("ups", monthly_parcels=10.9)["monthly_parcels"], 10)

    def test_overrides(self):
        r = formulas.calculate("ups", overrides={"ups_residential": {"value_2027": 0}})
        base = formulas.calculate("ups")
        self.assertAlmostEqual(base["cost_2027"] - r["cost_2027"], .85 * 7.10 * 1.285)
        self.assertEqual(formulas.calculate("ups"), base)
        with self.assertRaises(ValueError):
            formulas.calculate("ups", overrides={"missing": {"value_2027": 1}})
        with self.assertRaises(ValueError):
            formulas.calculate("other")

    def test_fedex_minimum_weight(self):
        self.assertEqual(formulas.fedex_dimension_billable_weight(5, "2027-01-17"), 40)
        self.assertEqual(formulas.fedex_dimension_billable_weight(5, "2027-01-18"), 50)
        self.assertEqual(formulas.fedex_dimension_billable_weight(60, "2027-01-18"), 60)

    def test_data_files_match(self):
        for name in ("surcharges", "sources"):
            with (formulas.DATA / f"{name}.json").open(encoding="utf-8") as f:
                js = json.load(f)[name]
            with (formulas.DATA / f"{name}.csv").open(encoding="utf-8", newline="") as f:
                cs = list(csv.DictReader(f))
            self.assertEqual(len(js), len(cs))
            for a, b in zip(js, cs):
                self.assertEqual({k: "" if v is None else str(v) for k, v in a.items()}, b)
        rates, config = formulas.load_data()
        for c in config["carriers"].values():
            for k in ("gri", "fuel") + formulas.COMPONENTS:
                self.assertIn(c[k], rates)

    def test_cli(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            formulas.main(["--carrier", "usps", "--json"])
        self.assertEqual(json.loads(out.getvalue())[0]["carrier"], "usps")


if __name__ == "__main__":
    unittest.main()
