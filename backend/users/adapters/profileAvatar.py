from users.domain.avatar import DEFAULT_AVATAR


def profile_avatar(user):
    profile = getattr(user, "profile", None)
    return profile.avatar if profile is not None else DEFAULT_AVATAR
