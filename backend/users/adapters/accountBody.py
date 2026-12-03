def account_body(*, user_id: int, username: str, email: str, avatar: str) -> dict:
    return {
        "id": user_id,
        "username": username,
        "email": email,
        "avatar": avatar,
    }
