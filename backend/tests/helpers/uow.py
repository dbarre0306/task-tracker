"""Build a feature unit of work whose repositories and local-endpoint calls are fakes."""

import inspect
from typing import cast

from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.unit_of_work import UnitOfWork


def fake_uow[U: UnitOfWork](uow_type: type[U], **fakes: object) -> U:
    """A `uow_type` with no session, standing in for its repository properties (the fake is the
    repository) and its local-endpoint methods (the fake is a callable without `self`)."""
    for name in fakes:
        attr = getattr(uow_type, name, None)
        assert isinstance(attr, property) or inspect.isfunction(attr), f"{uow_type} has no {name}"

    def returning(name: str, fake: object) -> object:
        if isinstance(getattr(uow_type, name), property):
            return property(lambda self: fake)
        return staticmethod(fake)  # type: ignore[arg-type]

    fake_type = type(
        f"Fake{uow_type.__name__}",
        (uow_type,),
        {name: returning(name, fake) for name, fake in fakes.items()},
    )
    return cast(U, fake_type(cast(AsyncSession, None)))
