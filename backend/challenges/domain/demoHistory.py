"""Fixed demo history shown on title-only challenge days.

Placeholders have no conversation yet, so nobody can earn a real score on
them. For demos, past placeholder days show a fixed pattern of stars and
misses for every visitor. Nothing is written to user profiles.
"""

from datetime import date

# Stars for day 1, 2, 3, ... of the month, repeating; None shows a miss.
DEMO_PATTERN = (3, 2, None, 3, 1, 3, 2, None, 3, 0)

# Always shown as missed. The last backlog day is missed so a new account's
# streak of 0 matches the calendar.
DEMO_MISSED_DATES = frozenset({date(2026, 12, 1)})


def demo_stars(day: date) -> int | None:
    if day in DEMO_MISSED_DATES:
        return None
    return DEMO_PATTERN[(day.day - 1) % len(DEMO_PATTERN)]
