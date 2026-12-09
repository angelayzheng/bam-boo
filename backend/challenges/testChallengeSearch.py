from unittest import TestCase

from challenges.domain.challengeSearch import name_match_score


class ChallengeNameMatchingTests(TestCase):
    def test_matching_and_non_matching_queries(self):
        for name, query, expected in (
            ("Forgot Password x3", "pass", True),
            ("Forgot Password x3", "WORD", True),
            ("Forgot Password x3", "forgot password", True),
            ("Forgot Password x3", "password forgot", True),
            ("Forgot Password x3", "password, forgot", True),
            ("Forgot Password x3", "passwrd", True),
            ("Forgot Password x3", "forgotpassword", True),
            ("Forgot Password x3", "a password", True),
            ("Working Together", "work", True),
            ("Card Payment", "card payment", True),
            ("Forgot Password x3", "outage", False),
            ("Forgot Password x3", "password emergency", False),
            ("Forgot Password x3", "zzzzzz", False),
            ("Forgot Password x3", "password foo", False),
            ("Morning Greeting", "in a", False),
            ("Fork", "work", False),
            ("Hard Payment", "card payment", False),
        ):
            with self.subTest(name=name, query=query):
                score = name_match_score(name, query)
                self.assertEqual(score is not None, expected)
