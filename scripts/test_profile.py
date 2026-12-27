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
