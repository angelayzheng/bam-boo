from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

from django.test import SimpleTestCase

from challenges.domain.calendarClock import calendar_today
from config.clock import AnchoredClock


class AnchoredClockTests(SimpleTestCase):
    def test_anchored_clock_stays_on_the_fixture_date_and_advances(self):
        base = datetime(2026, 12, 3, 17, 0, tzinfo=timezone.utc)
        with patch("config.clock.monotonic", side_effect=[100.0, 111.0, 122.0]):
            clock = AnchoredClock("2026-12-03")
            first = clock.now()
            second = clock.now()
        self.assertEqual(clock.today(), date(2026, 12, 3))
        self.assertEqual(first, base + timedelta(seconds=11))
        self.assertEqual(second - first, timedelta(seconds=11))

    def test_unconfigured_clock_uses_the_real_calendar_date(self):
        clock = AnchoredClock()
        self.assertEqual(clock.today(), calendar_today(clock.now()))
