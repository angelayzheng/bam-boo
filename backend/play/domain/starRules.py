from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class StarRules:
    timed_star_seconds: float

    def __post_init__(self):
        if (
            isinstance(self.timed_star_seconds, bool)
            or not isinstance(self.timed_star_seconds, (int, float))
            or not isfinite(self.timed_star_seconds)
            or self.timed_star_seconds < 0
        ):
            raise ValueError("Star time limit must be a finite, non-negative number.")

    def tone_is_in_time(self, tone_time_seconds):
        if (
            isinstance(tone_time_seconds, bool)
            or not isinstance(tone_time_seconds, (int, float))
            or not isfinite(tone_time_seconds)
            or tone_time_seconds < 0
        ):
            raise ValueError("Tone time must be a finite, non-negative number.")
        return tone_time_seconds <= self.timed_star_seconds

    @staticmethod
    def score(tone_correct, tone_speed_correct, action_correct):
        outcomes = (tone_correct, tone_speed_correct, action_correct)
        if any(not isinstance(outcome, bool) for outcome in outcomes):
            raise ValueError("Star outcomes must be booleans.")
        return sum(outcomes)
