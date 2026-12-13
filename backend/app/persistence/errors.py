"""Translate SQLAlchemy/driver errors into domain exceptions."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError

from app.shared.domain.errors import DomainValidationError, VersionConflict

# constraint name -> (error code, message). Filled in as constraints are introduced.
KNOWN_CONSTRAINTS: dict[str, tuple[str, str]] = {
    "uq_users_email": ("email_taken", "Email already registered."),
    "uq_password_credentials_email": ("email_taken", "Email already registered."),
    "uq_workspaces_slug": ("workspace_taken", "That workspace name is already taken."),
    "uq_organizations_workspace_id_slug": ("slug_taken", "Slug already in use."),
    "uq_memberships_user_id_org_id": ("already_member", "That user is already a member."),
    "uq_projects_org_id_key": ("key_taken", "That project key is already taken."),
    "uq_tags_org_id_lower_name": ("tag_name_taken", "That tag name is already taken."),
}


def translate(exc: Exception) -> Exception:
    """Return the domain exception for a DB error, or the original if unknown."""
    if isinstance(exc, StaleDataError):
        return VersionConflict()
    if isinstance(exc, IntegrityError):
        constraint = getattr(getattr(exc.orig, "__cause__", None), "constraint_name", None)
        if constraint is None:
            constraint = getattr(exc.orig, "constraint_name", None)
        if constraint in KNOWN_CONSTRAINTS:
            code, message = KNOWN_CONSTRAINTS[constraint]
            return DomainValidationError(code, message)
    return exc
