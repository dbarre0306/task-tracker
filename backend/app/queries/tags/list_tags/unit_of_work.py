from app.persistence.authorization import AuthUnitOfWork
from app.persistence.unit_of_work import uow_dependency
from app.queries.tags.list_tags.model import TagListQuery
from app.queries.tags.list_tags.query import SqlTagListQuery


class ListTagsUnitOfWork(AuthUnitOfWork):
    @property
    def tag_list(self) -> TagListQuery:
        return self.repo(SqlTagListQuery)


get_uow = uow_dependency(ListTagsUnitOfWork)
