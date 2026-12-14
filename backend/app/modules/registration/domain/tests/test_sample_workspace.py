import uuid
from collections import Counter
from datetime import UTC, date, datetime, timedelta

import pytest

from app.modules.registration.domain.login_email import login_email
from app.modules.registration.domain.sample_workspace import (
    SAMPLE_TEAMS,
    SPARE_PEOPLE,
    TASKS_PER_PROJECT,
    WIP_LIMIT,
    PlannedTask,
    planned_tasks,
    planned_team_tasks,
    teammates,
)
from app.shared.domain.permissions import Role

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=UTC)


def test_sample_and_spare_people_all_have_distinct_emails() -> None:
    names = [p.full_name for team in SAMPLE_TEAMS for p in team.people] + SPARE_PEOPLE
    emails = [login_email(name, "ws") for name in names]
    assert len(set(emails)) == len(emails)


def test_every_sample_team_has_a_contributor_and_a_viewer() -> None:
    for team in SAMPLE_TEAMS:
        roles = {p.role for p in team.people}
        assert {Role.CONTRIBUTOR, Role.VIEWER} <= roles


def test_teammates_get_emails_in_the_workspace() -> None:
    crew = teammates("dbarre@blueharbor.test", "blueharbor")
    assert [t.email for t in crew][:2] == ["praman@blueharbor.test", "malvarez@blueharbor.test"]
    assert all(t.email.endswith("@blueharbor.test") for t in crew)


def test_a_colleague_with_the_visitors_email_is_swapped_for_a_spare() -> None:
    usual = teammates("dbarre@ws.test", "ws")

    crew = teammates("praman@ws.test", "ws")

    assert len(crew) == len(usual)
    assert "praman@ws.test" not in [t.email for t in crew]
    assert crew[0].full_name == SPARE_PEOPLE[0]
    assert (crew[0].role, crew[0].team_slug) == (usual[0].role, usual[0].team_slug)
    assert crew[1:] == usual[1:]


def test_planned_tasks_are_deterministic_and_sized() -> None:
    project = SAMPLE_TEAMS[0].projects[0]
    workers = [uuid.UUID(int=1), uuid.UUID(int=2)]

    tasks = planned_tasks(project, workers, NOW.date(), NOW, Counter())

    assert len(tasks) == TASKS_PER_PROJECT
    assert tasks == planned_tasks(project, workers, NOW.date(), NOW, Counter())
    assert len({t.title for t in tasks}) == TASKS_PER_PROJECT
    assert all(t.reporter_id in workers for t in tasks)
    assert all(t.assignee_id in (None, *workers) for t in tasks)


def test_finished_tasks_have_a_past_finish_time_and_open_ones_none() -> None:
    for team in SAMPLE_TEAMS:
        for project in team.projects:
            for task in planned_tasks(project, [uuid.UUID(int=1)], NOW.date(), NOW, Counter()):
                if task.status in ("done", "cancelled"):
                    assert task.finished_at is not None
                    assert NOW - timedelta(days=31) < task.finished_at < NOW
                    assert task.due_date is None or task.due_date < date(2026, 12, 13)
                else:
                    assert task.finished_at is None


def in_progress_by_worker(plans: dict[str, list[PlannedTask]]) -> Counter[uuid.UUID | None]:
    return Counter(
        t.assignee_id for tasks in plans.values() for t in tasks if t.status == "in_progress"
    )


@pytest.mark.parametrize("worker_count", [1, 2, 4])
def test_no_one_has_more_work_in_progress_than_the_wip_limit(worker_count: int) -> None:
    workers = [uuid.UUID(int=i + 1) for i in range(worker_count)]
    for team in SAMPLE_TEAMS:
        plans = planned_team_tasks(team, workers, NOW.date(), NOW)

        counts = in_progress_by_worker(plans)

        assert all(n <= WIP_LIMIT for worker, n in counts.items() if worker is not None)


def test_a_lone_worker_has_a_full_plate_and_the_rest_waits_in_to_do() -> None:
    worker = uuid.UUID(int=1)

    plans = planned_team_tasks(SAMPLE_TEAMS[0], [worker], NOW.date(), NOW)

    assert in_progress_by_worker(plans)[worker] == WIP_LIMIT
    assert sum(len(tasks) for tasks in plans.values()) == TASKS_PER_PROJECT * len(plans)
