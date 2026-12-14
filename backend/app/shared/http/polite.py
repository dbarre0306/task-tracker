"""Refusing swear words and slurs in the names and titles a request sets."""

from pydantic import AfterValidator
from pydantic_core import PydanticCustomError

from app.shared.domain.offensive_language import contains_offensive_language

OFFENSIVE_LANGUAGE = "This can't contain offensive language."


def check_polite(text: str) -> str:
    """The text, unless it contains offensive language: then a 422 naming the field."""
    if contains_offensive_language(text):
        raise PydanticCustomError("offensive_language", OFFENSIVE_LANGUAGE)
    return text


# Add to a name's or title's `Annotated[...]`, after its `StringConstraints`.
Polite = AfterValidator(check_polite)
