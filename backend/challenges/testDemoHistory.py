from datetime import date
from unittest import TestCase

from challenges.domain.demoHistory import demo_stars


class DemoHistoryTests(TestCase):
    def test_last_backlog_day_is_missed(self):
        self.assertIsNone(demo_stars(date(2026, 12, 1)))

    def test_other_days_follow_the_pattern(self):
        self.assertEqual(demo_stars(date(2026, 11, 2)), 2)
        self.assertIsNone(demo_stars(date(2026, 11, 3)))
        self.assertEqual(demo_stars(date(2026, 11, 30)), 0)
