from collections.abc import Callable
from dataclasses import dataclass, field

from django.conf import settings

from config.clock import AnchoredClock

from challenges.adapters.browseChallenges.Controller import BrowseChallengesController
from challenges.adapters.browseChallenges.Presenter import BrowseChallengesPresenter
from challenges.adapters.getChallenge.Controller import GetChallengeController
from challenges.adapters.getChallenge.Presenter import GetChallengePresenter
from challenges.adapters.searchChallenges.Controller import SearchChallengesController
from challenges.adapters.searchChallenges.Presenter import SearchChallengesPresenter
from challenges.adapters.importChallengePackage.Controller import (
    ImportChallengePackageController,
)
from challenges.adapters.importChallengePackage.Presenter import (
    ImportChallengePackagePresenter,
)
from challenges.adapters.validateChallenges.Controller import (
    ValidateChallengesController,
)
from challenges.adapters.validateChallenges.Presenter import (
    ValidateChallengesPresenter,
)
from challenges.useCases.ports import (
    AudioValidator,
    ChallengeCalendarRepository,
    ChallengeRepository,
    ChallengeValidationGateway,
    MediaStore,
    PackageArchiveExtractor,
    PackageSource,
)
from challenges.useCases.browseChallenges.Interactor import BrowseChallengesInteractor
from challenges.useCases.getChallenge.Interactor import GetChallengeInteractor
from challenges.useCases.searchChallenges.Interactor import SearchChallengesInteractor
from challenges.useCases.importChallengePackage.Interactor import (
    ImportChallengePackageInteractor,
)
from challenges.useCases.validateChallenges.Interactor import (
    ValidateChallengesInteractor,
)
from play.adapters.audioDuration import FfprobeAudioDuration
from play.adapters.manageChallengeRun.Controller import ChallengeRunController
from play.adapters.manageChallengeRun.Presenter import ChallengeRunPresenter
from play.adapters.recordChallengeAttempt.Controller import (
    RecordChallengeAttemptController,
)
from play.adapters.recordChallengeAttempt.Presenter import (
    RecordChallengeAttemptPresenter,
)
from play.useCases.ports import (
    AttemptRepository,
    RunRepository,
    ToneMatcher,
    UnitOfWork,
)
from play.useCases.manageChallengeRun.Interactor import (
    ManageChallengeRunInteractor,
)
from play.useCases.recordChallengeAttempt.Interactor import (
    RecordChallengeAttemptInteractor,
)
from users.adapters.avatarAssetUrls import DjangoAvatarAssetUrlResolver
from users.adapters.getCurrentUser.Controller import GetCurrentUserController
from users.adapters.getCurrentUser.Presenter import GetCurrentUserPresenter
from users.adapters.getLeaderboard.Controller import GetLeaderboardController
from users.adapters.getLeaderboard.Presenter import GetLeaderboardPresenter
from users.adapters.listAvatars.Controller import ListAvatarsController
from users.adapters.listAvatars.Presenter import ListAvatarsPresenter
from users.adapters.listGroups.Controller import ListGroupsController
from users.adapters.listGroups.Presenter import ListGroupsPresenter
from users.useCases.getCurrentUser.Interactor import GetCurrentUserInteractor
from users.useCases.getLeaderboard.Interactor import GetLeaderboardInteractor
from users.useCases.listAvatars.Interactor import ListAvatarsInteractor
from users.useCases.listGroups.Interactor import ListGroupsInteractor
from tone.useCases.ports import ToneVectorRepository
from users.useCases.ports import (
    AuthenticationGateway,
    CurrentAccountGateway,
    EmailValidator,
    GroupRepository,
    LeaderboardRepository,
    ProfileDetailsRepository,
    ProfileRepository,
    TeamRepository,
)
from users.adapters.viewProfile.Controller import ViewProfileController
from users.adapters.viewProfile.Presenter import ViewProfilePresenter
from users.adapters.updateProfile.Controller import UpdateProfileController
from users.adapters.updateProfile.Presenter import UpdateProfilePresenter
from users.adapters.signUp.Controller import SignUpController
from users.adapters.signUp.Presenter import SignUpPresenter
from users.adapters.logIn.Controller import LogInController
from users.adapters.logIn.Presenter import LogInPresenter
from users.adapters.logOut.Controller import LogOutController
from users.adapters.logOut.Presenter import LogOutPresenter
from users.useCases.viewProfile.Interactor import ViewProfileInteractor
from users.useCases.updateProfile.Interactor import UpdateProfileInteractor
from users.useCases.signUp.Interactor import SignUpInteractor
from users.useCases.logIn.Interactor import LogInInteractor
from users.useCases.logOut.Interactor import LogOutInteractor


