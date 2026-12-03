from django.http import JsonResponse
from django.views.decorators.http import require_GET

from config.container import get_container

from challenges.adapters.browseChallengesDataAccess import (
    DjangoBrowseChallengesDataAccess,
)
from challenges.adapters.browseChallengesPresenter import BrowseChallengesPresenter
from challenges.useCases.browseChallenges.InputData import (
    BrowseChallengesInputData,
)
from challenges.useCases.browseChallenges.Interactor import (
    BrowseChallengesInteractor,
)


@require_GET
def challenge_list(request):
    """GET /api/challenges/: search and filter public challenge summaries."""
    use_case = get_container().build_search_challenges_use_case()
    use_case.controller.execute(
        name=request.GET.get("name", ""),
        category=request.GET.get("category", ""),
        raw_date=request.GET.get("date", ""),
        raw_difficulty=request.GET.get("difficulty", ""),
    )
    return JsonResponse(
        use_case.presenter.response_body, status=use_case.presenter.status_code
    )


@require_GET
def challenge_detail(request, slug):
    """GET /api/challenges/<slug>/: return public challenge metadata."""
    use_case = get_container().build_get_challenge_use_case()
    use_case.controller.execute(slug)
    return JsonResponse(
        use_case.presenter.response_body, status=use_case.presenter.status_code
    )


@require_GET
def calendar_view(request):
    """GET /api/calendar/?year=2026&month=10: one month with the user's statuses."""
    try:
        year = int(request.GET["year"])
        month = int(request.GET["month"])
    except KeyError, ValueError:
        return JsonResponse(
            {"detail": "year and month are required integers."}, status=400
        )

    user_id = request.user.id if request.user.is_authenticated else None
    presenter = BrowseChallengesPresenter()
    interactor = BrowseChallengesInteractor(
        DjangoBrowseChallengesDataAccess(), presenter
    )
    interactor.execute(
        BrowseChallengesInputData(year=year, month=month, user_id=user_id)
    )

    if presenter.error is not None:
        return JsonResponse({"detail": presenter.error}, status=400)
    return JsonResponse(presenter.payload)
