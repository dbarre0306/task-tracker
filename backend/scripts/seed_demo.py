"""Demo data for manual frontend testing, seeded into prod only (`make seed`). Temporary.

Two extra orgs owned by owner@test.com, each with named members and three projects of 150+
tasks. Tasks are created through the real handlers (numbers, audit entries, webhook events);
the seed then moves some along the workflow by setting `status` directly, since there is no
status-change slice yet. Deterministic, and safe to re-run: a project that already has tasks is
left alone.
"""

import random
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from seed_lib import OWNER_EMAIL, ensure_member, ensure_org, ensure_user

from app.modules.projects.features.create_project import handler as create_project
from app.modules.projects.features.create_project.unit_of_work import CreateProjectUnitOfWork
from app.modules.tasks.domain.task import Priority, Task, TaskStatus
from app.modules.tasks.features.create_task import handler as create_task
from app.modules.tasks.features.create_task.unit_of_work import CreateTaskUnitOfWork
from app.modules.users.features.get_user_by_email.local_endpoint import UserDTO
from app.persistence.session import get_sessionmaker
from app.shared.actor import Actor
from app.shared.domain.permissions import Role

# --- Task title templates, filled with a project's components -----------------------------------

BACKEND = [
    "Add integration tests for the {c}",
    "Expose Prometheus metrics from the {c}",
    "Write a runbook for {c} failures",
    "Refactor config loading in the {c}",
    "Investigate memory growth in the {c}",
    "Switch the {c} to structured JSON logging",
    "Handle network partitions gracefully in the {c}",
    "Document the {c} API",
    "Reduce cold-start time of the {c}",
    "Tune alerting thresholds for the {c}",
    "Upgrade third-party dependencies in the {c}",
    "Fix flaky test in the {c} suite",
    "Put the new {c} code path behind a feature flag",
    "Load test the {c} at 3x peak traffic",
]

FRONTEND = [
    "Add loading skeleton to the {c}",
    "Fix layout overflow in the {c} on small screens",
    "Add end-to-end tests for the {c}",
    "Improve keyboard navigation in the {c}",
    "Fix colour contrast issues in the {c}",
    "Design an empty state for the {c}",
    "Track analytics events in the {c}",
    "Extract hard-coded strings in the {c} for translation",
    "Cut unnecessary re-renders in the {c}",
    "Fix focus handling when closing the {c}",
    "Polish transitions in the {c}",
    "Wrap the {c} in an error boundary",
    "Write Storybook stories for the {c}",
    "Run an accessibility audit on the {c}",
]

OPERATIONS = [
    "Write an SOP for the {c}",
    "Schedule preventive maintenance on the {c}",
    "Order spare parts for the {c}",
    "Train weekend crew on the {c}",
    "Audit the food-safety log for the {c}",
    "Get three quotes to replace the {c}",
    "Calibrate sensors on the {c}",
    "Deep clean the {c}",
    "Track downtime on the {c} for a month",
    "Label and reorganize the {c}",
    "Review insurance coverage for the {c}",
    "Photograph the {c} for the operations wiki",
]

# Descriptions for templated tasks; "" leaves the task without one, as many real tasks are.
DESCRIPTIONS = [
    "",
    "",
    "Scope is limited to the {c}.\n\nDone when the change is merged behind a flag and the "
    "dashboards are updated.",
    "Came up in the last retro. The {c} is the main suspect, but confirm before changing anything.",
    "Reported by a customer; logs are in the support thread.\n\n- [ ] Reproduce\n- [ ] Fix\n"
    "- [ ] Add a regression test",
    "Low effort, high annoyance. Pair with whoever touched the {c} last.",
    "Blocked until the {c} owner signs off on the approach. Draft notes are in the team doc.",
    "Follow-up from the incident review. Keep the change small and easy to roll back.",
]


@dataclass(frozen=True)
class ProjectSpec:
    key: str
    name: str
    templates: list[str]
    components: list[str]
    # Hand-written tasks: (title, description)
    tasks: list[tuple[str, str]]


@dataclass(frozen=True)
class OrgSpec:
    name: str
    slug: str
    # (email, full name, role)
    people: list[tuple[str, str, Role]]
    projects: list[ProjectSpec]


