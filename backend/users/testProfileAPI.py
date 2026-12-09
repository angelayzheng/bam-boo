import json
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.test import Client, TestCase

from users.models import ChallengeAttempt, UserProfile
from testsupport.challenges import make_challenge

from datetime import datetime, timezone


class UserByUsernameApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="ada")
        self.other = User.objects.create_user(username="grace")
        self.url = "/api/users/ada/"

    def test_get_returns_profile_schema(self):
        team = Group.objects.create(name="Alpha team")
        self.user.first_name = "Ada"
        self.user.last_name = "Lovelace"
        self.user.email = "ada@example.com"
        self.user.save()
        profile = self.user.profile
        profile.group = team
        profile.scores = {"sample-challenge": 2}
        profile.total_score = 2
        profile.save()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "slug": "ada",
                "challenge_scores": {"sample-challenge": 2},
                "total_score": 2.0,
                "name": "Ada Lovelace",
                "team": "alpha-team",
                "avatar": "summer",
                "challenge_days": [],
                "challenge_day_counts": {},
            },
        )

    def test_get_unknown_username_returns_404(self):
        self.assertEqual(self.client.get("/api/users/missing/").status_code, 404)

    def test_get_accepts_username_containing_at_sign(self):
        user = User.objects.create_user(username="ada@example.com")

        response = self.client.get("/api/users/ada%40example.com/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["slug"], user.username)
        self.assertEqual(response.json()["challenge_day_counts"], {})

    def test_missing_profiles_keep_django_404_responses(self):
        for url in ("/api/users/missing/", "/api/users/999999/profile/"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 404)
            self.assertTrue(response["Content-Type"].startswith("text/html"))

    def test_update_rolls_back_account_changes_when_profile_save_fails(self):
        self.client.force_login(self.user)
        with patch.object(
            UserProfile, "save", side_effect=RuntimeError("write failed")
        ):
            with self.assertRaisesMessage(RuntimeError, "write failed"):
                self.client.post(
                    self.url,
                    data={
                        "name": "Ada Lovelace",
                        "avatar": "spring",
                    },
                    content_type="application/json",
                )
        self.user.refresh_from_db()
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.first_name, "")
        self.assertEqual(self.user.email, "")
        self.assertEqual(self.user.profile.avatar, "summer")

    def test_partial_updates_clear_team_and_email_without_changing_progress(self):
        team = Group.objects.create(name="Alpha team")
        profile = self.user.profile
        profile.group = team
        profile.scores = {"sample": 2}
        profile.total_score = 2
        profile.save()
        self.user.email = "ada@example.com"
        self.user.save()
        self.client.force_login(self.user)
        response = self.client.post(
            self.url, data={"avatar": "spring"}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["team"], "alpha-team")
        response = self.client.post(
            self.url, data={"team": "", "email": ""}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["team"], "")
        self.assertNotIn("email", response.json())
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "")
        self.assertEqual(response.json()["challenge_scores"], {"sample": 2})
        self.assertEqual(response.json()["total_score"], 2.0)
        profile.refresh_from_db()
        self.assertIsNone(profile.group_id)

    def test_ambiguous_team_and_invalid_changes_do_not_write_account_fields(self):
        Group.objects.create(name="Alpha team")
        Group.objects.create(name="Alpha-team")
        self.client.force_login(self.user)
        for changes in (
            {"team": "alpha-team"},
            {"email": "invalid"},
        ):
            response = self.client.post(
                self.url,
                data={"name": "Changed", **changes},
                content_type="application/json",
            )
            self.assertEqual(response.status_code, 400)
            self.user.refresh_from_db()
            self.assertEqual(self.user.first_name, "")

    def test_valid_updates_require_authentication_and_ownership(self):
        def post(url):
            return self.client.post(
                url, data={"avatar": "spring"}, content_type="application/json"
            )

        self.assertEqual(post("/api/users/missing/").status_code, 401)
        self.client.force_login(self.other)
        self.assertEqual(post("/api/users/missing/").status_code, 404)
        self.assertEqual(post(self.url).status_code, 403)
        self.client.force_login(self.user)
        self.assertEqual(post(self.url).status_code, 200)

    def test_post_requires_authentication_owner_and_csrf(self):
        anonymous = Client(enforce_csrf_checks=True)
        token = anonymous.get("/api/users/auth/csrf/").json()["csrfToken"]
        response = anonymous.post(
            self.url,
            data=json.dumps({"avatar": "spring"}),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 401)

        other_client = Client(enforce_csrf_checks=True)
        other_client.force_login(self.other)
        token = other_client.get("/api/users/auth/csrf/").json()["csrfToken"]
        response = other_client.post(
            self.url,
            data=json.dumps({"avatar": "spring"}),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 403)

        owner_client = Client(enforce_csrf_checks=True)
        owner_client.force_login(self.user)
        response = owner_client.post(
            self.url,
            data=json.dumps({"avatar": "spring"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.avatar, "summer")

    def test_owner_can_update_account_details_without_changing_progress(self):
        team = Group.objects.create(name="Alpha team")
        profile = self.user.profile
        profile.scores = {"sample-challenge": 2}
        profile.total_score = 2
        profile.save()
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data={
                "slug": "ada",
                "name": " Ada Lovelace ",
                "team": "alpha-team",
                "avatar": "spring",
                "email": "ada@example.com",
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "slug": "ada",
                "challenge_scores": {"sample-challenge": 2},
                "total_score": 2.0,
                "name": "Ada Lovelace",
                "team": "alpha-team",
                "avatar": "spring",
                "challenge_days": [],
                "challenge_day_counts": {},
            },
        )
        self.user.refresh_from_db()
        profile.refresh_from_db()
        self.assertEqual(self.user.first_name, "Ada Lovelace")
        self.assertEqual(self.user.email, "ada@example.com")
        self.assertEqual(profile.group, team)
        self.assertEqual(profile.scores, {"sample-challenge": 2})
        self.assertEqual(
            self.client.get("/api/users/auth/me/").json()["user"]["email"],
            "ada@example.com",
        )
        self.assertEqual(
            self.client.get("/api/users/auth/me/").json()["user"]["avatar"], "spring"
        )

    def test_post_rejects_invalid_payloads_and_methods(self):
        client = Client()
        client.force_login(self.user)
        cases = (
            ("not-json", "application/json"),
            ("[]", "application/json"),
            ('{"avatar": "unicorn"}', "application/json"),
            ('{"challenge_scores": {"sample-challenge": 4}}', "application/json"),
            (
                '{"challenge_scores": {"sample-challenge": 1}, "total_score": 0}',
                "application/json",
            ),
            ('{"total_score": 100}', "application/json"),
            ('{"avatar": "spring"}', "text/plain"),
        )
        for body, content_type in cases:
            with self.subTest(body=body, content_type=content_type):
                response = client.post(self.url, data=body, content_type=content_type)
                self.assertEqual(response.status_code, 400)

        self.assertEqual(client.put(self.url).status_code, 405)

    def test_public_profile_hides_email_from_anonymous_and_signed_in_readers(self):
        self.user.email = "ada@example.com"
        self.user.save()
        for reader in (None, self.other, self.user):
            client = Client()
            if reader is not None:
                client.force_login(reader)
            response = client.get(self.url)
            self.assertEqual(response.status_code, 200)
            self.assertNotIn("email", response.json())

    def assert_progress_field_is_read_only(self, field, value):
        profile = self.user.profile
        profile.scores = {"sample": 2}
        profile.total_score = 2
        profile.save()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        token = client.get("/api/users/auth/csrf/").json()["csrfToken"]
        response = client.post(
            self.url,
            data={"name": "Changed", field: value},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        profile.refresh_from_db()
        self.assertEqual(self.user.first_name, "")
        self.assertEqual(profile.scores, {"sample": 2})
        self.assertEqual(profile.total_score, 2)
        self.assertFalse(profile.attempts.exists())
        self.assertEqual(
            client.get("/api/users/leaderboard/").json()["leaderboard"][0][
                "total_score"
            ],
            2,
        )

    def test_owner_cannot_write_challenge_scores(self):
        self.assert_progress_field_is_read_only("challenge_scores", {"never-played": 3})

    def test_owner_cannot_write_total_score_even_when_it_matches(self):
        self.assert_progress_field_is_read_only("total_score", 2)

    def test_owner_cannot_write_challenge_days(self):
        self.assert_progress_field_is_read_only("challenge_days", ["2099-01-01"])

    def test_challenge_days_are_distinct_calendar_days_of_completed_attempts(self):
        challenge = make_challenge()
        completions = (
            # 23:30 on Oct 15 in Toronto, which is already Oct 16 in UTC
            (self.user, datetime(2026, 10, 16, 3, 30, tzinfo=timezone.utc)),
            # Another attempt on the same Toronto day, so it appears only once
            (self.user, datetime(2026, 10, 15, 14, 0, tzinfo=timezone.utc)),
            (self.user, datetime(2026, 10, 17, 15, 0, tzinfo=timezone.utc)),
            # Another user's attempt, which must not appear
            (self.other, datetime(2026, 10, 18, 15, 0, tzinfo=timezone.utc)),
        )
        for index, (user, completed_at) in enumerate(completions):
            ChallengeAttempt.objects.create(
                submission_id=f"attempt-{index}",
                profile=user.profile,
                challenge=challenge,
                score=1,
                completed_at=completed_at,
            )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["challenge_days"], ["2026-10-15", "2026-10-17"]
        )
        self.assertEqual(
            response.json()["challenge_day_counts"],
            {"2026-10-15": 2, "2026-10-17": 1},
        )


class UserProfileByIdApiTests(TestCase):
    def test_profile_endpoint_returns_progress_schema(self):
        user = User.objects.create_user(username="ada", password="s3cure-pass")
        profile = user.profile
        profile.scores = {"forgot-password-x3": 3}
        profile.total_score = 3
        profile.save()

        response = self.client.get(f"/api/users/{user.id}/profile/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "user_id": user.id,
                "username": "ada",
                "avatar": "summer",
                "total_score": 3,
                "completed_challenges": 1,
                "scores": {"forgot-password-x3": 3},
            },
        )

    def test_profile_endpoint_hides_private_fields(self):
        user = User.objects.create_user(
            username="ada", email="ada@example.com", password="s3cure-pass"
        )

        payload = self.client.get(f"/api/users/{user.id}/profile/").json()

        self.assertNotIn("email", payload)
        self.assertNotIn("password", payload)


class LeaderboardApiTests(TestCase):
    def test_returns_at_most_ten_profiles_in_score_order(self):
        for score in range(12):
            user = User.objects.create_user(
                username=f"ranked-{score}", password="s3cure-pass"
            )
            user.profile.total_score = score
            user.profile.save()

        response = self.client.get("/api/users/leaderboard/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [entry["total_score"] for entry in response.json()["leaderboard"]],
            list(range(11, 1, -1)),
        )

    def test_uses_user_id_to_break_score_ties(self):
        tied_ids = []
        for index in range(12):
            user = User.objects.create_user(
                id=100 - index,
                username=f"tied-{index}",
                password="s3cure-pass",
            )
            user.profile.total_score = 5
            user.profile.save()
            tied_ids.append(user.id)

        response = self.client.get("/api/users/leaderboard/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [entry["user_id"] for entry in response.json()["leaderboard"]],
            sorted(tied_ids)[:10],
        )
