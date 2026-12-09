import json

from django.contrib.auth.models import Permission, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from .models import Challenge
from testsupport.challenges import (
    MediaTestCase,
    challenge_manifest,
    make_challenge,
    make_corrupt_zip,
    make_zip,
)


class ChallengeAdminImportTests(MediaTestCase):
    def setUp(self):
        super().setUp()
        self.publisher = User.objects.create_user(
            "publisher", password="password", is_staff=True
        )
        self.publisher.user_permissions.set(
            Permission.objects.filter(
                content_type__app_label="challenges",
                codename__in=(
                    "add_challenge",
                    "change_challenge",
                    "view_challenge",
                ),
            )
        )
        self.client.force_login(self.publisher)
        self.url = reverse("admin:challenges_challenge_import_package")

    def test_import_page_requires_challenge_permissions(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertContains(self.client.get(self.url), "Import challenge package")
        self.assertEqual(
            self.client.get(reverse("admin:challenges_challenge_add")).status_code,
            403,
        )
        viewer = User.objects.create_user("viewer", password="password", is_staff=True)
        self.client.force_login(viewer)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(
            self.client.get(reverse("admin:challenges_challenge_add")).status_code,
            403,
        )

    def test_change_form_keeps_challenge_fields_read_only(self):
        challenge = make_challenge()

        response = self.client.get(
            reverse("admin:challenges_challenge_change", args=[challenge.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'name="name"')
        self.assertNotContains(response, 'name="slug"')
        self.assertNotContains(response, 'name="conversation_tree"')
        self.assertNotContains(response, 'name="challenge_date"')

    def test_valid_upload_imports_challenge(self):
        response = self.client.post(self.url, {"package": make_zip()})
        self.assertRedirects(
            response,
            reverse("admin:challenges_challenge_changelist"),
        )
        self.assertEqual(Challenge.objects.get(slug="greeting").name, "Greeting")
        self.assertTrue(
            (self.media / "challenges" / "greeting" / "greeting.json").is_file()
        )
        self.assertTrue((self.source / "greeting" / "greeting.json").is_file())

    def test_invalid_upload_shows_error_and_changes_nothing(self):
        upload = SimpleUploadedFile(
            "challenge.zip", b"not a zip", content_type="application/zip"
        )

        response = self.client.post(self.url, {"package": upload})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "valid .zip")
        self.assertEqual(Challenge.objects.count(), 0)

    def test_decompression_failure_shows_error_and_changes_nothing(self):
        response = self.client.post(self.url, {"package": make_corrupt_zip()})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Could not extract")
        self.assertEqual(Challenge.objects.count(), 0)

    def test_non_zip_upload_is_rejected(self):
        upload = SimpleUploadedFile(
            "challenge.txt", b"not a zip", content_type="text/plain"
        )

        response = self.client.post(self.url, {"package": upload})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Upload a .zip file.")
        self.assertEqual(Challenge.objects.count(), 0)

    def test_oversized_upload_is_rejected(self):
        with self.settings(CHALLENGE_IMPORT_MAX_ARCHIVE_BYTES=1):
            response = self.client.post(self.url, {"package": make_zip()})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "or smaller.")
        self.assertEqual(Challenge.objects.count(), 0)

    def test_missing_package_is_rejected(self):
        response = self.client.post(self.url, {})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required.")
        self.assertEqual(Challenge.objects.count(), 0)

    def test_empty_conversation_tree_is_displayed(self):
        challenge = make_challenge(conversation_tree={})

        response = self.client.get(
            reverse("admin:challenges_challenge_change", args=[challenge.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No conversation tree.")

    def test_conversation_tree_is_rendered(self):
        challenge = make_challenge()

        response = self.client.get(
            reverse("admin:challenges_challenge_change", args=[challenge.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "node_key")

    def test_existing_slug_requires_replace(self):
        self.client.post(self.url, {"package": make_zip()})
        response = self.client.post(
            self.url,
            {"package": make_zip(challenge_manifest(name="Changed Greeting"))},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")
        self.assertEqual(Challenge.objects.get().name, "Greeting")

        response = self.client.post(
            self.url,
            {
                "package": make_zip(challenge_manifest(name="Changed Greeting")),
                "replace": "on",
            },
        )
        self.assertRedirects(
            response,
            reverse("admin:challenges_challenge_changelist"),
        )
        self.assertEqual(Challenge.objects.get().name, "Changed Greeting")
        source_manifest = json.loads(
            (self.source / "greeting" / "greeting.json").read_text(encoding="utf-8")
        )
        self.assertEqual(source_manifest["name"], "Changed Greeting")
