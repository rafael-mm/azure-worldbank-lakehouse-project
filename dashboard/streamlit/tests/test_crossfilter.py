import unittest

import pandas as pd

from components.crossfilter import apply_cross_filter, selected_values_from_points


class CrossFilterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = pd.DataFrame(
            {
                "country_code": ["BRA", "CAN", "IND"],
                "current_region": ["Americas", "Americas", "Asia"],
            }
        )

    def test_selection_filters_peer_visuals_by_stable_dimension(self) -> None:
        selection = {
            "source": "map",
            "dimension": "country_code",
            "values": ["BRA", "IND"],
        }

        result = apply_cross_filter(self.data, selection, visual="top10")

        self.assertEqual(result["country_code"].tolist(), ["BRA", "IND"])

    def test_source_visual_remains_unfiltered(self) -> None:
        selection = {
            "source": "map",
            "dimension": "country_code",
            "values": ["BRA"],
        }

        result = apply_cross_filter(self.data, selection, visual="map")

        self.assertEqual(result["country_code"].tolist(), ["BRA", "CAN", "IND"])

    def test_selection_values_are_deduplicated_and_sorted(self) -> None:
        points = [
            {"customdata": ["IND"]},
            {"customdata": ["BRA"]},
            {"customdata": ["IND"]},
            {},
        ]

        self.assertEqual(
            selected_values_from_points(points),
            ["BRA", "IND"],
        )

    def test_missing_customdata_index_is_ignored(self) -> None:
        points = [{"customdata": ["BRA"]}]

        self.assertEqual(selected_values_from_points(points, 1), [])


if __name__ == "__main__":
    unittest.main()
