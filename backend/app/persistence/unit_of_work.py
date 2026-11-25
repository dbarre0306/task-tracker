from collections.abc import Callable

from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.session import SessionDep


class UnitOfWork:
    """Hides the request's session and builds repositories lazily from it.

    A feature subclasses this and exposes the repositories it needs as properties typed with
    the module's repository protocols. Each unit of work caches its own repositories; every one
    built from the same session is the same transaction. There is no commit or rollback here:
    `get_session` owns the transaction, and a caller of a local endpoint passes its own unit of
    work so the callee can `derive` its own on the same session.
    """

    def __init__(self, session: AsyncSession):
        self._session = session
        self._repos: dict[type, object] = {}

    async def flush(self) -> None:
        """Send pending changes to the database inside the open transaction (never commits)."""
        await self._session.flush()

    def repo[R](self, repo_type: type[R]) -> R:
        if repo_type not in self._repos:
            self._repos[repo_type] = repo_type(self._session)  # type: ignore[call-arg]
        return self._repos[repo_type]  # type: ignore[return-value]

    def derive[U: UnitOfWork](self, uow_type: type[U]) -> U:
        """A feature's own unit of work on this one's session, hence in the same transaction."""
        return uow_type(self._session)


def uow_dependency[U: UnitOfWork](uow_type: type[U]) -> Callable[..., U]:
    """FastAPI dependency building `uow_type` on the request's session: `Depends(...)`.

    FastAPI caches it per request, and the session is the request's single `SessionDep`.
    """

    def get_uow(session: SessionDep) -> U:
        return uow_type(session)

    return get_uow
