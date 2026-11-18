import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.shared.domain.errors import AuthError
from app.shared.security import (
    DUMMY_HASH,
    create_access_token,
    decode_access_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
)

SECRET = "s" * 32
NOW = datetime.now(UTC)
USER_ID = uuid.uuid4()


def test_password_round_trip() -> None:
    hashed = hash_password("hunter22")
    assert verify_password("hunter22", hashed)
    assert not verify_password("wrong", hashed)


def test_verify_password_malformed_hash() -> None:
    assert verify_password("x", "garbage") is False
    assert verify_password("x", DUMMY_HASH) is False


def test_access_token_round_trip() -> None:
    token = create_access_token(USER_ID, NOW, SECRET, timedelta(minutes=5))
    assert decode_access_token(token, NOW, SECRET) == USER_ID


def test_expired_token() -> None:
    token = create_access_token(USER_ID, NOW, SECRET, timedelta(seconds=-1))
    with pytest.raises(AuthError) as exc:
        decode_access_token(token, NOW, SECRET)
    assert exc.value.code == "token_expired"


def test_invalid_tokens() -> None:
    token = create_access_token(USER_ID, NOW, SECRET, timedelta(minutes=5))
    for bad, secret in [(token, "o" * 32), ("garbage", SECRET)]:
        with pytest.raises(AuthError) as exc:
            decode_access_token(bad, NOW, secret)
        assert exc.value.code == "invalid_auth"


def test_refresh_tokens() -> None:
    a, b = new_refresh_token(), new_refresh_token()
    assert a != b and len(a) >= 43
    assert hash_refresh_token(a) == hash_refresh_token(a)
    assert hash_refresh_token(a) != a