@dataclass(frozen=True, slots=True)
class GetCurrentUserUseCase:
    controller: GetCurrentUserController
    presenter: GetCurrentUserPresenter


@dataclass(frozen=True, slots=True)
class GetLeaderboardUseCase:
    controller: GetLeaderboardController
    presenter: GetLeaderboardPresenter


@dataclass(frozen=True, slots=True)
class ListAvatarsUseCase:
    controller: ListAvatarsController
    presenter: ListAvatarsPresenter


@dataclass(frozen=True, slots=True)
class ListGroupsUseCase:
    controller: ListGroupsController
    presenter: ListGroupsPresenter


@dataclass(frozen=True, slots=True)
class SignUpUseCase:
    controller: SignUpController
    presenter: SignUpPresenter


@dataclass(frozen=True, slots=True)
class LogInUseCase:
    controller: LogInController
    presenter: LogInPresenter


@dataclass(frozen=True, slots=True)
class LogOutUseCase:
    controller: LogOutController
    presenter: LogOutPresenter


@dataclass(frozen=True, slots=True)
class BrowseChallengesUseCase:
    controller: BrowseChallengesController
    presenter: BrowseChallengesPresenter


@dataclass(frozen=True, slots=True)
class SearchChallengesUseCase:
    controller: SearchChallengesController
    presenter: SearchChallengesPresenter


@dataclass(frozen=True, slots=True)
class GetChallengeUseCase:
    controller: GetChallengeController
    presenter: GetChallengePresenter


@dataclass(frozen=True, slots=True)
class RecordChallengeAttemptUseCase:
    controller: RecordChallengeAttemptController
    presenter: RecordChallengeAttemptPresenter


@dataclass(frozen=True, slots=True)
class ManageChallengeRunUseCase:
    controller: ChallengeRunController
    presenter: ChallengeRunPresenter


@dataclass(frozen=True, slots=True)
class ViewProfileUseCase:
    controller: ViewProfileController
    presenter: ViewProfilePresenter


@dataclass(frozen=True, slots=True)
class UpdateProfileUseCase:
    controller: UpdateProfileController
    presenter: UpdateProfilePresenter


@dataclass(frozen=True, slots=True)
class ImportChallengePackageUseCase:
    controller: ImportChallengePackageController
    presenter: ImportChallengePackagePresenter


@dataclass(frozen=True, slots=True)
class ValidateChallengesUseCase:
    controller: ValidateChallengesController
    presenter: ValidateChallengesPresenter


