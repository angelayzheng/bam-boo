from django.http import JsonResponse
from django.views.decorators.http import require_GET

from config.container import get_container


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
    use_case = get_container().build_browse_challenges_use_case()
    use_case.controller.execute(
        raw_year=request.GET.get("year", ""),
        raw_month=request.GET.get("month", ""),
        user_id=request.user.id if request.user.is_authenticated else None,
    )
    return JsonResponse(
        use_case.presenter.response_body, status=use_case.presenter.status_code
    )
