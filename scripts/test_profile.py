import unittest
from datetime import date, timedelta
from xml.etree import ElementTree

from update_profile import language_chart, monthly_counts, render, streak, update_stars


class ProfileTests(unittest.TestCase):
    def test_streak_across_years(self):
        today = date(2026, 1, 1)
        days = {today - timedelta(days=i): 1 for i in (1, 2, 4)}
        self.assertEqual(streak(days, today), 2)
        self.assertEqual(streak(days, today + timedelta(days=1)), 0)
        days[today] = 5
        self.assertEqual(streak(days, today), 3)

    def test_rolling_months(self):
        today = date(2025, 1, 1)
        days = {date(2024, 1, 31): 5, date(2024, 2, 29): 1,
                date(2024, 2, 1): 7, today: 3, date(2025, 1, 2): 9}
        months = monthly_counts(days, today)
        self.assertEqual(len(months), 12)
        self.assertEqual(months[0], (date(2024, 2, 1), 8))
        self.assertEqual(months[-1], (today, 3))

    def test_empty_calendar(self):
        svg = render((0, 0, 0), {}, date(2025, 1, 1))
        ElementTree.fromstring(svg)
        self.assertIn("0-day streak", svg)

    def test_update_one_star_count(self):
        card = '<text id="stars" x="2">10</text>'
        self.assertEqual(update_stars(card, 3), '<text id="stars" x="2">3</text>')
        with self.assertRaises(ValueError):
            update_stars(card + card, 5)

    def test_top_five_use_full_denominator(self):
        svg = language_chart({"A&B": 5, "B": 1, "C": 1, "D": 1, "E": 1, "F": 1})
        ElementTree.fromstring(f"<svg>{svg}</svg>")
        self.assertIn("A&amp;B", svg)
        self.assertIn("50.0%", svg)
        self.assertNotIn(">F<", svg)

    def test_radar_sweep_and_language_animations(self):
        svg = render((34, 2, 1), {}, date(2026, 3, 1), {"C": 10, "Java": 5})
        root = ElementTree.fromstring(svg)
        sweep = root.find(".//{*}animateTransform")
        self.assertEqual((sweep.get("type"), sweep.get("to")), ("rotate", "360"))
        self.assertEqual(len(root.findall('.//{*}animate[@attributeName="r"]')), 2)
        for animation in root.findall(".//{*}animate"):
            times = list(map(float, animation.get("keyTimes").split(";")))
            self.assertEqual(times, sorted(set(times)))
            self.assertEqual((times[0], times[-1]), (0, 1))
            self.assertEqual(len(times), len(animation.get("values").split(";")))

    def test_final_bar_width_and_reduced_motion(self):
        args = ((34, 2, 1), {date(2026, 2, 5): 7}, date(2026, 3, 1), {"C": 3, "JS": 1})
        moving = ElementTree.fromstring(render(*args))
        still = ElementTree.fromstring(render(*args, animated=False))
        self.assertIsNone(still.find(".//{*}animate"))
        self.assertIsNone(still.find(".//{*}animateTransform"))
        for i, expected in enumerate([324.75, 108.25]):
            changes = moving.find(f'.//{{*}}clipPath[@id="bar-{i}"]//{{*}}animate')
            self.assertEqual(float(changes.get("values").split(";")[-1]), expected)
        def readings(root):
            return [t.text for t in root.findall(".//{*}text") if t.text != "LOADING"]
        self.assertEqual(readings(moving), readings(still))
