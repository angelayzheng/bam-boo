import os
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

from django.test import SimpleTestCase

from challenges.domain.calendarClock import calendar_now, calendar_today


class CalendarClockTests(SimpleTestCase):
    def test_toronto_date_handles_dst_leap_and_year_rollover(self):
        for moment, expected in (
            (datetime(2026, 12, 3, 3, 30, tzinfo=timezone.utc), date(2026, 12, 2)),
            (datetime(2026, 3, 8, 6, 59, tzinfo=timezone.utc), date(2026, 3, 8)),
            (datetime(2026, 3, 8, 7, 0, tzinfo=timezone.utc), date(2026, 3, 8)),
            (datetime(2026, 11, 1, 5, 59, tzinfo=timezone.utc), date(2026, 11, 1)),
            (datetime(2026, 11, 1, 6, 0, tzinfo=timezone.utc), date(2026, 11, 1)),
            (datetime(2028, 2, 29, 12, 0, tzinfo=timezone.utc), date(2028, 2, 29)),
            (datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc), date(2026, 12, 31)),
        ):
            with self.subTest(moment=moment):
                self.assertEqual(calendar_today(moment), expected)

    def test_e2e_today_override_matches_the_browser_and_seed_date(self):
        base = datetime(2026, 12, 3, 17, 0, tzinfo=timezone.utc)
        with (
            patch.dict(os.environ, {"BAMBOO_E2E_TODAY": "2026-12-03"}),
            patch("challenges.domain.calendarClock._E2E_CLOCK_START", 100.0),
            patch(
                "challenges.domain.calendarClock.monotonic",
                side_effect=[100.0, 111.0],
            ),
        ):
            self.assertEqual(calendar_today(), date(2026, 12, 3))
            self.assertEqual(
                calendar_today(datetime(2027, 1, 2, 12, 0, tzinfo=timezone.utc)),
                date(2027, 1, 2),
            )
            first = calendar_now()
            second = calendar_now()
        self.assertEqual(first, base)
        self.assertEqual(second - first, timedelta(seconds=11))
