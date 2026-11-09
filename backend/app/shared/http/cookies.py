from datetime import timedelta

from fastapi import Response

REFRESH_COOKIE_NAME = "refresh_token"
_COOKIE_PATH = "/api"


def set_refresh_cookie(response: Response, raw: str, max_age: timedelta, secure: bool) -> None:
    response.set_cookie(
        REFRESH_COOKIE_NAME,
        raw,
        max_age=int(max_age.total_seconds()),
        path=_COOKIE_PATH,
        httponly=True,
        samesite="strict",
        secure=secure,
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(REFRESH_COOKIE_NAME, path=_COOKIE_PATH, httponly=True, samesite="strict")