@dataclass(frozen=True, slots=True)
class ApplicationContainer:
    challenges: ChallengeRepository
    attempts: AttemptRepository
    runs: RunRepository
    profiles: ProfileRepository
    leaderboard: LeaderboardRepository
    unit_of_work: UnitOfWork
    packages: PackageSource
    archives: PackageArchiveExtractor
    audio: AudioValidator
    media: MediaStore
    validation: ChallengeValidationGateway
    tone_matcher: ToneMatcher | None = None
    tone_vectors: ToneVectorRepository | None = None
    profile_details: ProfileDetailsRepository | None = None
    teams: TeamRepository | None = None
    groups: GroupRepository | None = None
    email_validator: EmailValidator | None = None
    calendar: ChallengeCalendarRepository | None = None
    clock: AnchoredClock = field(default_factory=AnchoredClock)

    def build_get_current_user_use_case(
        self, *, accounts: CurrentAccountGateway, csrf_token: Callable[[], str]
    ) -> GetCurrentUserUseCase:
        presenter = GetCurrentUserPresenter(csrf_token)
        interactor = GetCurrentUserInteractor(accounts=accounts, presenter=presenter)
        return GetCurrentUserUseCase(GetCurrentUserController(interactor), presenter)

    def build_get_leaderboard_use_case(self) -> GetLeaderboardUseCase:
        presenter = GetLeaderboardPresenter()
        interactor = GetLeaderboardInteractor(
            leaderboard=self.leaderboard, presenter=presenter
        )
        return GetLeaderboardUseCase(GetLeaderboardController(interactor), presenter)

    def build_list_avatars_use_case(self) -> ListAvatarsUseCase:
        presenter = ListAvatarsPresenter()
        interactor = ListAvatarsInteractor(
            assets=DjangoAvatarAssetUrlResolver(), presenter=presenter
        )
        return ListAvatarsUseCase(ListAvatarsController(interactor), presenter)

    def build_list_groups_use_case(self) -> ListGroupsUseCase:
        if self.groups is None:
            raise RuntimeError("Group repository is required.")
        presenter = ListGroupsPresenter()
        interactor = ListGroupsInteractor(groups=self.groups, presenter=presenter)
        return ListGroupsUseCase(ListGroupsController(interactor), presenter)

    def build_sign_up_use_case(
        self, *, authentication: AuthenticationGateway, csrf_token: Callable[[], str]
    ) -> SignUpUseCase:
        presenter = SignUpPresenter(csrf_token)
        interactor = SignUpInteractor(
            authentication=authentication, presenter=presenter
        )
        return SignUpUseCase(SignUpController(interactor), presenter)

    def build_log_in_use_case(
        self, *, authentication: AuthenticationGateway, csrf_token: Callable[[], str]
    ) -> LogInUseCase:
        presenter = LogInPresenter(csrf_token)
        interactor = LogInInteractor(authentication=authentication, presenter=presenter)
        return LogInUseCase(LogInController(interactor), presenter)

    def build_log_out_use_case(
        self, *, authentication: AuthenticationGateway
    ) -> LogOutUseCase:
        presenter = LogOutPresenter()
        interactor = LogOutInteractor(
            authentication=authentication, presenter=presenter
        )
        return LogOutUseCase(LogOutController(interactor), presenter)

    def build_search_challenges_use_case(self) -> SearchChallengesUseCase:
        presenter = SearchChallengesPresenter()
        interactor = SearchChallengesInteractor(
            challenges=self.challenges, presenter=presenter
        )
        return SearchChallengesUseCase(
            SearchChallengesController(interactor, presenter), presenter
        )

    def build_browse_challenges_use_case(self) -> BrowseChallengesUseCase:
        if self.calendar is None:
            raise RuntimeError("Challenge calendar repository is required.")
        presenter = BrowseChallengesPresenter()
        interactor = BrowseChallengesInteractor(
            self.calendar, presenter, today=lambda: self.clock.today()
        )
        return BrowseChallengesUseCase(
            BrowseChallengesController(interactor, presenter), presenter
        )

    def build_get_challenge_use_case(self) -> GetChallengeUseCase:
        presenter = GetChallengePresenter()
        interactor = GetChallengeInteractor(
            challenges=self.challenges,
            presenter=presenter,
        )
        return GetChallengeUseCase(
            controller=GetChallengeController(interactor),
            presenter=presenter,
        )

    def build_record_challenge_attempt_use_case(self) -> RecordChallengeAttemptUseCase:
        presenter = RecordChallengeAttemptPresenter()
        interactor = self._build_record_challenge_attempt_interactor(presenter)
        return RecordChallengeAttemptUseCase(
            controller=RecordChallengeAttemptController(interactor),
            presenter=presenter,
        )

    def _build_record_challenge_attempt_interactor(self, presenter):
        return RecordChallengeAttemptInteractor(
            runs=self.runs,
            attempts=self.attempts,
            profiles=self.profiles,
            unit_of_work=self.unit_of_work,
            presenter=presenter,
        )

    def build_manage_challenge_run_use_case(self) -> ManageChallengeRunUseCase:
        presenter = ChallengeRunPresenter()
        attempt_recorder = self._build_record_challenge_attempt_interactor(
            RecordChallengeAttemptPresenter()
        )
        interactor = ManageChallengeRunInteractor(
            challenges=self.challenges,
            runs=self.runs,
            attempt_recorder=attempt_recorder,
            unit_of_work=self.unit_of_work,
            tone_matcher=self.tone_matcher,
            audio_duration=FfprobeAudioDuration(),
            presenter=presenter,
            now=lambda: self.clock.now(),
        )
        return ManageChallengeRunUseCase(
            controller=ChallengeRunController(interactor, presenter),
            presenter=presenter,
        )

    def build_view_profile_use_case(self) -> ViewProfileUseCase:
        if self.profile_details is None:
            raise RuntimeError("Profile details repository is required.")
        presenter = ViewProfilePresenter()
        interactor = ViewProfileInteractor(
            profiles=self.profile_details, presenter=presenter
        )
        return ViewProfileUseCase(ViewProfileController(interactor), presenter)

    def build_update_profile_use_case(self) -> UpdateProfileUseCase:
        if (
            self.profile_details is None
            or self.teams is None
            or self.email_validator is None
        ):
            raise RuntimeError("Profile update dependencies are required.")
        presenter = UpdateProfilePresenter()
        interactor = UpdateProfileInteractor(
            profiles=self.profile_details,
            teams=self.teams,
            email_validator=self.email_validator,
            unit_of_work=self.unit_of_work,
            presenter=presenter,
        )
        return UpdateProfileUseCase(
            UpdateProfileController(interactor, presenter), presenter
        )

    def build_import_challenge_package_use_case(self) -> ImportChallengePackageUseCase:
        presenter = ImportChallengePackagePresenter()
        interactor = ImportChallengePackageInteractor(
            challenges=self.challenges,
            packages=self.packages,
            archives=self.archives,
            audio=self.audio,
            media=self.media,
            unit_of_work=self.unit_of_work,
            presenter=presenter,
        )
        return ImportChallengePackageUseCase(
            controller=ImportChallengePackageController(interactor),
            presenter=presenter,
        )

    def build_validate_challenges_use_case(self) -> ValidateChallengesUseCase:
        presenter = ValidateChallengesPresenter()
        interactor = ValidateChallengesInteractor(
            validation=self.validation,
            presenter=presenter,
        )
        return ValidateChallengesUseCase(
            controller=ValidateChallengesController(interactor),
            presenter=presenter,
        )


