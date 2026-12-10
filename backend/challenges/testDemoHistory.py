from datetime import date
from unittest import TestCase

from challenges.domain.demoHistory import demo_stars


class DemoHistoryTests(TestCase):
    def test_demo_pattern_and_backlog_override(self):
        for day, expected in (
            (date(2026, 12, 1), None),
            (date(2026, 11, 2), 2),
            (date(2026, 11, 3), None),
            (date(2026, 11, 30), 0),
        ):
            with self.subTest(day=day):
                self.assertEqual(demo_stars(day), expected)
