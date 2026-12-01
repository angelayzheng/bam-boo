from urllib.parse import quote

from django.templatetags.static import static

from users.useCases.ports import AvatarAssetUrlResolver


class DjangoAvatarAssetUrlResolver(AvatarAssetUrlResolver):
    def avatar_url(self, avatar_id: str, *, version: str) -> str:
        return self._url(f"users/avatars/{avatar_id}.svg", version)

    def fallback_url(self, *, version: str) -> str:
        return self._url("users/avatars/fallback.svg", version)

    @staticmethod
    def _url(path: str, version: str) -> str:
        url = static(path)
        if not url.startswith("/") and "://" not in url:
            url = f"/{url}"
        separator = "&" if "?" in url else "?"
        return f"{url}{separator}v={quote(version)}"