def build_container(
    *,
    challenges: ChallengeRepository,
    attempts: AttemptRepository,
    runs: RunRepository,
    profiles: ProfileRepository,
    leaderboard: LeaderboardRepository,
    unit_of_work: UnitOfWork,
    packages: PackageSource,
    archives: PackageArchiveExtractor,
    audio: AudioValidator,
    media: MediaStore,
    validation: ChallengeValidationGateway,
    tone_matcher: ToneMatcher | None = None,
    tone_vectors: ToneVectorRepository | None = None,
    profile_details: ProfileDetailsRepository | None = None,
    teams: TeamRepository | None = None,
    groups: GroupRepository | None = None,
    email_validator: EmailValidator | None = None,
    calendar: ChallengeCalendarRepository | None = None,
    clock: AnchoredClock | None = None,
) -> ApplicationContainer:
    """Collect infrastructure ports at the application composition boundary."""
    return ApplicationContainer(
        challenges=challenges,
        attempts=attempts,
        runs=runs,
        profiles=profiles,
        leaderboard=leaderboard,
        unit_of_work=unit_of_work,
        packages=packages,
        archives=archives,
        audio=audio,
        media=media,
        validation=validation,
        tone_matcher=tone_matcher,
        tone_vectors=tone_vectors,
        profile_details=profile_details,
        teams=teams,
        groups=groups,
        email_validator=email_validator,
        calendar=calendar,
        clock=clock or AnchoredClock(),
    )


_container: ApplicationContainer | None = None


def build_django_container() -> ApplicationContainer:
    from challenges.adapters.archives import ZipPackageArchiveExtractor
    from challenges.adapters.audioValidator import FfprobeAudioValidator
    from challenges.adapters.calendarRepository import (
        DjangoChallengeCalendarRepository,
    )
    from challenges.adapters.challengeValidator import DjangoChallengeValidator
    from challenges.adapters.mediaStore import FileSystemMediaStore
    from challenges.adapters.packageSource import FileSystemPackageSource
    from challenges.adapters.repositories import DjangoChallengeRepository
    from play.adapters.repositories import DjangoAttemptRepository, DjangoRunRepository
    from play.adapters.unitOfWork import DjangoUnitOfWork
    from play.adapters.vectorToneMatcher import VectorToneMatcher
    from tone.adapters.toneVectorRepository import DjangoToneVectorRepository
    from users.adapters.emailValidator import DjangoEmailValidator
    from users.adapters.repositories import (
        DjangoGroupRepository,
        DjangoLeaderboardRepository,
        DjangoProfileDetailsRepository,
        DjangoProfileRepository,
        DjangoTeamRepository,
    )

    tone_vectors = DjangoToneVectorRepository()
    clock = AnchoredClock(getattr(settings, "BAMBOO_E2E_TODAY", None))

    return build_container(
        challenges=DjangoChallengeRepository(today=lambda: clock.today()),
        attempts=DjangoAttemptRepository(),
        runs=DjangoRunRepository(),
        profiles=DjangoProfileRepository(),
        leaderboard=DjangoLeaderboardRepository(),
        unit_of_work=DjangoUnitOfWork(),
        packages=FileSystemPackageSource(),
        archives=ZipPackageArchiveExtractor(),
        audio=FfprobeAudioValidator(),
        media=FileSystemMediaStore(),
        validation=DjangoChallengeValidator(),
        tone_matcher=VectorToneMatcher(tone_vectors),
        tone_vectors=tone_vectors,
        profile_details=DjangoProfileDetailsRepository(),
        teams=DjangoTeamRepository(),
        groups=DjangoGroupRepository(),
        email_validator=DjangoEmailValidator(),
        calendar=DjangoChallengeCalendarRepository(today=lambda: clock.today()),
        clock=clock,
    )


def get_container() -> ApplicationContainer:
    global _container
    if _container is None:
        _container = build_django_container()
    return _container
