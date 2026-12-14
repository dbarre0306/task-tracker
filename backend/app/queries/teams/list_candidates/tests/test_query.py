import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.teams.domain.team import Team
from app.queries.teams.list_candidates.model import Candidate
from app.queries.teams.list_candidates.query import SqlCandidateListQuery
from tests.helpers.db import (
    insert_membership,
    insert_team,
    insert_user,
    insert_workspace,
)

pytestmark = pytest.mark.db


async def _team_in_new_workspace(session: AsyncSession) -> Team:
    """A team in a workspace of its own, so other tests' users never show up."""
    workspace = await insert_workspace(session)
    return await insert_team(session, workspace_id=workspace.id)


async def _list(
    session: AsyncSession, team_id: uuid.UUID, text: str = "", limit: int = 20
) -> tuple[list[Candidate], bool]:
    return await SqlCandidateListQuery(session).list_for_team(team_id, text=text, limit=limit)


async def test_lists_workspace_users_not_in_the_team_by_name(db_session: AsyncSession) -> None:
    team = await _team_in_new_workspace(db_session)
    ws = team.workspace_id
    member = await insert_user(db_session, full_name="Ann Member", workspace_id=ws)
    await insert_membership(db_session, member.id, team.id)
    zoe = await insert_user(db_session, full_name="zoe Last", workspace_id=ws)
    bob = await insert_user(db_session, full_name="Bob First", workspace_id=ws)
    await insert_user(db_session, full_name="Gone", workspace_id=ws, is_active=False)
    await insert_user(db_session, full_name="Elsewhere")  # the "Test" workspace

    candidates, has_more = await _list(db_session, team.id)

    assert candidates == [
        Candidate(bob.id, bob.email, "Bob First"),
        Candidate(zoe.id, zoe.email, "zoe Last"),
    ]
    assert has_more is False


async def test_a_member_of_another_team_of_the_workspace_is_a_candidate(
    db_session: AsyncSession,
) -> None:
    team = await _team_in_new_workspace(db_session)
    sibling = await insert_team(db_session, workspace_id=team.workspace_id)
    ann = await insert_user(db_session, full_name="Ann", workspace_id=team.workspace_id)
    await insert_membership(db_session, ann.id, sibling.id)

    candidates, _ = await _list(db_session, team.id)

    assert [c.user_id for c in candidates] == [ann.id]


async def test_search_matches_name_or_email_ignoring_case(db_session: AsyncSession) -> None:
    team = await _team_in_new_workspace(db_session)
    ws = team.workspace_id
    ann = await insert_user(db_session, "ann@blue.test", full_name="Ann Lee", workspace_id=ws)
    bob = await insert_user(db_session, "bob@LEEDS.test", full_name="Bob", workspace_id=ws)
    await insert_user(db_session, "cy@blue.test", full_name="Cy", workspace_id=ws)

    candidates, _ = await _list(db_session, team.id, text="lee")

    assert [c.user_id for c in candidates] == [ann.id, bob.id]


async def test_percent_in_the_search_matches_literally(db_session: AsyncSession) -> None:
    team = await _team_in_new_workspace(db_session)
    await insert_user(db_session, full_name="Ann", workspace_id=team.workspace_id)

    candidates, _ = await _list(db_session, team.id, text="%")

    assert candidates == []


async def test_limit_cuts_the_list_and_says_more_follow(db_session: AsyncSession) -> None:
    team = await _team_in_new_workspace(db_session)
    for name in ("A", "B", "C"):
        await insert_user(db_session, full_name=name, workspace_id=team.workspace_id)

    candidates, has_more = await _list(db_session, team.id, limit=2)

    assert [c.full_name for c in candidates] == ["A", "B"]
    assert has_more is True


async def test_unknown_team_has_no_candidates(db_session: AsyncSession) -> None:
    assert await _list(db_session, uuid.uuid4()) == ([], False)
