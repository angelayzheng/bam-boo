from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import Challenge, validate_conversation_tree
from testsupport.challenges import VALID_TREE, make_challenge


class ConversationTreeValidatorTests(TestCase):
    def test_valid_tree_passes(self):
        validate_conversation_tree(VALID_TREE)

    def test_root_must_be_question(self):
        bad = {**VALID_TREE, "type": "response"}
        with self.assertRaises(ValidationError):
            validate_conversation_tree(bad)

    def test_layers_must_alternate(self):
        bad_child = {**VALID_TREE["children"][0], "type": "question"}
        bad = {**VALID_TREE, "children": [bad_child]}
        with self.assertRaises(ValidationError):
            validate_conversation_tree(bad)

    def test_audio_must_be_mp3(self):
        bad = {**VALID_TREE, "audio_file": "challenges/greeting/q1.wav"}
        with self.assertRaises(ValidationError):
            validate_conversation_tree(bad)

    def test_transcript_must_be_txt(self):
        bad = {**VALID_TREE, "text_file": "challenges/greeting/q1.md"}
        with self.assertRaises(ValidationError):
            validate_conversation_tree(bad)

    def test_absolute_paths_rejected(self):
        bad = {**VALID_TREE, "text_file": "/etc/q1.txt"}
        with self.assertRaises(ValidationError):
            validate_conversation_tree(bad)

    def test_duplicate_node_keys_rejected(self):
        child = {
            "type": "response",
            "node_key": "q1",
            "text_file": "challenges/greeting/r1.txt",
            "audio_file": "challenges/greeting/r1.mp3",
            "children": [],
        }
        bad = {**VALID_TREE, "children": [child]}
        with self.assertRaises(ValidationError):
            validate_conversation_tree(bad)


class ChallengeModelTests(TestCase):
    def test_slug_is_unique_and_stable_when_metadata_changes(self):
        challenge = make_challenge()
        self.assertEqual(challenge.slug, "morning-greeting")
        challenge.name = "Updated Greeting"
        challenge.challenge_date = "2026-10-20"
        challenge.save()
        challenge.refresh_from_db()
        self.assertEqual(challenge.slug, "morning-greeting")
        with self.assertRaises(ValidationError):
            make_challenge(name="Another Greeting", slug=challenge.slug)

    def test_two_challenges_cannot_share_a_date(self):
        first = make_challenge()
        with self.assertRaises(ValidationError):
            make_challenge(
                name="Evening Greeting",
                slug="evening-greeting",
                challenge_date=first.challenge_date,
            )
        self.assertEqual(Challenge.objects.count(), 1)

    def test_difficulty_bounds_enforced(self):
        with self.assertRaises(ValidationError):
            make_challenge(name="Too hard", slug="too-hard", difficulty=6)

    def test_challenge_list_hides_metadata_only_placeholders(self):
        make_challenge(conversation_tree={})

        response = self.client.get("/api/challenges/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["challenges"], [])

    def test_challenge_detail_404(self):
        response = self.client.get("/api/challenges/missing-challenge/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "Challenge not found."})

    def test_challenge_detail_returns_metadata_without_a_playable_tree(self):
        challenge = make_challenge(conversation_tree={})

        response = self.client.get(f"/api/challenges/{challenge.slug}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "name": challenge.name,
                "slug": challenge.slug,
                "challenge_date": "2026-10-14",
                "difficulty": challenge.difficulty,
                "category": challenge.category,
            },
        )

    def test_challenge_detail_only_allows_get(self):
        challenge = make_challenge()
        for method in ("post", "put", "patch", "delete", "head"):
            with self.subTest(method=method):
                response = getattr(self.client, method)(
                    f"/api/challenges/{challenge.slug}/"
                )
                self.assertEqual(response.status_code, 405)
                self.assertEqual(response.headers["Allow"], "GET")

    def test_numeric_challenge_detail_route_is_removed(self):
        challenge = make_challenge()
        response = self.client.get(f"/api/challenges/{challenge.id}/")
        self.assertEqual(response.status_code, 404)
