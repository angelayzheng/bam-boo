from contextlib import contextmanager
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from challenges.adapters.importChallengePackage.Presenter import (
    ImportChallengePackagePresenter,
)
from challenges.adapters.mediaStore import FileSystemMediaStore
from challenges.adapters.packageSource import FileSystemPackageSource
from challenges.adapters.repositories import DjangoChallengeRepository
from challenges.domain.challenge import Challenge
from challenges.domain.challengePackage import (
    AudioValidationError,
    ChallengePackageError,
)
from challenges.useCases.importChallengePackage.InputData import (
    ImportChallengePackageInputData,
    PackageLocation,
)
from challenges.useCases.importChallengePackage.Interactor import (
    ImportChallengePackageInteractor,
)
from challenges.useCases.importChallengePackage.OutputData import (
    ImportChallengePackageFailureReason,
)
from play.adapters.unitOfWork import DjangoUnitOfWork
from testsupport.challenges import MediaTestCase, challenge_manifest, write_package

FIELDS = (
    "name",
    "slug",
    "challenge_date",
    "difficulty",
    "category",
    "tone",
    "required_action",
)


def _loaded_package(slug="greeting", name="Greeting", challenge_date="2026-10-15"):
    manifest = challenge_manifest(slug=slug, name=name, challenge_date=challenge_date)
    return SimpleNamespace(
        folder=Path("/packages") / slug,
        slug=slug,
        metadata={field: manifest[field] for field in FIELDS},
        conversation_tree=manifest["conversation_tree"],
        files=frozenset({"audio/q1.mp3"}),
        turn_count=1,
    )


def _challenge(name, slug):
    return Challenge(
        name=name,
        slug=slug,
        challenge_date=date(2026, 10, 15),
        difficulty=1,
        category="social",
        tone="friendly",
        required_action="greet warmly",
    )


class InMemoryPackageSource:
    def __init__(self, packages=(), error=None):
        self.packages = {package.slug: package for package in packages}
        self.error = error
        self.loaded = []

    def load(self, folder):
        self.loaded.append(folder)
        if self.error is not None:
            raise self.error
        return self.packages[folder.name]


class FakeArchiveExtractor:
    def __init__(self, folder):
        self.folder = folder
        self.calls = []
        self.closed = False

    @contextmanager
    def extract(self, archive):
        self.calls.append(archive)
        yield self.folder
        self.closed = True


class RecordingAudioValidator:
    def __init__(self, error=None):
        self.error = error
        self.calls = []

    def validate(self, folder, relative_path):
        self.calls.append((folder, relative_path))
        if self.error is not None:
            raise self.error


class RecordingMediaStore:
    def __init__(self, fail=False):
        self.fail = fail
        self.installs = []

    def install(self, packages, *, replace):
        self.installs.append((tuple(packages), replace))
        if self.fail:
            raise ChallengePackageError("Could not save challenge files: boom.")


class InMemoryChallengeRepository:
    def __init__(self, challenges=()):
        self.records = {challenge.slug: challenge for challenge in challenges}

    def get_by_slug(self, slug):
        return self.records.get(slug)

    def get_by_name(self, name):
        return next((item for item in self.records.values() if item.name == name), None)

    def save(self, challenge):
        self.records[challenge.slug] = challenge
        return challenge


class InMemoryUnitOfWork:
    def __init__(self, challenges):
        self.challenges = challenges

    @contextmanager
    def atomic(self):
        snapshot = dict(self.challenges.records)
        try:
            yield
        except Exception:
            self.challenges.records = snapshot
            raise


class RecordingOutputBoundary:
    def __init__(self):
        self.success = None
        self.failure = None

    def prepare_success_view(self, output_data):
        self.success = output_data

    def prepare_fail_view(self, failure):
        self.failure = failure