AURORA = OrgSpec(
    name="Aurora Orbital",
    slug="aurora-orbital",
    people=[
        ("priya@aurora.test", "Priya Raman", Role.CONTRIBUTOR),
        ("mateo@aurora.test", "Mateo Alvarez", Role.CONTRIBUTOR),
        ("hana@aurora.test", "Hana Kobayashi", Role.CONTRIBUTOR),
        ("olu@aurora.test", "Olu Adeyemi", Role.CONTRIBUTOR),
        ("contributor@test.com", "Contributor", Role.CONTRIBUTOR),
        ("viewer@test.com", "Viewer", Role.VIEWER),
    ],
    projects=[
        ProjectSpec(
            key="GSN",
            name="Ground Station Network",
            templates=BACKEND,
            components=[
                "antenna scheduler",
                "S-band receiver driver",
                "X-band downlink chain",
                "pass predictor",
                "station health monitor",
                "rotator controller",
                "Doppler correction module",
                "frame sync decoder",
                "station config service",
                "weather interlock",
                "uplink command gateway",
                "TLE ingest job",
            ],
            tasks=[
                (
                    "Commission the Svalbard station",
                    "Antenna is installed; we still need RF "
                    "checkout, timing sync and two clean test passes before handing over to ops.",
                ),
                (
                    "Pass scheduler double-books the Punta Arenas antenna",
                    "Seen twice this week "
                    "when two passes overlap by under 30 seconds. Probably an off-by-one in the "
                    "conflict window.",
                ),
                (
                    "Rotator overshoots at high elevation passes",
                    "Above 80° elevation the "
                    "rotator overshoots by up to 4°. Check the PID gains and the keyhole handling.",
                ),
                (
                    "Automate TLE refresh from Space-Track",
                    "Today someone downloads TLEs by hand "
                    "every morning. Pull them every 4 hours and alert if a refresh fails.",
                ),
                ("Add rain-fade margin to the X-band link budget", ""),
                ("Migrate station configs from YAML files to the config service", ""),
                (
                    "GPS-disciplined clock drifts after reboot",
                    "Takes ~20 min to re-lock; passes in that window have bad timestamps.",
                ),
                ("Write handover checklist for night-shift operators", ""),
                (
                    "Encrypt the uplink command channel end to end",
                    "Security review finding "
                    "SR-14. Commands are signed but not encrypted between the gateway and modems.",
                ),
                ("Replace the cron-based pass trigger with the scheduler service", ""),
                ("Station dashboard shows stale status after network blip", ""),
                (
                    "Evaluate a second antenna vendor",
                    "Lead time on the current vendor is now 9 "
                    "months. Shortlist two alternatives and compare cost per pass.",
                ),
                ("Support CCSDS AOS frames in the decoder", ""),
                ("Add Hawaii station to the pass predictor", ""),
                (
                    "Record raw IQ for failed passes",
                    "We can't debug failed passes after the "
                    "fact. Keep the last 10 minutes of IQ around each failure for 7 days.",
                ),
                (
                    "Weather interlock trips on sensor dropout",
                    "A single missing reading from "
                    "the anemometer stows the antenna. Require three consecutive bad readings.",
                ),
            ],
        ),
        ProjectSpec(
            key="TELEM",
            name="Telemetry Pipeline",
            templates=BACKEND,
            components=[
                "packet ingest service",
                "Kafka consumer group",
                "housekeeping decoder",
                "time-series writer",
                "anomaly detector",
                "retention compactor",
                "replay tool",
                "schema registry",
                "parameter catalog",
                "telemetry query API",
                "alert router",
                "archive exporter",
            ],
            tasks=[
                (
                    "Backfill telemetry gap from the March outage",
                    "About 6 hours of "
                    "housekeeping data is missing for SAT-3 and SAT-4. Raw frames are in cold "
                    "storage.",
                ),
                ("Partition the time-series table by spacecraft and month", ""),
                (
                    "Battery temperature alerts fire twice",
                    "Each alert reaches on-call twice, "
                    "once per consumer replica. Deduplicate on the alert key.",
                ),
                (
                    "Version the parameter catalog",
                    "Calibration curves changed for SAT-5 and "
                    "historic plots now look wrong. Store catalog versions and decode with the one "
                    "that was valid at the time.",
                ),
                ("Cut ingest-to-dashboard latency below 2 seconds", ""),
                ("Add per-spacecraft ingest quotas", ""),
                (
                    "Decoder crashes on truncated frames",
                    "Stack trace in the incident channel. "
                    "We should drop and count them, not crash.",
                ),
                ("Export daily telemetry to the science team's bucket", ""),
                ("Train anomaly model on reaction-wheel current", ""),
                (
                    "Move off the self-hosted Kafka cluster",
                    "Compare managed options, plan "
                    "dual-write, then cut over one spacecraft at a time.",
                ),
                ("Add query API pagination", ""),
                (
                    "Downsample old telemetry to 1-minute resolution",
                    "Keep raw data 90 days, 1-minute aggregates forever.",
                ),
                ("Replay tool ignores time zone in --from flag", ""),
                ("Document the telemetry data model for new hires", ""),
            ],
        ),
        ProjectSpec(
            key="MCC",
            name="Mission Control Console",
            templates=FRONTEND,
            components=[
                "pass timeline",
                "command builder",
                "telemetry plot panel",
                "alarm panel",
                "spacecraft overview",
                "operator notes drawer",
                "procedure runner",
                "ground track map",
                "login screen",
                "settings page",
                "event log",
                "contact schedule table",
            ],
            tasks=[
                (
                    "Two-person confirmation for hazardous commands",
                    "Commands tagged hazardous "
                    "must be confirmed by a second operator from another workstation before "
                    "they are sent.",
                ),
                ("Ground track map freezes with more than 8 spacecraft", ""),
                ("Let operators pin telemetry plots side by side", ""),
                (
                    "Alarm panel sound plays in background tabs",
                    "Operators asked for this "
                    "explicitly; browsers block autoplay, so we need a user gesture on login.",
                ),
                ("Show countdown to next AOS in the header", ""),
                (
                    "Procedure runner loses progress on page reload",
                    "Persist the step index and inputs server side.",
                ),
                (
                    "Dark theme for night shifts",
                    "Red-tinted palette to preserve night vision in the control room.",
                ),
                ("Export event log to CSV", ""),
                ("SSO login via the company identity provider", ""),
                ("Command builder autocompletes unknown opcodes", ""),
                ("Timeline zoom resets when new passes arrive", ""),
                ("Add a read-only big-screen mode for the control room wall", ""),
                ("Operator notes should mention the pass they refer to", ""),
            ],
        ),
    ],
)

