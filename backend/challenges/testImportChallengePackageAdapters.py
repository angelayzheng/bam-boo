from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, override_settings

from challenges.adapters import package as package_module
from challenges.adapters.importChallengePackage.Controller import (
    ImportChallengePackageController,
)
from challenges.adapters.importChallengePackage.Presenter import (
    ImportChallengePackagePresenter,
)
from challenges.adapters.mediaStore import FileSystemMediaStore
from challenges.adapters.repositories import DjangoChallengeRepository
from challenges.domain.challenge import Challenge
from challenges.domain.challengePackage import ChallengePackageError
from challenges.useCases.importChallengePackage.InputData import PackageLocation
from challenges.useCases.importChallengePackage.OutputData import (
    ImportChallengePackageFailureData,
    ImportChallengePackageFailureReason,
    ImportChallengePackageOutputData,
    ImportChallengePackageResultData,
)


class DjangoChallengeRepositoryTests(SimpleTestCase):
    def test_save_translates_validation_error(self):
        challenge = Challenge(
            name="Greeting",
            slug="greeting",
            challenge_date=date(2026, 10, 15),
            difficulty=1,
            category="social",
            tone="friendly",
            required_action="greet warmly",
        )
        error = ValidationError({"name": ["already exists"]})

        with patch(
            "challenges.adapters.repositories.challenge_models.Challenge.objects.update_or_create",
            side_effect=error,
        ):
            with self.assertRaisesMessage(
                ChallengePackageError, "Could not save challenge"
            ):
                DjangoChallengeRepository().save(challenge)


class FileSystemMediaStoreTests(SimpleTestCase):
    def _prepared(self, slug, name, folder):
        challenge = Challenge(
            name=name,
            slug=slug,
            challenge_date=date(2026, 10, 15),
            difficulty=1,
            category="social",
            tone="friendly",
            required_action="greet warmly",
        )
        source = SimpleNamespace(
            folder=folder,
            slug=slug,
            files=frozenset({"audio/q1.mp3"}),
            turn_count=1,
        )
        return SimpleNamespace(challenge=challenge, source=source)

    def _write_package(self, folder):
        folder.mkdir()
        (folder / f"{folder.name}.json").write_text("{}", encoding="utf-8")
        (folder / "audio").mkdir()
        (folder / "audio" / "q1.mp3").write_bytes(b"audio")

    def test_staging_failure_becomes_package_error(self):
        with TemporaryDirectory() as root:
            item = self._prepared("greeting", "Greeting", Path(root) / "missing")

            with override_settings(MEDIA_ROOT=root):
                with self.assertRaisesMessage(
                    ChallengePackageError, "Could not stage challenge files"
                ):
                    FileSystemMediaStore().install([item], replace=False)

    def test_rollback_removes_installed_source_before_restoring_backup(self):
        with TemporaryDirectory() as root:
            root_path = Path(root)
            media_root = root_path / "media"
            source_root = root_path / "source"
            media_root.mkdir()
            source_root.mkdir()
            published_media = media_root / "challenges" / "first"
            published_source = source_root / "first"
            published_media.mkdir(parents=True)
            published_source.mkdir()
            (published_media / "old.txt").write_text("old media", encoding="utf-8")
            (published_source / "old.txt").write_text("old source", encoding="utf-8")

            first_folder = root_path / "first-package"
            second_folder = root_path / "second-package"
            self._write_package(first_folder)
            self._write_package(second_folder)
            first = self._prepared("first", "First", first_folder)
            second = self._prepared("second", "Second", second_folder)

            original_rename = Path.rename

            def fail_on_second_media(path, target):
                if (
                    path.name == "new"
                    and Path(target).parent == media_root / "challenges"
                    and Path(target).name == "second"
                ):
                    raise OSError("Simulated failure")
                return original_rename(path, target)

            with override_settings(MEDIA_ROOT=media_root):
                with patch.object(package_module, "CHALLENGES_DIR", source_root):
                    with patch.object(
                        Path, "rename", autospec=True, side_effect=fail_on_second_media
                    ):
                        with self.assertRaisesMessage(
                            ChallengePackageError, "Could not save challenge files"
                        ):
                            FileSystemMediaStore().install(
                                [first, second], replace=False
                            )

            self.assertEqual(
                (published_media / "old.txt").read_text(encoding="utf-8"), "old media"
            )
            self.assertEqual(
                (published_source / "old.txt").read_text(encoding="utf-8"),
                "old source",
            )
            self.assertFalse((media_root / "challenges" / "second").exists())
            self.assertFalse((source_root / "second").exists())


class ImportChallengePackageControllerTests(SimpleTestCase):
    def test_controller_creates_input_data_from_paths(self):
        recorded = []

        class Interactor:
            def execute(self, input_data):
                recorded.append(input_data)

        controller = ImportChallengePackageController(Interactor())
        folder = Path("/packages/greeting")

        controller.execute(sources=[folder], replace=True, skip_existing=True)

        self.assertEqual(recorded[0].locations, (PackageLocation(folder=folder),))
        self.assertTrue(recorded[0].replace)
        self.assertTrue(recorded[0].skip_existing)


class ImportChallengePackagePresenterTests(SimpleTestCase):
    def test_success_view_model_formats_messages(self):
        presenter = ImportChallengePackagePresenter()
        result = ImportChallengePackageResultData(
            slug="greeting",
            name="Greeting",
            challenge_date=date(2026, 10, 15),
            turn_count=3,
            replaced=False,
        )

        presenter.prepare_success_view(
            ImportChallengePackageOutputData(results=(result,))
        )

        self.assertTrue(presenter.view_model.success)
        self.assertEqual(
            presenter.view_model.message,
            "Imported Greeting (greeting) for 2026-10-15: 3 turns.",
        )

    def test_failure_view_model_has_no_results(self):
        presenter = ImportChallengePackagePresenter()

        presenter.prepare_fail_view(
            ImportChallengePackageFailureData(
                reason=ImportChallengePackageFailureReason.INVALID_PACKAGE,
                message="Upload a valid .zip archive.",
            )
        )

        self.assertFalse(presenter.view_model.success)
        self.assertEqual(presenter.view_model.message, "Upload a valid .zip archive.")
        self.assertEqual(presenter.view_model.results, ())
