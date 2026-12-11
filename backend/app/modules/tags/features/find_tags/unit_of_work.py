from app.modules.tags.domain.repositories import TagRepository
from app.modules.tags.persistence.repositories import SqlTagRepository
from app.persistence.unit_of_work import UnitOfWork


class FindTagsUnitOfWork(UnitOfWork):
    @property
    def tags(self) -> TagRepository:
        return self.repo(SqlTagRepository)
