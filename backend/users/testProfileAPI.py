import json
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.test import Client, TestCase

from users.models import UserProfile


class ProfileApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="ada")
        self.other = User.objects.create_user(username="grace")
        self.url = "/api/users/ada/"

    def post(self, payload, *, url=None, client=None):
        return (client or self.client).post(
            url or self.url, json.dumps(payload), content_type="application/json"
        )

    def csrf_client(self, user=None):
        client = Client(enforce_csrf_checks=True)
        if user is not None:
            client.force_login(user)
        return client

    def csrf_post(self, client, payload):
        token = client.get("/api/users/auth/csrf/").json()["csrfToken"]
        return client.post(
            self.url,
            json.dumps(payload),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )

    def test_reads_both_schemas_and_hides_private_fields(self):
        team = Group.objects.create(name="Alpha team")
        self.user.first_name, self.user.last_name = "Ada", "Lovelace"
        self.user.email = "ada@example.com"
        self.user.save()
        profile = self.user.profile
        profile.group, profile.scores, profile.total_score = (
            team,
            {"sample-challenge": 2},
            2,
        )
        profile.login_days = ["2026-10-12", "2026-10-10"]
        profile.save()

        body = self.client.get(self.url).json()
        self.assertEqual(
            (body["slug"], body["total_score"], body["name"], body["team"]),
            ("ada", 2.0, "Ada Lovelace", "alpha-team"),
        )
        self.assertEqual(
            (body["challenge_scores"], body["login_days"], body["avatar"]),
            ({"sample-challenge": 2}, ["2026-10-10", "2026-10-12"], "summer"),
        )
        self.assertEqual(body["challenge_days"], [])
        payload = self.client.get(f"/api/users/{self.user.pk}/profile/").json()
        self.assertEqual(
            (
                payload["user_id"],
                payload["username"],
                payload["total_score"],
                payload["completed_challenges"],
            ),
            (self.user.pk, "ada", 2, 1),
        )
        self.assertEqual(payload["scores"], {"sample-challenge": 2})
        for reader in (None, self.other, self.user):
            client = Client()
            if reader is not None:
                client.force_login(reader)
            for url in (self.url, f"/api/users/{self.user.pk}/profile/"):
                self.assertFalse({"email", "password"} & set(client.get(url).json()))
        rows = self.client.get("/api/users/leaderboard/").json()["leaderboard"]
        self.assertEqual(
            rows,
            [
                {
                    "user_id": self.user.id,
                    "username": "ada",
                    "avatar": self.user.profile.avatar,
                    "total_score": 2,
                },
                {
                    "user_id": self.other.id,
                    "username": "grace",
                    "avatar": self.other.profile.avatar,
                    "total_score": 0,
                },
            ],
        )
        for url in ("/api/users/missing/", "/api/users/999999/profile/"):
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_leaderboard_returns_at_most_ten_profiles(self):
        for score in range(12):
            user = User.objects.create_user(
                username=f"ranked-{score}", password="s3cure-pass"
            )
            user.profile.scores = {f"challenge-{index}": 1 for index in range(score)}
            user.profile.total_score = score
            user.profile.save()

        payload = self.client.get("/api/users/leaderboard/").json()

        self.assertEqual(len(payload["leaderboard"]), 10)
        self.assertEqual(
            [entry["total_score"] for entry in payload["leaderboard"]],
            list(range(11, 1, -1)),
        )

    def test_update_rolls_back_account_changes_when_profile_save_fails(self):
        self.client.force_login(self.user)
        with patch.object(
            UserProfile, "save", side_effect=RuntimeError("write failed")
        ):
            with self.assertRaisesMessage(RuntimeError, "write failed"):
                self.post({"name": "Ada Lovelace", "avatar": "spring"})
        self.user.refresh_from_db()
        self.user.profile.refresh_from_db()
        self.assertEqual(
            (self.user.first_name, self.user.email, self.user.profile.avatar),
            ("", "", "summer"),
        )

    def test_owner_updates_and_clears_optional_fields_without_touching_progress(self):
        team = Group.objects.create(name="Alpha team")
        profile = self.user.profile
        profile.group, profile.scores, profile.total_score = team, {"sample": 2}, 2
        profile.login_days = ["2026-10-10"]
        profile.save()
        self.user.email = "ada@example.com"
        self.user.save()
        self.client.force_login(self.user)

        response = self.post(
            {
                "slug": "ada",
                "name": " Ada Lovelace ",
                "team": "alpha-team",
                "avatar": "spring",
                "email": "ada@example.com",
            }
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(
            (
                body["name"],
                body["team"],
                body["avatar"],
                body["challenge_scores"],
                body["total_score"],
                body["login_days"],
                body["challenge_days"],
            ),
            (
                "Ada Lovelace",
                "alpha-team",
                "spring",
                {"sample": 2},
                2.0,
                ["2026-10-10"],
                [],
            ),
        )
        self.user.refresh_from_db()
        profile.refresh_from_db()
        self.assertEqual(
            (self.user.first_name, self.user.email, profile.group, profile.scores),
            ("Ada Lovelace", "ada@example.com", team, {"sample": 2}),
        )

        self.assertEqual(self.post({"avatar": "spring"}).status_code, 200)
        cleared = self.post({"team": "", "email": ""})
        self.assertEqual(cleared.status_code, 200)
        self.assertEqual(
            (cleared.json()["team"], cleared.json()["challenge_scores"]),
            ("", {"sample": 2}),
        )
        self.assertNotIn("email", cleared.json())
        self.user.refresh_from_db()
        profile.refresh_from_db()
        self.assertEqual(
            (self.user.email, profile.group_id, profile.login_days),
            ("", None, ["2026-10-10"]),
        )
        me = self.client.get("/api/users/auth/me/").json()["user"]
        self.assertEqual((me["email"], me["avatar"]), ("", "spring"))

    def test_ambiguous_team_and_invalid_changes_do_not_write_account_fields(self):
        Group.objects.create(name="Alpha team")
        Group.objects.create(name="Alpha-team")
        self.client.force_login(self.user)
        for changes in ({"team": "alpha-team"}, {"email": "invalid"}):
            with self.subTest(changes=changes):
                response = self.post({"name": "Changed", **changes})
                self.assertEqual(response.status_code, 400)
                self.user.refresh_from_db()
                self.assertEqual(self.user.first_name, "")

    def test_updates_require_authentication_ownership_and_csrf(self):
        self.assertEqual(
            self.post({"avatar": "spring"}, url="/api/users/missing/").status_code, 401
        )
        self.client.force_login(self.other)
        self.assertEqual(
            self.post({"avatar": "spring"}, url="/api/users/missing/").status_code, 404
        )
        self.assertEqual(self.post({"avatar": "spring"}).status_code, 403)
        for user, expected in ((None, 401), (self.other, 403)):
            client = self.csrf_client(user)
            self.assertEqual(
                self.csrf_post(client, {"avatar": "spring"}).status_code, expected
            )
        owner = self.csrf_client(self.user)
        self.assertEqual(self.post({"avatar": "spring"}, client=owner).status_code, 403)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.avatar, "summer")
        self.assertEqual(self.csrf_post(owner, {"avatar": "spring"}).status_code, 200)

    def test_post_rejects_invalid_payloads_and_methods(self):
        client = Client()
        client.force_login(self.user)
        for body, content_type in (
            ("not-json", "application/json"),
            ("[]", "application/json"),
            ('{"avatar": "unicorn"}', "application/json"),
            ('{"challenge_scores": {"sample-challenge": 4}}', "application/json"),
            ('{"total_score": 100}', "application/json"),
            ('{"avatar": "spring"}', "text/plain"),
        ):
            with self.subTest(body=body, content_type=content_type):
                response = client.post(self.url, data=body, content_type=content_type)
                self.assertEqual(response.status_code, 400)
        self.assertEqual(client.put(self.url).status_code, 405)

    def test_progress_fields_are_read_only(self):
        profile = self.user.profile
        profile.scores, profile.total_score = {"sample": 2}, 2
        profile.login_days = ["2026-10-10"]
        profile.save()
        client = self.csrf_client(self.user)
        for field, value in (
            ("challenge_scores", {"never-played": 3}),
            ("total_score", 2),
            ("login_days", ["2099-01-01"]),
        ):
            with self.subTest(field=field):
                response = self.csrf_post(client, {"name": "Changed", field: value})
                self.assertEqual(response.status_code, 400)
                self.user.refresh_from_db()
                profile.refresh_from_db()
                self.assertEqual(
                    (self.user.first_name, profile.scores, profile.total_score),
                    ("", {"sample": 2}, 2),
                )
                self.assertEqual(profile.login_days, ["2026-10-10"])
                self.assertFalse(profile.attempts.exists())
