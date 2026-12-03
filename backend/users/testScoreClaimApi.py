import json
from datetime import datetime, timezone

from django.contrib.auth.models import User
from django.test import Client, TestCase

from play.models import ChallengeRun
from testsupport.challenges import make_challenge


class ScoreClaimApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="ada", password="Score!Maple7River"
        )
        self.other = User.objects.create_user(
            username="grace", password="Other!Maple7River"
        )
        self.challenge = make_challenge(tone="calm", required_action="reset password")
        self.url = f"/api/users/me/scores/{self.challenge.slug}/"
        self.client = Client(enforce_csrf_checks=True)
        self.token = self.client.get("/api/users/auth/csrf/").json()["csrfToken"]

    def completed_run(self, **overrides):
        values = {
            "challenge": self.challenge,
            "user": None,
            "stage": "completed",
            "current_node": "q1",
            "score": 3,
            "completed_at": datetime(2026, 11, 19, 12, tzinfo=timezone.utc),
        }
        values.update(overrides)
        return ChallengeRun.objects.create(**values)

    def post(self, payload, *, token=None, path=None):
        return self.client.post(
            path or self.url,
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=self.token if token is None else token,
        )

    def test_claim_requires_authentication(self):
        response = self.post({"attempt_id": str(self.completed_run().pk)})

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {"detail": "Authentication required."})

    def test_claim_requires_csrf(self):
        self.client.force_login(self.user)
        response = self.client.post(
            self.url,
            data=json.dumps({"attempt_id": str(self.completed_run().pk)}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)

    def test_claim_rejects_invalid_uuid_and_malformed_body(self):
        self.client.force_login(self.user)

        invalid = self.post({"attempt_id": "not-a-uuid"})
        malformed = self.client.post(
            self.url,
            data="{",
            content_type="application/json",
            HTTP_X_CSRFTOKEN=self.token,
        )

        self.assertEqual(invalid.status_code, 400)
        self.assertEqual(invalid.json(), {"detail": "attempt_id must be a valid UUID."})
        self.assertEqual(malformed.status_code, 400)

    def test_claim_rejects_another_users_run(self):
        self.client.force_login(self.user)
        run = self.completed_run(user=self.other)

        response = self.post({"attempt_id": str(run.pk)})

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json(),
            {"detail": "This completed attempt belongs to another account."},
        )
        self.assertEqual(ChallengeRun.objects.get(pk=run.pk).user, self.other)

    def test_claim_rejects_a_challenge_slug_mismatch(self):
        self.client.force_login(self.user)
        other = make_challenge(
            name="Other Challenge",
            slug="other-challenge",
            challenge_date="2026-10-16",
        )
        run = self.completed_run()
        response = self.post(
            {"attempt_id": str(run.pk)},
            path=f"/api/users/me/scores/{other.slug}/",
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "Completed attempt not found."})
        self.assertIsNone(ChallengeRun.objects.get(pk=run.pk).user)
