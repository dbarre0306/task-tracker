from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.unit_of_work import UnitOfWork


class Repo:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session


class OtherRepo(Repo):
    pass


def _uow() -> UnitOfWork:
    return UnitOfWork(cast(AsyncSession, object()))


def test_repo_is_built_from_the_session_alone() -> None:
    uow = _uow()
    assert uow.repo(Repo).session is uow._session  # noqa: SLF001


def test_repo_is_created_lazily_and_cached() -> None:
    uow = _uow()
    assert uow._repos == {}  # noqa: SLF001
    first = uow.repo(Repo)
    assert uow.repo(Repo) is first
    assert uow.repo(OtherRepo) is not first
    assert set(uow._repos) == {Repo, OtherRepo}  # noqa: SLF001


def test_preseeded_repo_is_returned_instead_of_a_new_one() -> None:
    uow = _uow()
    fake = Repo(uow._session)  # noqa: SLF001
    uow._repos[Repo] = fake  # noqa: SLF001
    assert uow.repo(Repo) is fake


class FeatureUoW(UnitOfWork):
    pass


def test_derive_shares_the_session_but_not_the_cache() -> None:
    uow = _uow()
    mine = uow.repo(Repo)

    derived = uow.derive(FeatureUoW)

    assert isinstance(derived, FeatureUoW)
    assert derived._session is uow._session  # noqa: SLF001
    assert derived.repo(Repo) is not mine
    assert derived.repo(Repo).session is uow.repo(Repo).session


async def test_flush_delegates_to_the_session() -> None:
    class Session:
        flushed = False

        async def flush(self) -> None:
            self.flushed = True

    session = Session()
    await UnitOfWork(cast(AsyncSession, session)).flush()
    assert session.flushed


def test_session_is_hidden() -> None:
    assert not hasattr(_uow(), "session")


def test_unit_of_work_does_not_commit_or_roll_back() -> None:
    assert not hasattr(UnitOfWork, "commit")
    assert not hasattr(UnitOfWork, "rollback")