class ImportChallengePackageInteractorTests(SimpleTestCase):
    def build(self, *, packages=None, challenges=None, audio=None, media=None):
        packages = packages or InMemoryPackageSource([_loaded_package()])
        challenges = challenges or InMemoryChallengeRepository()
        audio = audio or RecordingAudioValidator()
        media = media or RecordingMediaStore()
        presenter = RecordingOutputBoundary()
        interactor = ImportChallengePackageInteractor(
            challenges=challenges,
            packages=packages,
            archives=FakeArchiveExtractor(Path("/packages/greeting")),
            audio=audio,
            media=media,
            unit_of_work=InMemoryUnitOfWork(challenges),
            presenter=presenter,
        )
        return interactor, presenter

    def input_data(self, *slugs, skip_existing=False, archive=None):
        locations = (
            (PackageLocation(archive=archive),)
            if archive is not None
            else tuple(
                PackageLocation(folder=Path("/packages") / slug)
                for slug in (slugs or ("greeting",))
            )
        )
        return ImportChallengePackageInputData(
            locations=locations, replace=False, skip_existing=skip_existing
        )

    def test_saves_all_packages_and_installs_media_once(self):
        packages = InMemoryPackageSource(
            [
                _loaded_package("greeting"),
                _loaded_package("farewell", "Farewell", "2026-10-16"),
            ]
        )
        challenges = InMemoryChallengeRepository()
        audio = RecordingAudioValidator()
        media = RecordingMediaStore()
        interactor, presenter = self.build(
            packages=packages, challenges=challenges, audio=audio, media=media
        )

        interactor.execute(self.input_data("greeting", "farewell"))

        self.assertEqual(set(challenges.records), {"greeting", "farewell"})
        self.assertEqual(len(media.installs), 1)
        self.assertEqual(len(media.installs[0][0]), 2)
        self.assertEqual(len(audio.calls), 2)
        self.assertEqual(
            [result.slug for result in presenter.success.results],
            ["greeting", "farewell"],
        )

    def test_existing_challenge_is_skipped_only_when_requested(self):
        existing = _challenge("Greeting", "greeting")
        packages = InMemoryPackageSource(
            [_loaded_package()], error=ChallengePackageError("damaged package")
        )
        audio = RecordingAudioValidator(
            error=AudioValidationError("ffprobe is unavailable")
        )
        media = RecordingMediaStore()
        interactor, presenter = self.build(
            challenges=InMemoryChallengeRepository([existing]),
            packages=packages,
            audio=audio,
            media=media,
        )

        interactor.execute(self.input_data(skip_existing=True))

        self.assertTrue(presenter.success.results[0].skipped)
        self.assertEqual(packages.loaded, [])
        self.assertEqual(audio.calls, [])
        self.assertEqual(media.installs, [])

        interactor, presenter = self.build(
            challenges=InMemoryChallengeRepository([existing]), media=media
        )
        interactor.execute(self.input_data())
        self.assertEqual(
            presenter.failure.reason, ImportChallengePackageFailureReason.ALREADY_EXISTS
        )
        self.assertIn("already exists", presenter.failure.message)
        self.assertFalse(hasattr(presenter.failure, "status_code"))

    def test_pre_save_conflicts_fail_without_saving_or_installing(self):
        existing = _challenge("Greeting", "already-there")
        cases = (
            (
                "existing name",
                InMemoryPackageSource([_loaded_package()]),
                InMemoryChallengeRepository([existing]),
                ("greeting",),
                "already used",
            ),
            (
                "duplicate names",
                InMemoryPackageSource(
                    [
                        _loaded_package("greeting"),
                        _loaded_package("farewell", "Greeting"),
                    ]
                ),
                InMemoryChallengeRepository(),
                ("greeting", "farewell"),
                "duplicate name",
            ),
            (
                "duplicate dates",
                InMemoryPackageSource(
                    [
                        _loaded_package("greeting"),
                        _loaded_package("farewell", "Farewell"),
                    ]
                ),
                InMemoryChallengeRepository(),
                ("greeting", "farewell"),
                "duplicate challenge_date",
            ),
            (
                "invalid package",
                InMemoryPackageSource(
                    error=ChallengePackageError("Invalid challenge package greeting")
                ),
                InMemoryChallengeRepository(),
                ("greeting",),
                "Invalid challenge package greeting",
            ),
        )
        for label, packages, challenges, slugs, message in cases:
            with self.subTest(label):
                before = dict(challenges.records)
                media = RecordingMediaStore()
                interactor, presenter = self.build(
                    packages=packages, challenges=challenges, media=media
                )
                interactor.execute(self.input_data(*slugs))
                self.assertEqual(
                    presenter.failure.reason,
                    ImportChallengePackageFailureReason.INVALID_PACKAGE,
                )
                self.assertIn(message, presenter.failure.message)
                self.assertEqual(challenges.records, before)
                self.assertEqual(media.installs, [])


