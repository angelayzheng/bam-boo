from datetime import date, datetime, timezone

from django.test import SimpleTestCase

from challenges.domain.calendarClock import calendar_today


class CalendarClockTests(SimpleTestCase):
    def test_utc_time_uses_the_toronto_calendar_date(self):
        moment = datetime(2026, 12, 3, 3, 30, tzinfo=timezone.utc)

        self.assertEqual(calendar_today(moment), date(2026, 12, 2))

    def test_dst_spring_forward_keeps_the_same_calendar_date(self):
        before = datetime(2026, 3, 8, 6, 59, tzinfo=timezone.utc)
        after = datetime(2026, 3, 8, 7, 0, tzinfo=timezone.utc)

        self.assertEqual(calendar_today(before), date(2026, 3, 8))
        self.assertEqual(calendar_today(after), date(2026, 3, 8))

    def test_dst_fall_back_keeps_the_same_calendar_date(self):
        before = datetime(2026, 11, 1, 5, 59, tzinfo=timezone.utc)
        after = datetime(2026, 11, 1, 6, 0, tzinfo=timezone.utc)

        self.assertEqual(calendar_today(before), date(2026, 11, 1))
        self.assertEqual(calendar_today(after), date(2026, 11, 1))

    def test_leap_day_is_preserved(self):
        moment = datetime(2028, 2, 29, 12, 0, tzinfo=timezone.utc)

        self.assertEqual(calendar_today(moment), date(2028, 2, 29))

    def test_year_rollover_uses_the_previous_calendar_year(self):
        moment = datetime(2027, 1, 1, 4, 59, tzinfo=timezone.utc)

        self.assertEqual(calendar_today(moment), date(2026, 12, 31))
