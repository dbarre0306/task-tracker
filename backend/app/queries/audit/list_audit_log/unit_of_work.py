from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.audit.list_audit_log.model import AuditLogQuery
from app.queries.audit.list_audit_log.query import SqlAuditLogQuery


class ListAuditLogUnitOfWork(AuthUnitOfWork):
    @property
    def entries(self) -> AuditLogQuery:
        return self.repo(SqlAuditLogQuery)


get_uow = uow_dependency(ListAuditLogUnitOfWork)
