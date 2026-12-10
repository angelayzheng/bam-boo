"""Composition-root clock used by Django adapters and use cases.

The E2E suite pins one fixture date. The clock anchors to that date and advances
with real elapsed time, so timing stars remain meaningful while completion dates
stay on the fixture day. Outside E2E no anchor is supplied and the real UTC clock
is used.
"""

from datetime import date, datetime, time, timedelta, timezone
from time import monotonic

from challenges.domain.calendarClock import CALENDAR_TIME_ZONE, calendar_today


class AnchoredClock:
    def __init__(self, today: str | date | None = None):
        if isinstance(today, str):
            today = date.fromisoformat(today)
        self._today = today
        self._started = monotonic()
        self._base = (
            datetime.combine(today, time(17, 0), tzinfo=timezone.utc)
            if today is not None
            else None
        )

    def now(self) -> datetime:
        if self._base is None:
            return datetime.now(timezone.utc)
        return self._base + timedelta(seconds=monotonic() - self._started)

    def today(self) -> date:
        if self._today is not None:
            return self._today
        return calendar_today(self.now())
