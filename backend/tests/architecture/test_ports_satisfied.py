"""Type-level check (run by mypy): each module's unit of work must satisfy its slices' ports.

Add one line per slice as slices are created.
"""

from typing import cast

from app.modules.audit.features.record_entry.ports import RecordEntryUoW
from app.modules.audit.persistence.unit_of_work import AuditSqlUnitOfWork
from app.modules.auth.features.create_password_credential.ports import (
    CreatePasswordCredentialUoW,
)
from app.modules.auth.features.login.ports import LoginUoW
from app.modules.auth.features.logout.ports import LogoutUoW
from app.modules.auth.features.refresh.ports import RefreshUoW
from app.modules.auth.persistence.unit_of_work import AuthSqlUnitOfWork
from app.modules.health.features.readiness.ports import ReadinessUoW
from app.modules.health.persistence.unit_of_work import HealthSqlUnitOfWork
from app.modules.registration.features.register.ports import RegisterUoW
from app.modules.registration.persistence.unit_of_work import RegistrationSqlUnitOfWork
from app.modules.users.features.create_user.ports import CreateUserUoW
from app.modules.users.features.get_user.ports import GetUserUoW
from app.modules.users.features.get_user_by_email.ports import GetUserByEmailUoW
from app.modules.users.features.me.ports import MeUoW
from app.modules.users.persistence.unit_of_work import UsersSqlUnitOfWork


def test_ports_are_satisfied() -> None:
    _readiness: ReadinessUoW = cast(HealthSqlUnitOfWork, None)  # noqa: F841
    _register: RegisterUoW = cast(RegistrationSqlUnitOfWork, None)  # noqa: F841
    _login: LoginUoW = cast(AuthSqlUnitOfWork, None)  # noqa: F841
    _refresh: RefreshUoW = cast(AuthSqlUnitOfWork, None)  # noqa: F841
    _logout: LogoutUoW = cast(AuthSqlUnitOfWork, None)  # noqa: F841
    _me: MeUoW = cast(UsersSqlUnitOfWork, None)  # noqa: F841
    _record_entry: RecordEntryUoW = cast(AuditSqlUnitOfWork, None)  # noqa: F841
    _create_credential: CreatePasswordCredentialUoW = cast(AuthSqlUnitOfWork, None)  # noqa: F841
    _get_user: GetUserUoW = cast(UsersSqlUnitOfWork, None)  # noqa: F841
    _get_user_by_email: GetUserByEmailUoW = cast(UsersSqlUnitOfWork, None)  # noqa: F841
    _create_user: CreateUserUoW = cast(UsersSqlUnitOfWork, None)  # noqa: F841
