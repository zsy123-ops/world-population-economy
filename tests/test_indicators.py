import unittest

import numpy as np
import pandas as pd

from src.indicators import add_annual_growth, add_share, endpoint_change
from src.reference import country_table


class IndicatorTests(unittest.TestCase):
    def test_growth_zero_base_and_gap(self):
        panel = pd.DataFrame(
            {
                "country_code": ["A", "A", "A", "A"],
                "year": [2000, 2001, 2002, 2003],
                "gdp_current_usd": [100.0, 110.0, 0.0, 50.0],
            }
        )
        out = add_annual_growth(panel, "gdp_current_usd", "gdp_growth_pct")
        values = out.sort_values("year")["gdp_growth_pct"].tolist()
        self.assertTrue(np.isnan(values[0]))
        self.assertAlmostEqual(values[1], 10.0)
        self.assertAlmostEqual(values[2], -100.0)
        self.assertTrue(np.isnan(values[3]))

        gapped = pd.DataFrame(
            {"country_code": ["A", "A"], "year": [2000, 2002], "gdp_current_usd": [100.0, 121.0]}
        )
        gapped_out = add_annual_growth(gapped, "gdp_current_usd", "gdp_growth_pct")
        self.assertTrue(gapped_out["gdp_growth_pct"].isna().all())

    def test_share_ignores_missing_and_unclassified(self):
        panel = pd.DataFrame(
            {
                "country_code": ["A", "B", "C", "D"],
                "year": [2000, 2000, 2000, 2000],
                "continent": ["亚洲", "亚洲", "亚洲", "未分类"],
                "population": [50.0, np.nan, 50.0, 100.0],
            }
        )
        out = add_share(panel, "population", "population_share_in_continent_pct")
        shares = out.set_index("country_code")["population_share_in_continent_pct"]
        self.assertAlmostEqual(shares["A"], 50.0)
        self.assertTrue(np.isnan(shares["B"]))
        self.assertAlmostEqual(shares["C"], 50.0)
        self.assertTrue(np.isnan(shares["D"]))

    def test_endpoint_change(self):
        group = pd.DataFrame({"year": [2000, 2005, 2010], "gdp_current_usd": [100.0, np.nan, 200.0]})
        result = endpoint_change(group, "gdp_current_usd", "gdp")
        self.assertEqual(result["gdp_span_years"], 10)
        self.assertAlmostEqual(result["gdp_cumulative_pct"], 100.0)
        self.assertAlmostEqual(result["gdp_cagr_pct"], (2 ** (1 / 10) - 1) * 100)

    def test_country_table_covers_six_continents(self):
        table = country_table()
        self.assertFalse(table["country_code"].duplicated().any())
        self.assertEqual(set(table["continent"]), {"亚洲", "欧洲", "非洲", "北美洲", "南美洲", "大洋洲"})


if __name__ == "__main__":
    unittest.main()
