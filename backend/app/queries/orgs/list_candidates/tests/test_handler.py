import uuid

import pytest

from app.queries.orgs.list_candidates import handler
from app.queries.orgs.list_candidates.handler import CandidatePage, ListCandidates
from app.queries.orgs.list_candidates.model import Candidate
from app.queries.orgs.list_candidates.unit_of_work import ListCandidatesUnitOfWork
from app.shared.actor import Actor
from app.shared.domain.errors import PermissionDenied
from app.shared.domain.permissions import Action
from tests.helpers.authz import stub_authorize
from tests.helpers.uow import fake_uow

ACTOR = Actor(uuid.uuid4())

pytestmark = pytest.mark.usefixtures("authorized")


class FakeCandidateList:
    """Returns the given page and remembers what it was asked."""

    def __init__(self, candidates: list[Candidate] | None = None, has_more: bool = False) -> None:
        self._page = (candidates or [], has_more)
        self.asked: list[tuple[uuid.UUID, str, int]] = []

    async def list_for_org(
        self, org_id: uuid.UUID, *, text: str, limit: int
    ) -> tuple[list[Candidate], bool]:
        self.asked.append((org_id, text, limit))
        return self._page


@pytest.fixture
def authorized(monkeypatch: pytest.MonkeyPatch) -> None:
    stub_authorize(monkeypatch)


async def test_passes_the_search_and_limit_and_returns_the_page() -> None:
    org_id = uuid.uuid4()
    ann = Candidate(uuid.uuid4(), "ann@x.com", "Ann")
    fake = FakeCandidateList([ann], has_more=True)
    uow = fake_uow(ListCandidatesUnitOfWork, candidate_list=fake)

    page = await handler.handle(ListCandidates(org_id, "an", 5), ACTOR, uow)

    assert page == CandidatePage([ann], has_more=True)
    assert fake.asked == [(org_id, "an", 5)]


async def test_denied_actor_is_rejected_before_the_query_runs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    org_id, actor = uuid.uuid4(), Actor(uuid.uuid4())
    spy = stub_authorize(monkeypatch, PermissionDenied())
    fake = FakeCandidateList()
    uow = fake_uow(ListCandidatesUnitOfWork, candidate_list=fake)

    with pytest.raises(PermissionDenied):
        await handler.handle(ListCandidates(org_id, "", 20), actor, uow)

    assert spy.calls == [(actor, Action.ORG_MANAGE, org_id)]
    assert fake.asked == []
