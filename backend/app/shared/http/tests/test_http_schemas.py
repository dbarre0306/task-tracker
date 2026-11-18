import pytest
from pydantic import BaseModel, ValidationError

from app.shared.http.schemas import ValidEmail


class _M(BaseModel):
    email: ValidEmail


def test_normalizes() -> None:
    assert _M(email="  Bob@X.COM ").email == "bob@x.com"


@pytest.mark.parametrize("bad", ["abc", "a@b@c", "@x.com", "a@", "ab"])
def test_rejects_malformed(bad: str) -> None:
    with pytest.raises(ValidationError):
        _M(email=bad)
