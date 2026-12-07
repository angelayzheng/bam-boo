"""Tests for the browse-challenges interactor and calendar endpoint."""

from datetime import date, datetime, timezone
from unittest import TestCase
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase as DjangoTestCase

from challenges.useCases.browseChallenges.DataAccessInterface import (
    BrowseChallengesDataAccessInterface,
    ChallengeRecord,
)
from challenges.useCases.browseChallenges.InputData import BrowseChallengesInputData
from challenges.useCases.browseChallenges.Interactor import BrowseChallengesInteractor
from challenges.useCases.browseChallenges.OutputBoundary import (
    BrowseChallengesOutputBoundary,
)
from testsupport.challenges import make_challenge

TODAY = date(2026, 10, 15)


def record(record_id, day, slug, playable=True):
    return ChallengeRecord(
        id=record_id,
        name=slug.title(),
        challenge_date=day,
        slug=slug,
        difficulty=1,
        category="work",
        playable=playable,
    )


class FakeDataAccess(BrowseChallengesDataAccessInterface):
    def __init__(self, records=(), scores=None):
        self.records = list(records)
        self.scores = scores or {}
        self.month_calls = 0
        self.score_calls = 0

    def challenges_in_month(self, year, month):
        self.month_calls += 1
        return self.records

    def best_scores(self, user_id, challenge_ids):
        self.score_calls += 1
        return self.scores


class FakePresenter(BrowseChallengesOutputBoundary):
    def __init__(self):
        self.output = None
        self.error = None

    def prepare_success_view(self, output):
        self.output = output

    def prepare_fail_view(self, message):
        self.error = message


class BrowseChallengesInteractorTests(TestCase):
    def run_interactor(self, records=(), scores=None, user_id=1, year=2026, month=10):
        data_access = FakeDataAccess(records, scores)
        presenter = FakePresenter()
        BrowseChallengesInteractor(data_access, presenter, today=lambda: TODAY).execute(
            BrowseChallengesInputData(year=year, month=month, user_id=user_id)
        )
        return data_access, presenter

    def days(self, presenter):
        return {day.date: day for day in presenter.output.days}

    def test_month_lengths_and_status_rules(self):
        for year, month, expected in ((2026, 10, 31), (2028, 2, 29)):
            with self.subTest(year=year, month=month):
                _, presenter = self.run_interactor(year=year, month=month)
                self.assertEqual(len(presenter.output.days), expected)
        for label, records, scores, day, expected in (
            ("none", [], {}, date(2026, 10, 1), ("none", None, None)),
            (
                "completed",
                [record(1, date(2026, 10, 5), "greeting")],
                {1: 3},
                date(2026, 10, 5),
                ("completed", 3, "greeting"),
            ),
            (
                "zero score",
                [record(1, date(2026, 10, 5), "greeting")],
                {1: 0},
                date(2026, 10, 5),
                ("completed", 0, "greeting"),
            ),
            (
                "available",
                [record(1, TODAY, "greeting")],
                {},
                TODAY,
                ("available", None, "greeting"),
            ),
            (
                "upcoming",
                [record(1, date(2026, 10, 20), "greeting")],
                {},
                date(2026, 10, 20),
                ("upcoming", None, "greeting"),
            ),
            (
                "missed",
                [record(1, date(2026, 10, 10), "greeting")],
                {},
                date(2026, 10, 10),
                ("missed", None, "greeting"),
            ),
        ):
            with self.subTest(label):
                _, presenter = self.run_interactor(records, scores=scores)
                item = self.days(presenter)[day]
                self.assertEqual((item.status, item.stars, item.slug), expected)

    def test_placeholders_use_demo_pattern_and_guest_skips_scores(self):
        records = [
            record(1, date(2026, 10, 1), "day-one", playable=False),
            record(3, date(2026, 10, 3), "day-three", playable=False),
            record(5, date(2026, 10, 5), "day-five", playable=False),
            record(20, date(2026, 10, 20), "future", playable=False),
        ]
        data_access, presenter = self.run_interactor(records, user_id=None)
        days = self.days(presenter)
        self.assertEqual(
            [
                (days[date(2026, 10, n)].status, days[date(2026, 10, n)].stars)
                for n in (1, 3, 5)
            ],
            [("completed", 3), ("missed", None), ("completed", 1)],
        )
        self.assertEqual(
            (days[date(2026, 10, 20)].status, days[date(2026, 10, 20)].stars),
            ("upcoming", None),
        )
        self.assertFalse(any(day.playable for day in presenter.output.days))
        self.assertEqual(data_access.score_calls, 0)

    def test_invalid_month_or_year_fails_without_touching_data_access(self):
        for year, month, message in (
            (2026, 13, "Month must be between 1 and 12."),
            (2026, 0, "Month must be between 1 and 12."),
            (0, 10, "Year must be between 1 and 9999."),
            (10000, 10, "Year must be between 1 and 9999."),
        ):
            with self.subTest(year=year, month=month):
                data_access, presenter = self.run_interactor(year=year, month=month)
                self.assertEqual(presenter.error, message)
                self.assertIsNone(presenter.output)
                self.assertEqual(data_access.month_calls, 0)


class CalendarEndpointTests(DjangoTestCase):
    url = "/api/calendar/"

    def setUp(self):
        make_challenge(name="Greeting", slug="greeting", challenge_date="2026-10-05")

    def day(self, response, iso_date):
        return next(d for d in response.json()["days"] if d["date"] == iso_date)

    def month_response(self, today):
        with patch("challenges.domain.calendarClock.datetime") as clock:
            clock.now.return_value = datetime(
                today.year, today.month, today.day, 12, tzinfo=timezone.utc
            )
            return self.client.get(f"{self.url}?year=2026&month=10")

    def test_rejects_missing_non_numeric_and_out_of_range_parameters(self):
        for query in (
            "",
            "?year=2026",
            "?month=10",
            "?year=abc&month=10",
            "?year=2026&month=13",
        ):
            with self.subTest(query=query):
                response = self.client.get(f"{self.url}{query}")
                self.assertEqual(response.status_code, 400)
                self.assertIn("detail", response.json())

    def test_guest_month_placeholder_and_authenticated_scores(self):
        make_challenge(
            name="Placeholder",
            slug="placeholder",
            challenge_date="2026-10-07",
            conversation_tree={},
        )
        response = self.month_response(date(2026, 10, 8))
        placeholder = self.day(response, "2026-10-07")
        self.assertEqual(
            (
                placeholder["status"],
                placeholder["stars"],
                placeholder["slug"],
                placeholder["playable"],
            ),
            ("completed", 2, "placeholder", False),
        )

        response = self.month_response(date(2026, 10, 5))
        today = self.day(response, "2026-10-05")
        self.assertEqual((today["status"], today["stars"]), ("available", None))

        user = User.objects.create_user(username="agent", password="pw")
        user.profile.scores = {"greeting": 2}
        user.profile.total_score = 2
        user.profile.save()
        self.client.force_login(user)
        response = self.client.get(f"{self.url}?year=2026&month=10")
        today = self.day(response, "2026-10-05")
        self.assertEqual((today["status"], today["stars"]), ("completed", 2))
        self.assertEqual(
            self.client.post(f"{self.url}?year=2026&month=10").status_code, 405
        )
