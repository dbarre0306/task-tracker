from dataclasses import dataclass

from app.shared.domain.errors import DomainValidationError


@dataclass(frozen=True)
class Email:
    value: str

    @classmethod
    def parse(cls, raw: str) -> "Email":
        value = raw.strip().lower()
        local, sep, domain = value.partition("@")
        if not sep or not local or not domain or "@" in domain:
            raise DomainValidationError("invalid_email", "Email address is not valid.")
        return cls(value)
