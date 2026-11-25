"""Build a feature unit of work whose repositories are in-memory fakes."""

from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.unit_of_work import UnitOfWork


def fake_uow[U: UnitOfWork](uow_type: type[U], **fakes: object) -> U:
    """A `uow_type` with no session whose repository properties return the given fakes."""
    for name in fakes:
        assert isinstance(getattr(uow_type, name, None), property), f"{uow_type} has no {name}"

    def returning(fake: object) -> property:
        return property(lambda self: fake)

    fake_type = type(
        f"Fake{uow_type.__name__}",
        (uow_type,),
        {name: returning(fake) for name, fake in fakes.items()},
    )
    return cast(U, fake_type(cast(AsyncSession, None)))