FERNWOOD = OrgSpec(
    name="Fernwood Coffee Roasters",
    slug="fernwood-coffee",
    people=[
        ("sam@fernwood.test", "Sam Whitaker", Role.CONTRIBUTOR),
        ("ines@fernwood.test", "Inès Moreau", Role.CONTRIBUTOR),
        ("diego@fernwood.test", "Diego Fuentes", Role.CONTRIBUTOR),
        ("grace@fernwood.test", "Grace Liu", Role.CONTRIBUTOR),
        ("contributor@test.com", "Contributor", Role.CONTRIBUTOR),
        ("viewer@test.com", "Viewer", Role.VIEWER),
    ],
    projects=[
        ProjectSpec(
            key="SHOP",
            name="Storefront Relaunch",
            templates=FRONTEND,
            components=[
                "product page",
                "cart drawer",
                "checkout flow",
                "subscription signup",
                "gift card page",
                "search results page",
                "order history page",
                "account settings page",
                "store locator",
                "brew guide pages",
                "promo banner",
                "wholesale inquiry form",
            ],
            tasks=[
                (
                    "Launch the holiday gift box bundle",
                    "Three bags + a mug, ships from Nov 15. "
                    "Needs its own product page, inventory linking and a gift note field.",
                ),
                (
                    "Subscription skip-a-delivery button",
                    "Top request from subscribers in the "
                    "last survey; today they have to email support.",
                ),
                ("Checkout fails for addresses with apartment numbers in line 1", ""),
                ("Show roast date on every product page", ""),
                ("Migrate product photos to the image CDN", ""),
                ("Add Apple Pay and Google Pay", ""),
                (
                    "Grind size selector for each bag",
                    "Whole bean, espresso, filter, French "
                    "press. Must flow through to the packing slip.",
                ),
                (
                    "Redirect old shop URLs after relaunch",
                    "Export the top 500 URLs from "
                    "analytics and map each to its new page so we keep search ranking.",
                ),
                ("Tasting notes filter on the coffee listing", ""),
                ("Free shipping threshold progress bar in the cart", ""),
                ("Sold-out origins still appear in search", ""),
                ("Write copy for the new Ethiopia Guji single origin", ""),
                ("Cookie banner covers the checkout button on mobile", ""),
                ("Set up abandoned-cart emails", ""),
            ],
        ),
        ProjectSpec(
            key="MOB",
            name="Mobile Ordering App",
            templates=FRONTEND,
            components=[
                "order-ahead menu",
                "pickup timer",
                "rewards screen",
                "store picker",
                "payment sheet",
                "push notification prompt",
                "order tracking screen",
                "favorites list",
                "onboarding carousel",
                "receipt view",
                "profile screen",
                "cart screen",
            ],
            tasks=[
                (
                    "Order ahead for the Riverside café",
                    "First pilot store. Baristas get orders "
                    "on the existing kitchen display; no POS changes in v1.",
                ),
                (
                    "Oat milk upcharge not applied on iOS",
                    "Android charges +$0.75, iOS charges "
                    "nothing. Same API response, so it's in the client price calculation.",
                ),
                ("Tell customers when their drink is ready", ""),
                ("Rewards: free drink every 10 purchases", ""),
                (
                    "Submit 1.0 to the App Store",
                    "Screenshots, privacy labels and review notes. Allow a week for review.",
                ),
                ("Store picker shows closed stores as open", "Hours ignore the holiday schedule."),
                ("Reorder last order in one tap", ""),
                ("App crashes when location permission is denied", ""),
                ("Support tipping at checkout", ""),
                ("Set up crash reporting", ""),
                (
                    "Pickup time slots fill up too fast at 8am",
                    "Raise capacity per slot for the morning rush and stagger them by 2 minutes.",
                ),
                ("Allergen info on every drink and pastry", ""),
            ],
        ),
        ProjectSpec(
            key="ROAST",
            name="Roastery Operations",
            templates=OPERATIONS,
            components=[
                "35 kg drum roaster",
                "sample roaster",
                "green coffee warehouse",
                "bagging line",
                "nitrogen flush sealer",
                "afterburner",
                "chaff collector",
                "cupping lab",
                "grinder station",
                "loading dock",
                "cold brew tanks",
                "label printer",
            ],
            tasks=[
                (
                    "Pass the annual organic certification audit",
                    "Auditor visits on the 14th. "
                    "Lot traceability for the last 12 months must be in one binder.",
                ),
                (
                    "Cup the new Colombia Huila samples",
                    "Six lots from the importer; we need "
                    "scores back before the contract deadline on Friday.",
                ),
                ("Roast profile for the winter espresso blend", ""),
                (
                    "Afterburner failed the smoke emissions test",
                    "City inspector gave us 30 days to fix and retest.",
                ),
                ("Reorder 400 kg of Brazil Cerrado", ""),
                ("Hire a second production roaster", ""),
                ("Move green coffee off the floor onto pallets", ""),
                ("Weekly roast schedule for wholesale accounts", ""),
                (
                    "Switch to compostable bags",
                    "Get samples from two suppliers and test shelf "
                    "life against our current valve bags.",
                ),
                ("Fix the humidity logger in the warehouse", ""),
                ("Set up a quality-control cupping every Monday", ""),
                ("Donate damaged bags to the food bank", ""),
                ("Plan the open house roasting demo", ""),
                (
                    "Track roast loss per origin",
                    "We assume 15% everywhere; real numbers would fix our pricing.",
                ),
            ],
        ),
    ],
)

