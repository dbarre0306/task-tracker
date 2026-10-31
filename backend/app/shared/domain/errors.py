from typing import Any


class DomainError(Exception):
    """Base class for domain errors. Carries a stable `code`; knows nothing about HTTP."""

    code = "internal_error"
    default_message = "Something went wrong."

    def __init__(self, message: str | None = None, *, details: dict[str, Any] | None = None):
        self.message = message or self.default_message
        self.details = details
        super().__init__(self.message)


class NotFound(DomainError):
    code = "not_found"
    default_message = "Resource not found."

    def __init__(self, what: str = "resource", **kwargs: Any):
        super().__init__(f"{what} not found.".capitalize(), **kwargs)


class PermissionDenied(DomainError):
    code = "permission_denied"
    default_message = "You do not have permission to do that."


class AuthError(DomainError):
    """401 family: `code` is overridden per instance (not_authed, invalid_auth, ...)."""

    code = "invalid_auth"
    default_message = "Authentication failed."

    def __init__(self, code: str | None = None, message: str | None = None):
        if code is not None:
            self.code = code
        super().__init__(message)


class VersionConflict(DomainError):
    code = "version_conflict"
    default_message = "The resource was modified by another request."


class DomainValidationError(DomainError):
    """A business-rule violation that maps to a 409 with a specific code."""

    def __init__(self, code: str, message: str, *, details: dict[str, Any] | None = None):
        self.code = code
        super().__init__(message, details=details)
