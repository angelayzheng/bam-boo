from django.contrib.auth.models import User
from django.test import TestCase


class UserProfileApiTests(TestCase):
    def test_profile_endpoint(self):
        user = User.objects.create_user(username="ada", password="s3cure-pass")
        profile = user.profile
        profile.scores = {"forgot-password-x3": 3}
        profile.total_score = 3
        profile.save()

        response = self.client.get(f"/api/users/{user.id}/profile/")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["username"], "ada")
        self.assertEqual(payload["total_score"], 3)
        self.assertEqual(payload["completed_challenges"], 1)

    def test_profile_endpoint_404(self):
        response = self.client.get("/api/users/9999/profile/")
        self.assertEqual(response.status_code, 404)

    def test_profile_endpoint_hides_private_fields(self):
        user = User.objects.create_user(
            username="ada", email="ada@example.com", password="s3cure-pass"
        )
        payload = self.client.get(f"/api/users/{user.id}/profile/").json()
        self.assertNotIn("email", payload)
        self.assertNotIn("password", payload)
        self.assertNotIn("login_days", payload)

    def test_leaderboard_orders_by_total_score(self):
        low = User.objects.create_user(username="low", password="s3cure-pass")
        high = User.objects.create_user(username="high", password="s3cure-pass")
        low.profile.scores = {"challenge-one": 1}
        low.profile.total_score = 1
        low.profile.save()
        high.profile.scores = {"challenge-one": 3}
        high.profile.total_score = 3
        high.profile.save()

        payload = self.client.get("/api/users/leaderboard/").json()
        self.assertEqual(payload["leaderboard"][0]["username"], "high")
        self.assertEqual(payload["leaderboard"][1]["username"], "low")

    def test_leaderboard_limits_to_ten_and_orders_by_score(self):
        for index in range(12):
            user = User.objects.create_user(
                username=f"player{index}", password="s3cure-pass"
            )
            user.profile.scores = {f"challenge-{index}": 1}
            user.profile.total_score = index
            user.profile.save()

        payload = self.client.get("/api/users/leaderboard/").json()["leaderboard"]

        self.assertEqual(len(payload), 10)
        self.assertEqual(
            [row["total_score"] for row in payload],
            list(range(11, 1, -1)),
        )
        self.assertTrue(all("email" not in row for row in payload))