DEMO_ORGS = [AURORA, FERNWOOD]

MIN_TASKS = 155
MAX_TASKS = 175


def task_titles(spec: ProjectSpec, rng: random.Random) -> list[tuple[str, str]]:
    """The hand-written tasks plus enough templated ones, shuffled; at least MIN_TASKS."""
    templated = [
        (template.format(c=component), rng.choice(DESCRIPTIONS).format(c=component))
        for template in spec.templates
        for component in spec.components
    ]
    rng.shuffle(templated)
    wanted = rng.randint(MIN_TASKS, MAX_TASKS) - len(spec.tasks)
    chosen = spec.tasks + templated[:wanted]
    rng.shuffle(chosen)
    return chosen


def status_for(progress: float, rng: random.Random) -> TaskStatus:
    """Older tasks (low `progress`, 0..1 through the backlog) are more likely to be finished."""
    if progress < 0.4:
        weights = [18, 15, 60, 7]
    elif progress < 0.75:
        weights = [35, 35, 25, 5]
    else:
        weights = [72, 20, 5, 3]
    statuses = [TaskStatus.TODO, TaskStatus.IN_PROGRESS, TaskStatus.DONE, TaskStatus.CANCELLED]
    return rng.choices(statuses, weights)[0]


def priority_for(rng: random.Random) -> Priority:
    priorities = [Priority.LOW, Priority.MEDIUM, Priority.HIGH, Priority.URGENT]
    return rng.choices(priorities, [20, 45, 25, 10])[0]


