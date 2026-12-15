from app.modules.tags.domain.repositories import TagRepository
from app.modules.tags.persistence.repositories import SqlTagRepository
from app.persistence.authorization import AuthUnitOfWork


class CreateSampleTagsUnitOfWork(AuthUnitOfWork):
    @property
    def tags(self) -> TagRepository:
        return self.repo(SqlTagRepository)