class FileSystemMediaStoreTests(MediaTestCase):
    def _prepared(self, slug):
        folder = self.source / f"{slug}-package"
        folder.mkdir()
        (folder / f"{folder.name}.json").write_text("{}", encoding="utf-8")
        (folder / "audio").mkdir()
        (folder / "audio" / "q1.mp3").write_bytes(b"audio")
        return SimpleNamespace(
            challenge=_challenge(slug.title(), slug),
            source=SimpleNamespace(
                folder=folder,
                slug=slug,
                files=frozenset({"audio/q1.mp3"}),
                turn_count=1,
            ),
        )

    def test_rollback_removes_installed_source_before_restoring_backup(self):
        published_media = self.media / "challenges" / "first"
        published_source = self.source / "first"
        published_media.mkdir(parents=True)
        published_source.mkdir()
        (published_media / "old.txt").write_text("old media", encoding="utf-8")
        (published_source / "old.txt").write_text("old source", encoding="utf-8")
        first = self._prepared("first")
        second = self._prepared("second")
        original_rename = Path.rename

        def fail_on_second_media(path, target):
            if (
                path.name == "new"
                and Path(target).parent == self.media / "challenges"
                and Path(target).name == "second"
            ):
                raise OSError("Simulated failure")
            return original_rename(path, target)

        with patch.object(
            Path, "rename", autospec=True, side_effect=fail_on_second_media
        ):
            with self.assertRaisesMessage(
                ChallengePackageError, "Could not save challenge files"
            ):
                FileSystemMediaStore().install([first, second], replace=False)

        self.assertEqual(
            (published_media / "old.txt").read_text(encoding="utf-8"), "old media"
        )
        self.assertEqual(
            (published_source / "old.txt").read_text(encoding="utf-8"), "old source"
        )
        self.assertFalse((self.media / "challenges" / "second").exists())
        self.assertFalse((self.source / "second").exists())


class DjangoImportRollbackTests(MediaTestCase):
    def test_media_failure_rolls_back_database_and_files(self):
        folder = write_package(self.source, challenge_manifest())
        presenter = ImportChallengePackagePresenter()
        repository = DjangoChallengeRepository()
        interactor = ImportChallengePackageInteractor(
            challenges=repository,
            packages=FileSystemPackageSource(),
            archives=FakeArchiveExtractor(folder),
            audio=RecordingAudioValidator(),
            media=RecordingMediaStore(fail=True),
            unit_of_work=DjangoUnitOfWork(),
            presenter=presenter,
        )

        interactor.execute(
            ImportChallengePackageInputData(
                locations=(PackageLocation(folder=folder),),
                replace=False,
                skip_existing=False,
            )
        )

        self.assertEqual(repository.list(), [])
        self.assertFalse(presenter.view_model.success)
        self.assertIn("Could not save challenge files", presenter.view_model.message)
        self.assertEqual(list(self.media.rglob("*")), [])