def due_date_for(status: TaskStatus, rng: random.Random) -> date | None:
    """About half the tasks have one; finished ones in the past, some open ones overdue."""
    if rng.random() > 0.55:
        return None
    today = date.today()
    if status in (TaskStatus.DONE, TaskStatus.CANCELLED):
        return today - timedelta(days=rng.randint(1, 60))
    return today + timedelta(days=rng.randint(-14, 75))


def give_status(task: Task, status: TaskStatus, rng: random.Random) -> None:
    """Put a newly created to-do in `status`, as the app would have left it.

    A done or cancelled task has no board position (a check constraint) and a finish time,
    spread over the last month so some have already left the board (it shows two weeks).
    Open tasks keep the position they got as a to-do: gaps are fine, the order holds.
    """
    task.status = status
    if status.is_finished:
        task.position = None
        task.finished_at = datetime.now(UTC) - timedelta(minutes=rng.randint(10, 30 * 24 * 60))


def assignee_for(
    status: TaskStatus, assignable: list[UserDTO], rng: random.Random
) -> UserDTO | None:
    """Work in progress or done always has someone; a fair share of to-dos are unassigned."""
    unassigned_odds = 0.4 if status is TaskStatus.TODO else 0.05
    return None if rng.random() < unassigned_odds else rng.choice(assignable)


async def ensure_project(
    owner: UserDTO, org_id: uuid.UUID, spec: ProjectSpec
) -> tuple[uuid.UUID, bool]:
    """The id of the org's project with this key (created if missing), and whether it has tasks."""
    async with get_sessionmaker()() as session:
        uow = CreateProjectUnitOfWork(session)
        project = await uow.projects.get_by_key(org_id, spec.key)
        if project is None:
            cmd = create_project.CreateProject(org_id, spec.name, spec.key)
            project = await create_project.handle(cmd, Actor(owner.id), uow)
            await session.commit()
        return project.id, project.next_task_number > 1


async def seed_tasks(
    owner: UserDTO, project_id: uuid.UUID, spec: ProjectSpec, assignable: list[UserDTO]
) -> int:
    rng = random.Random(spec.key)
    # Its own generator, so the finish times don't change the rest of the generated data.
    finish_rng = random.Random(f"{spec.key}-finished")
    titles = task_titles(spec, rng)
    async with get_sessionmaker()() as session:
        uow = CreateTaskUnitOfWork(session)
        for index, (title, description) in enumerate(titles):
            status = status_for(index / len(titles), rng)
            reporter = rng.choice(assignable)
            assignee = assignee_for(status, assignable, rng)
            cmd = create_task.CreateTask(
                project_id=project_id,
                title=title,
                description=description,
                priority=priority_for(rng),
                assignee_id=assignee.id if assignee else None,
                due_date=due_date_for(status, rng),
            )
            task = await create_task.handle(cmd, Actor(reporter.id), uow)
            give_status(task, status, finish_rng)
        await session.commit()
    return len(titles)


async def seed_org(owner: UserDTO, spec: OrgSpec) -> None:
    org_id = await ensure_org(owner, spec.name, spec.slug)
    assignable = [owner]
    for email, full_name, role in spec.people:
        user = await ensure_user(email, full_name)
        await ensure_member(owner, org_id, email, role)
        if role is not Role.VIEWER:
            assignable.append(user)

    for project in spec.projects:
        project_id, has_tasks = await ensure_project(owner, org_id, project)
        if has_tasks:
            continue
        count = await seed_tasks(owner, project_id, project, assignable)
        print(f"  {spec.name} / {project.key}: {count} tasks")


async def seed_demo() -> None:
    owner = await ensure_user(OWNER_EMAIL)
    for org in DEMO_ORGS:
        await seed_org(owner, org)
    print(f"Seeded demo data: {', '.join(org.name for org in DEMO_ORGS)}.")
