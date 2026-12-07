from datetime import date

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

    def test_challenge_list_and_detail_endpoints(self):
        challenge = make_challenge()
        listing = self.client.get("/api/challenges/")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.json()["challenges"]), 1)
        summary = listing.json()["challenges"][0]
        self.assertEqual(
            set(summary),
            {"name", "slug", "challenge_date", "difficulty", "category"},
        )
        self.assertNotIn("tone", summary)
        self.assertNotContains(listing, challenge.tone)

        detail = self.client.get("/api/challenges/morning-greeting/")
        self.assertEqual(detail.status_code, 200)
        payload = detail.json()
        self.assertEqual(
            set(payload),
            {"name", "slug", "challenge_date", "difficulty", "category"},
        )
        self.assertNotIn("tone", payload)
        self.assertNotIn("required_action", payload)
        self.assertNotIn("conversation_tree", payload)
        self.assertEqual(payload["slug"], "morning-greeting")
        self.assertEqual(payload["name"], "Morning Greeting")
        self.assertEqual(payload["challenge_date"], "2026-10-14")

    def test_challenge_list_hides_metadata_only_placeholders(self):
        make_challenge(conversation_tree={})

        response = self.client.get("/api/challenges/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["challenges"], [])

    def test_challenge_list_category_filter(self):
        make_challenge()
        make_challenge(
            name="Server Outage",
            slug="server-outage",
            category="emergency",
            challenge_date=date(2026, 10, 20),
            difficulty=5,
        )
        filtered = self.client.get("/api/challenges/?category=emergency")
        self.assertEqual(len(filtered.json()["challenges"]), 1)
        self.assertEqual(filtered.json()["challenges"][0]["slug"], "server-outage")

    def test_challenge_list_strict_filters(self):
        make_challenge()
        make_challenge(
            name="Evening Greeting",
            slug="evening-greeting",
            challenge_date="2026-10-15",
            difficulty=3,
            category="family",
        )
        for query, expected in (
            ("date=2026-10-14", ["morning-greeting"]),
            ("date=2026-10-15", ["evening-greeting"]),
            ("difficulty=2", ["morning-greeting"]),
            ("difficulty=3", ["evening-greeting"]),
            ("category=family", ["evening-greeting"]),
            ("date=2026-10-15&difficulty=3&category=family", ["evening-greeting"]),
            ("date=2026-10-15&difficulty=2", []),
        ):
            with self.subTest(query=query):
                response = self.client.get(f"/api/challenges/?{query}")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    [challenge["slug"] for challenge in response.json()["challenges"]],
                    expected,
                )

    def test_challenge_list_fuzzy_name_search_ranks_matches(self):
        make_challenge()
        make_challenge(
            name="Morning Meetup",
            slug="morning-meetup",
            challenge_date="2026-10-15",
            difficulty=3,
        )
        make_challenge(
            name="Evening Greeting",
            slug="evening-greeting",
            challenge_date="2026-10-16",
            category="family",
        )
        response = self.client.get("/api/challenges/?name=morning%20greetng")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["challenges"][0]["slug"], "morning-greeting")

        combined = self.client.get(
            "/api/challenges/?name=morning&date=2026-10-15&difficulty=3&category=social"
        )
        self.assertEqual(
            [challenge["slug"] for challenge in combined.json()["challenges"]],
            ["morning-meetup"],
        )
        excluded = self.client.get(
            "/api/challenges/?name=morning%20meetup&category=family"
        )
        self.assertEqual(excluded.json()["challenges"], [])

    def test_challenge_list_fuzzy_search_orders_best_match_first(self):
        make_challenge(
            name="Password Rest",
            slug="password-rest",
            challenge_date="2026-10-15",
        )
        make_challenge(
            name="Password Reset",
            slug="password-reset",
            challenge_date="2026-10-16",
        )
        response = self.client.get("/api/challenges/?name=password%20reset")
        self.assertEqual(
            [challenge["slug"] for challenge in response.json()["challenges"]],
            ["password-reset", "password-rest"],
        )

    def test_challenge_list_rejects_invalid_filters(self):
        make_challenge()
        for query in (
            "date=not-a-date",
            "difficulty=not-a-number",
            "difficulty=6",
            "category=unknown",
        ):
            with self.subTest(query=query):
                response = self.client.get(f"/api/challenges/?{query}")
                self.assertEqual(response.status_code, 400)
                self.assertIn("detail", response.json())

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
