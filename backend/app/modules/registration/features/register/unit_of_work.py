from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class RegisterUnitOfWork(UnitOfWork):
    """Registration owns no repositories: it only calls other modules' local endpoints."""


get_uow = uow_dependency(RegisterUnitOfWork)
