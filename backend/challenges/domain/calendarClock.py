"""The calendar's definition of "today".

The frontend uses the same zone (CALENDAR_TIME_ZONE in calendarEntry.ts), so the
highlighted day and the available day always agree. Keep the two in sync.
"""

import os
from datetime import date, datetime, time, timedelta, timezone
from time import monotonic
from zoneinfo import ZoneInfo

CALENDAR_TIME_ZONE = ZoneInfo("America/Toronto")
_E2E_CLOCK_START = monotonic()


def calendar_today(now: datetime | None = None) -> date:
    """The current date in the calendar time zone (injectable for tests).

    The Playwright suite sets ``BAMBOO_E2E_TODAY`` so Django, the browser clock,
    and the seeded challenge data all agree on one date. It is unset outside the
    E2E environment, and an explicit ``now`` always wins.
    """
    if now is not None:
        return now.astimezone(CALENDAR_TIME_ZONE).date()
    override = os.environ.get("BAMBOO_E2E_TODAY")
    if override:
        return date.fromisoformat(override)
    return datetime.now(CALENDAR_TIME_ZONE).date()


def calendar_now() -> datetime:
    """The current instant, pinned by the same E2E date override as the calendar.

    E2E timestamps must match the browser clock that Playwright freezes, so a
    saved run and the calendar agree on which day was completed. Outside E2E the
    real UTC clock is used.
    """
    override = os.environ.get("BAMBOO_E2E_TODAY")
    if override:
        base = datetime.combine(
            date.fromisoformat(override), time(17, 0), tzinfo=timezone.utc
        )
        # Advance from the fixture instant so elapsed time in a run is real.
        return base + timedelta(seconds=monotonic() - _E2E_CLOCK_START)
    return datetime.now(timezone.utc)
