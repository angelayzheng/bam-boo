from datetime import date

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from challenges.domain.challenge import Challenge as DomainChallenge
from challenges.domain.challengePackage import (
    ChallengePackageError,
    challenge_from_package,
)
from challenges.domain.conversationNode import MAX_TREE_DEPTH, ConversationNode

from .models import Challenge, validate_conversation_tree
from testsupport.challenges import VALID_TREE, make_challenge

TREE = {"type": "question", "text_file": "a.txt", "audio_file": "a.mp3"}
METADATA = {
    "name": "Greeting",
    "slug": "greeting",
    "challenge_date": "2026-10-15",
    "difficulty": 1,
    "category": "social",
    "tone": "friendly",
    "required_action": "greet warmly",
}
DOMAIN_FIELDS = {
    "name": "Greeting",
    "slug": "greeting",
    "challenge_date": date(2026, 10, 15),
    "difficulty": 1,
    "category": "social",
    "tone": "friendly",
    "required_action": "greet warmly",
}


class ConversationTreeValidatorTests(TestCase):
    def test_model_tree_validator_enforces_shape_paths_and_unique_keys(self):
        validate_conversation_tree(VALID_TREE)
        duplicate_key_child = {**VALID_TREE["children"][0], "node_key": "q1"}
        for label, tree in (
            ("root kind", {**VALID_TREE, "type": "response"}),
            (
                "alternating layers",
                {
                    **VALID_TREE,
                    "children": [
                        {**VALID_TREE["children"][0], "type": "question"},
                    ],
                },
            ),
            ("audio suffix", {**VALID_TREE, "audio_file": "q1.wav"}),
            ("transcript suffix", {**VALID_TREE, "text_file": "q1.md"}),
            ("absolute path", {**VALID_TREE, "text_file": "/etc/q1.txt"}),
            ("duplicate keys", {**VALID_TREE, "children": [duplicate_key_child]}),
            ("children type", {**VALID_TREE, "children": {}}),
        ):
            with self.subTest(label), self.assertRaises(ValidationError):
                validate_conversation_tree(tree)


class ChallengeModelTests(TestCase):
    def test_slug_is_stable_and_unique_fields_are_enforced(self):
        challenge = make_challenge()
        challenge.name = "Updated Greeting"
        challenge.challenge_date = "2026-10-20"
        challenge.save()
        challenge.refresh_from_db()
        self.assertEqual(challenge.slug, "morning-greeting")
        for overrides in (
            {"name": "Another Greeting", "slug": challenge.slug},
            {
                "name": "Evening Greeting",
                "slug": "evening-greeting",
                "challenge_date": challenge.challenge_date,
            },
            {"name": "Too hard", "slug": "too-hard", "difficulty": 6},
        ):
            with self.subTest(overrides=overrides), self.assertRaises(ValidationError):
                make_challenge(**overrides)
        self.assertEqual(Challenge.objects.count(), 1)


class ChallengeDomainInvariantTests(SimpleTestCase):
    def test_challenge_rejects_invalid_fields(self):
        for overrides in (
            {"name": ""},
            {"slug": ""},
            {"challenge_date": "2026-10-15"},
            {"difficulty": 0},
            {"difficulty": 6},
            {"difficulty": True},
            {"category": "unknown"},
            {"name": "x" * 121},
            {"tone": ""},
            {"tone": "x" * 65},
            {"required_action": ""},
        ):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                DomainChallenge(**{**DOMAIN_FIELDS, **overrides})

    def test_conversation_tree_rejects_invalid_shapes(self):
        for overrides in (
            {"type": "response"},
            {"text_file": "a.mp3"},
            {"audio_file": "a.txt"},
            {"text_file": "../a.txt"},
            {"text_file": "a\\b.txt"},
            {"node_key": ""},
            {"children": {}},
            {"children": [TREE]},
        ):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                ConversationNode.from_dict({**TREE, **overrides})
        with self.assertRaises(ValueError):
            ConversationNode.from_dict([])

    def test_conversation_tree_rejects_excessive_depth(self):
        tree = dict(TREE)
        node = tree
        for depth in range(1, MAX_TREE_DEPTH + 2):
            kind = "response" if depth % 2 else "question"
            child = {"type": kind, "text_file": "a.txt", "audio_file": "a.mp3"}
            node["children"] = [child]
            node = child

        with self.assertRaisesRegex(ValueError, "max depth"):
            ConversationNode.from_dict(tree)

    def test_package_metadata_bounds_are_rejected(self):
        for overrides in (
            {"difficulty": 0},
            {"difficulty": 6},
            {"difficulty": "invalid"},
            {"category": "unknown"},
            {"challenge_date": "invalid"},
            {"name": ""},
            {"tone": ""},
            {"required_action": ""},
        ):
            with (
                self.subTest(overrides=overrides),
                self.assertRaises(ChallengePackageError),
            ):
                challenge_from_package({**METADATA, **overrides}, TREE)
