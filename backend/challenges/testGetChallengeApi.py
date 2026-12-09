from django.test import TestCase

from testsupport.challenges import make_challenge


class GetChallengeApiTests(TestCase):
    def test_detail_contract_and_placeholder_listing(self):
        challenge = make_challenge(conversation_tree={})

        self.assertEqual(
            [
                item["slug"]
                for item in self.client.get("/api/challenges/").json()["challenges"]
            ],
            [challenge.slug],
        )
        response = self.client.get(f"/api/challenges/{challenge.slug}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "name": challenge.name,
                "slug": challenge.slug,
                "challenge_date": challenge.challenge_date.isoformat(),
                "difficulty": challenge.difficulty,
                "category": challenge.category,
            },
        )
        missing = self.client.get("/api/challenges/missing-challenge/")
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json(), {"detail": "Challenge not found."})
        response = self.client.post(f"/api/challenges/{challenge.slug}/")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response.headers["Allow"], "GET")
