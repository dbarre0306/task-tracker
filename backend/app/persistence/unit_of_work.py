from sqlalchemy.ext.asyncio import AsyncSession


class BaseSqlUnitOfWork:
    """Holds the request's shared session. Committing is done by `get_session`, never here."""

    def __init__(self, session: AsyncSession):
        self.session = session
