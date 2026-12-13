"""Run with `uv run --directory backend python -m pytest ../tools/webhook-receiver -q`."""

import hashlib
import hmac

from receiver import verify

SECRET = "s3cret"
BODY = '{"id":"d1","event":"task.created","data":{"title":"Café ☕"}}'.encode()


def _signature(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def test_a_correct_signature_verifies() -> None:
    assert verify(SECRET, BODY, _signature(SECRET, BODY))


def test_a_wrong_secret_does_not() -> None:
    assert not verify(SECRET, BODY, _signature("other", BODY))


def test_a_tampered_body_does_not() -> None:
    assert not verify(SECRET, BODY + b" ", _signature(SECRET, BODY))


def test_a_signature_without_the_sha256_prefix_does_not() -> None:
    assert not verify(SECRET, BODY, _signature(SECRET, BODY).removeprefix("sha256="))


def test_a_missing_signature_does_not() -> None:
    assert not verify(SECRET, BODY, "")
