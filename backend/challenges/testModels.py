from django.core.exceptions import ValidationError
from django.test import TestCase

from testsupport.challenges import VALID_TREE, make_challenge

from .models import Challenge, validate_conversation_tree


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
