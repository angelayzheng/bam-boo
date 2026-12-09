"""The bundled demo challenge that always counts as today's challenge.

There are not yet enough challenges to schedule one per day, so
`forgot-password-x3` floats: whatever date is stored for it, the API reports it
on the current calendar day. That keeps the calendar, the home card and the
streak demonstrable on any day. Its stored date only reserves a unique slot.
"""

from datetime import date

from challenges.domain.calendarClock import calendar_today

DEMO_SLUG = "forgot-password-x3"


def effective_challenge_date(slug: str, stored: date, today: date | None = None):
    """The date a challenge is shown on: today for the demo, else its own."""
    if slug != DEMO_SLUG:
        return stored
    return today if today is not None else calendar_today()
