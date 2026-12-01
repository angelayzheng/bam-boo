from users.domain.avatar import DEFAULT_AVATAR, is_avatar_id


def profile_avatar(user):
    profile = getattr(user, "profile", None)
    avatar = profile.avatar if profile is not None else DEFAULT_AVATAR
    return avatar if is_avatar_id(avatar) else DEFAULT_AVATAR
