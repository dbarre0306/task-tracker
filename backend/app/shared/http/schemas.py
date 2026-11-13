import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel

from app.shared.domain.errors import DomainValidationError
from app.shared.domain.values import Email


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str


def _validate_email(raw: str) -> str:
    try:
        return Email.parse(raw).value
    except DomainValidationError as exc:
        raise ValueError(exc.message) from exc


# Stripped, lowercased, structurally valid email; invalid input yields 422 invalid_arguments.
ValidEmail = Annotated[str, AfterValidator(_validate_email)]
