from app.modules.audit.domain.repositories import AuditRepository
from app.modules.audit.persistence.repositories import SqlAuditRepository
from app.persistence.unit_of_work import UnitOfWork, uow_dependency


class RecordEntryUnitOfWork(UnitOfWork):
    @property
    def entries(self) -> AuditRepository:
        return self.repo(SqlAuditRepository)


get_uow = uow_dependency(RecordEntryUnitOfWork)
