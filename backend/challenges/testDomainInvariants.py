from datetime import date

from django.test import SimpleTestCase

from challenges.domain.challenge import Challenge
from challenges.domain.challengePackage import (
    ChallengePackageError,
    challenge_from_package,
)
from challenges.domain.conversationNode import MAX_TREE_DEPTH, ConversationNode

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


class ChallengeDomainInvariantTests(SimpleTestCase):
    def test_challenge_rejects_invalid_fields(self):
        base = {
            "name": "Greeting",
            "slug": "greeting",
            "challenge_date": date(2026, 10, 15),
            "difficulty": 1,
            "category": "social",
            "tone": "friendly",
            "required_action": "greet warmly",
        }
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
                Challenge(**{**base, **overrides})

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
