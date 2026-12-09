import json
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.utils import timezone as django_timezone

from play.models import ChallengeRun
from testsupport.challenges import make_challenge
from tone.adapters.toneVectorRepository import encode_vector
from tone.models import ToneVector

from .models import ChallengeAttempt, UserProfile


class ChallengeRunApiTests(TestCase):
    def setUp(self):
        duration = patch(
            "play.adapters.audioDuration.FfprobeAudioDuration.seconds", return_value=10
        )
        self.audio_duration = duration.start()
        self.addCleanup(duration.stop)
        self.client = Client(enforce_csrf_checks=True)
        self.user = User.objects.create_user(
            username="ada", password="Score!Maple7River"
        )
        self.other = User.objects.create_user(
            username="grace", password="Other!Maple7River"
        )
        self.challenge = make_challenge(tone="calm", required_action="reset password")
        ToneVector.objects.create(word="calm", vector=encode_vector([1.0, 0.0]))
        self.refresh_csrf()

    def refresh_csrf(self):
        self.token = self.client.get("/api/users/auth/csrf/").json()["csrfToken"]

    def post_json(self, path, payload, *, token=None):
        return self.client.post(
            path,
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=self.token if token is None else token,
        )

    def start(self):
        response = self.post_json(
            f"/api/challenges/{self.challenge.slug}/attempts/", {}
        )
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def complete(self, run_url):
        self.post_json(f"{run_url}/tone/", {"answer": "calm"})
        self.post_json(f"{run_url}/choices/", {"choice_id": "0"})
        self.post_json(f"{run_url}/continue/", {})
        return self.post_json(f"{run_url}/action/", {"answer": "reset password"})

    def score_url(self, slug=None):
        return f"/api/users/me/scores/{slug or self.challenge.slug}/"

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

    def test_challenge_details_and_started_run_do_not_expose_answers_or_future_nodes(
        self,
    ):
        detail = self.client.get(f"/api/challenges/{self.challenge.slug}/")
        self.assertEqual(detail.status_code, 200)
        run = self.start()
        self.assertEqual((run["stage"], run["opening"]["id"]), ("tone", "q1"))
        self.assertEqual(run["choices"], [])
        for field in ("tone", "required_action", "conversation_tree"):
            self.assertNotIn(field, detail.json())
            self.assertNotIn(field, run)

    def test_tone_retry_ordered_transitions_and_completion(self):
        ToneVector.objects.create(word="angry", vector=encode_vector([-1.0, 0.0]))
        run = self.start()
        run_url = f"/api/attempts/{run['attempt_id']}"
        tone_url = f"{run_url}/tone/"

        wrong = self.post_json(tone_url, {"answer": "angry"})
        self.assertEqual(wrong.status_code, 200, wrong.content)
        payload = wrong.json()
        self.assertEqual((payload["stage"], payload["tone_correct"]), ("tone", False))
        self.assertEqual((payload["conversation"], payload["choices"]), ([], []))
        first_tone_time = payload["tone_time"]

        correct = self.post_json(tone_url, {"answer": "calm"})
        self.assertEqual(correct.status_code, 200, correct.content)
        payload = correct.json()
        self.assertEqual(
            (
                payload["stage"],
                payload["tone_correct"],
                payload["tone_time"],
                [turn["id"] for turn in payload["conversation"]],
                [(choice["id"], choice["choice_id"]) for choice in payload["choices"]],
            ),
            ("conversation", True, first_tone_time, ["q1"], [("r1", "0")]),
        )

        self.assertEqual(
            self.post_json(f"{run_url}/choices/", {"choice_id": "99"}).status_code,
            400,
        )
        chosen = self.post_json(f"{run_url}/choices/", {"choice_id": "0"})
        self.assertEqual(chosen.status_code, 200, chosen.content)
        self.assertEqual(
            [turn["id"] for turn in chosen.json()["conversation"]],
            ["q1", "r1", "q2"],
        )
        self.assertEqual(chosen.json()["choices"], [])

        continued = self.post_json(f"{run_url}/continue/", {})
        self.assertEqual(
            (continued.status_code, continued.json()["stage"]), (200, "action")
        )
        self.assertEqual(self.post_json(f"{run_url}/continue/", {}).status_code, 409)

        completed = self.post_json(f"{run_url}/action/", {"answer": "reset password"})
        self.assertEqual(completed.status_code, 200, completed.content)
        body = completed.json()
        self.assertEqual(
            (body["stage"], body["action_correct"], body["score"]),
            ("completed", True, 3),
        )

    def test_timing_star_uses_opening_duration_through_completion_and_resume(self):
        for duration, elapsed, earned in ((4.5, 5, False), (18.75, 15, True)):
            with self.subTest(duration=duration):
                self.audio_duration.side_effect = None
                self.audio_duration.return_value = duration
                snapshot = self.start()
                run_url = f"/api/attempts/{snapshot['attempt_id']}"
                submitted_at = django_timezone.now()
                ChallengeRun.objects.filter(pk=snapshot["attempt_id"]).update(
                    created_at=submitted_at - timedelta(seconds=elapsed)
                )
                with patch(
                    "play.useCases.manageChallengeRun.Interactor.datetime"
                ) as clock:
                    clock.now.return_value = submitted_at
                    tone = self.post_json(f"{run_url}/tone/", {"answer": "calm"})
                self.assertEqual(tone.status_code, 200, tone.content)
                self.assertIs(tone.json()["tone_speed_correct"], earned)
                stored = ChallengeRun.objects.get(pk=snapshot["attempt_id"])
                self.assertIs(stored.tone_speed_correct, earned)
                # Replacing the clip cannot change completion scoring.
                self.audio_duration.reset_mock()
                self.audio_duration.return_value = 1 if earned else 100
                self.post_json(f"{run_url}/choices/", {"choice_id": "0"})
                self.post_json(f"{run_url}/continue/", {})
                completed = self.post_json(
                    f"{run_url}/action/", {"answer": "reset password"}
                )
                self.assertEqual(completed.status_code, 200, completed.content)
                self.assertEqual(completed.json()["score"], 2 + int(earned))
                # Completed results remain readable when the recording disappears.
                self.audio_duration.side_effect = OSError("Recording deleted")
                resumed = self.client.get(f"{run_url}/")
                self.assertEqual(resumed.status_code, 200, resumed.content)
                self.assertIs(resumed.json()["tone_speed_correct"], earned)
                self.assertEqual(resumed.json()["score"], 2 + int(earned))
                self.audio_duration.assert_not_called()

    def test_attempt_owner_is_enforced_and_run_can_be_resumed(self):
        self.client.force_login(self.user)
        self.refresh_csrf()
        run = self.start()
        run_url = f"/api/attempts/{run['attempt_id']}/"
        self.assertEqual(self.client.get(run_url).status_code, 200)
        self.client.force_login(self.other)
        self.refresh_csrf()
        self.assertEqual(self.client.get(run_url).status_code, 403)
        self.assertEqual(
            self.post_json(f"{run_url}tone/", {"answer": "calm"}).status_code, 403
        )

    def test_completed_run_is_the_only_source_for_profile_scores(self):
        run = self.start()
        completed = self.complete(f"/api/attempts/{run['attempt_id']}")
        self.assertEqual(
            (completed.json()["saved"], completed.json()["user_id"]), (False, None)
        )
        self.client.force_login(self.user)
        self.refresh_csrf()
        response = self.post_json(self.score_url(), {"attempt_id": run["attempt_id"]})
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["scores"], {self.challenge.slug: 3})
        self.assertEqual(ChallengeAttempt.objects.count(), 1)
        self.assertEqual(
            ChallengeRun.objects.get(pk=run["attempt_id"]).user_id, self.user.pk
        )
        repeated = self.post_json(self.score_url(), {"attempt_id": run["attempt_id"]})
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(ChallengeAttempt.objects.count(), 1)
        self.assertEqual(UserProfile.objects.get(user=self.user).total_score, 3)

    def test_authenticated_completion_is_saved_to_the_users_profile(self):
        self.client.force_login(self.user)
        self.refresh_csrf()
        run = self.start()
        completed = self.complete(f"/api/attempts/{run['attempt_id']}")
        self.assertEqual(completed.status_code, 200, completed.content)
        profile = UserProfile.objects.get(user=self.user)
        self.assertEqual(
            profile.scores, {self.challenge.slug: completed.json()["score"]}
        )
        self.assertEqual(profile.total_score, completed.json()["score"])
        self.assertEqual(ChallengeAttempt.objects.count(), 1)
        self.assertEqual(completed.json()["user_id"], self.user.pk)
        self.assertTrue(completed.json()["saved"])
        redundant = self.post_json(self.score_url(), {"attempt_id": run["attempt_id"]})
        self.assertEqual(redundant.status_code, 200)
        self.assertEqual(ChallengeAttempt.objects.count(), 1)

    def test_claim_rejects_incomplete_and_client_calculated_results(self):
        self.client.force_login(self.user)
        self.refresh_csrf()
        run = ChallengeRun.objects.create(
            challenge=self.challenge,
            user=None,
            stage="completed",
            current_node="q1",
            score=3,
            completed_at=None,
        )
        response = self.post_json(self.score_url(), {"attempt_id": str(run.pk)})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), {"detail": "The attempt is not complete."})
        response = self.post_json(
            self.score_url(),
            {
                "attempt_id": "00000000-0000-0000-0000-000000000001",
                "tone_correct": True,
                "tone_time": 0,
                "action_correct": True,
                "score": 999,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(ChallengeAttempt.objects.count(), 0)
        self.assertEqual(UserProfile.objects.get(user=self.user).scores, {})

    def test_tone_submission_requires_a_post_for_a_known_run_and_short_answer(self):
        missing = self.post_json(f"/api/attempts/{uuid4()}/tone/", {"answer": "calm"})
        self.assertEqual(missing.status_code, 404)
        run = self.start()
        run_url = f"/api/attempts/{run['attempt_id']}/tone/"
        self.assertEqual(self.client.get(run_url).status_code, 405)
        unknown = self.post_json(run_url, {"answer": "unlisted"})
        self.assertEqual(unknown.status_code, 422)
        self.assertNotEqual(missing.status_code, unknown.status_code)
        long = self.post_json(run_url, {"answer": "a" * 201})
        self.assertEqual(long.status_code, 400)
        self.assertEqual(
            long.json(), {"detail": "answer must be at most 200 characters."}
        )
        self.assertEqual(ChallengeRun.objects.get(pk=run["attempt_id"]).stage, "tone")

    def test_claim_requires_authentication_and_csrf(self):
        run = self.completed_run()
        response = self.post_json(self.score_url(), {"attempt_id": str(run.pk)})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {"detail": "Authentication required."})
        self.client.force_login(self.user)
        response = self.client.post(
            self.score_url(),
            data=json.dumps({"attempt_id": str(run.pk)}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        invalid = self.post_json(self.score_url(), {"attempt_id": "not-a-uuid"})
        malformed = self.client.post(
            self.score_url(),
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
        response = self.post_json(self.score_url(), {"attempt_id": str(run.pk)})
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
        response = self.post_json(
            self.score_url(other.slug), {"attempt_id": str(run.pk)}
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "Completed attempt not found."})
        self.assertIsNone(ChallengeRun.objects.get(pk=run.pk).user)
