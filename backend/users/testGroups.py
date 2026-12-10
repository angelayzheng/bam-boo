from django.contrib.auth.models import Group, Permission, User
from django.test import Client, TestCase

from .models import UserProfile


class SignupGroupTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.zeta = Group.objects.create(name="Zeta team")
        cls.alpha = Group.objects.create(name="Alpha team")
        cls.alpha.permissions.add(Permission.objects.first())

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)

    def signup(self, **extra):
        token = self.client.get("/api/users/auth/csrf/").json()["csrfToken"]
        return self.client.post(
            "/api/users/auth/signup/",
            data={"username": "ada", "password": "Group!Maple7River", **extra},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )

    def test_group_choices_are_public_sorted_and_hide_permissions(self):
        response = self.client.get("/api/users/groups/")
        self.assertEqual(response.status_code, 200)
        groups = response.json()["groups"]
        self.assertEqual(
            [(group["id"], group["name"]) for group in groups],
            [(self.alpha.pk, "Alpha team"), (self.zeta.pk, "Zeta team")],
        )
        self.assertTrue(all(set(group) == {"id", "name"} for group in groups))
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_signup_links_profile_without_granting_permissions_or_leaking_group(self):
        response = self.signup(group_id=self.alpha.pk)
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username="ada")
        self.assertEqual(user.profile.group, self.alpha)
        self.assertEqual(
            list(self.alpha.profiles.values_list("user_id", flat=True)), [user.pk]
        )
        self.assertFalse(user.groups.exists())
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(
            set(response.json()["user"]), {"id", "username", "email", "avatar"}
        )
        for payload in (
            self.client.get("/api/users/auth/me/").json()["user"],
            self.client.get(f"/api/users/{user.pk}/profile/").json(),
        ):
            self.assertFalse({"group", "group_id"} & set(payload))

    def test_optional_group_and_empty_choices(self):
        Group.objects.all().delete()
        self.assertEqual(self.client.get("/api/users/groups/").json(), {"groups": []})
        for username, extra in (("ada", {}), ("grace", {"group_id": None})):
            self.assertEqual(self.signup(username=username, **extra).status_code, 201)
            self.assertIsNone(User.objects.get(username=username).profile.group_id)
        self.assertIsNone(
            User.objects.create_user(username="existing").profile.group_id
        )

    def test_invalid_group_does_not_create_an_account(self):
        for group_id in (999999, -1, 0, True, "1", [], {}):
            response = self.signup(group_id=group_id)
            self.assertEqual(response.status_code, 400)
            self.assertIn("group_id", response.json()["errors"])
            self.assertFalse(User.objects.exists())
            self.assertFalse(UserProfile.objects.exists())
