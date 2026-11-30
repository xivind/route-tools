import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from web import wheel


class OptionsTests(unittest.TestCase):
    def test_defaults(self):
        options, errors = wheel.parse_options({})
        self.assertEqual(errors, {})
        self.assertEqual(options, wheel.DEFAULT_OPTIONS)

    def test_transparent_theme_only_with_transparent_background(self):
        options, _ = wheel.parse_options({"background": "white", "transparent_theme": "dark"})
        self.assertIsNone(options.transparent_theme)
        options, _ = wheel.parse_options({"background": "transparent", "transparent_theme": "dark"})
        self.assertEqual(options.transparent_theme, "dark")
        options, _ = wheel.parse_options({"background": "transparent"})
        self.assertEqual(options.transparent_theme, "light")

    def test_rejects_bad_values_with_messages(self):
        options, errors = wheel.parse_options(
            {"map_scale": "450", "transit_gap_min": "0", "transit_min_km": "-1", "output": "gif"})
        self.assertIsNone(options)
        self.assertEqual(errors, {
            "map_scale": "Map scale must be between 100 and 400 %.",
            "transit_gap_min": "Pause must be more than 0 minutes.",
            "transit_min_km": "Distance cannot be negative.",
            "output": "Choose one of the options.",
        })

    def test_map_scale_ignored_for_interactive_output(self):
        options, errors = wheel.parse_options({"output": "html", "map_scale": "999"})
        self.assertEqual(errors, {})
        self.assertEqual(options.map_scale, 100.0)

    def test_describe_options(self):
        self.assertEqual(wheel.describe_options(wheel.DEFAULT_OPTIONS),
                         "PNG image · Dark · Map scale 100 % · Train or ferry 10 min, 1 km")
        options, _ = wheel.parse_options({"output": "html", "background": "transparent",
                                          "transparent_theme": "dark", "transit_between_files": "on",
                                          "transit_gap_min": "15", "transit_min_km": "2.5"})
        self.assertEqual(wheel.describe_options(options),
                         "Interactive pages · Transparent, for dark backgrounds · "
                         "Train or ferry 15 min, 2.5 km, also between rides")


class GpxNameTests(unittest.TestCase):
    def test_is_gpx_name(self):
        self.assertTrue(wheel.is_gpx_name("Tur.GPX"))
        self.assertFalse(wheel.is_gpx_name("notes.txt"))
        self.assertFalse(wheel.is_gpx_name("ride.fit.gz"))

    def test_safe_gpx_name_lowercases_extension_and_strips_folders(self):
        taken = set()
        self.assertEqual(wheel.safe_gpx_name("Tur.GPX", taken), "Tur.gpx")
        self.assertEqual(wheel.safe_gpx_name("../evil.gpx", taken), "evil.gpx")
        self.assertEqual(wheel.safe_gpx_name("C:\\rides\\day 1.gpx", taken), "day 1.gpx")
        self.assertEqual(wheel.safe_gpx_name(".hidden.gpx", taken), "hidden.gpx")

    def test_safe_gpx_name_replaces_unsafe_characters(self):
        self.assertEqual(wheel.safe_gpx_name("Tobermory: 🌨.gpx", set()), "Tobermory_ _.gpx")

    def test_safe_gpx_name_numbers_duplicates(self):
        taken = set()
        names = [wheel.safe_gpx_name("day.gpx", taken) for _ in range(3)]
        self.assertEqual(names, ["day.gpx", "day-2.gpx", "day-3.gpx"])
        self.assertEqual(wheel.safe_gpx_name(".gpx", taken), "ride.gpx")


if __name__ == "__main__":
    unittest.main()
