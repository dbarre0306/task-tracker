"""The sample teams a new workspace starts with: Aurora Orbital and Fernwood Coffee
Roasters, their (fictional) people, projects and tasks.

Pure data and pure functions: what gets created is decided here, deterministically for a given
`today` and `now`, and the register handler creates it through the other modules.
"""

import random
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from app.modules.registration.domain.login_email import login_email
from app.shared.domain.permissions import Role

# Task title templates, filled with a project's components.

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
class Person:
    """A fictional colleague; their email is made from their name in each workspace."""

    full_name: str
    role: Role


@dataclass(frozen=True)
class ProjectSpec:
    key: str
    name: str
    templates: list[str]
    components: list[str]
    # Hand-written tasks: (title, description)
    tasks: list[tuple[str, str]]


@dataclass(frozen=True)
class TeamSpec:
    name: str
    slug: str
    people: list[Person]
    projects: list[ProjectSpec]


AURORA = TeamSpec(
    name="Aurora Orbital",
    slug="aurora-orbital",
    people=[
        Person("Priya Raman", Role.CONTRIBUTOR),
        Person("Mateo Alvarez", Role.CONTRIBUTOR),
        Person("Hana Kobayashi", Role.CONTRIBUTOR),
        Person("Olu Adeyemi", Role.VIEWER),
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

FERNWOOD = TeamSpec(
    name="Fernwood Coffee Roasters",
    slug="fernwood-coffee",
    people=[
        Person("Sam Whitaker", Role.CONTRIBUTOR),
        Person("Inès Moreau", Role.CONTRIBUTOR),
        Person("Diego Fuentes", Role.CONTRIBUTOR),
        Person("Grace Liu", Role.VIEWER),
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

SAMPLE_TEAMS = [AURORA, FERNWOOD]

# Stand-ins for a sample person whose email would be the visitor's own (a visitor called Priya
# Raman takes `praman@`): the visitor keeps their name and address, the colleague is swapped.
SPARE_PEOPLE = [
    "Tomas Lindqvist",
    "Amara Okafor",
    "Leo Brandt",
    "Noor Haddad",
]

TASKS_PER_PROJECT = 25
MAX_HAND_WRITTEN = 10


@dataclass(frozen=True)
class Teammate:
    full_name: str
    email: str
    role: Role
    team_slug: str


def teammates(owner_email: str, workspace_slug: str) -> list[Teammate]:
    """Everyone in the sample teams but the visitor, with their workspace emails.

    A sample person whose email would be the visitor's is replaced by the first spare whose email
    is free, so signing up never fails over a name.
    """
    spares = iter(name for name in SPARE_PEOPLE if login_email(name, workspace_slug) != owner_email)
    result: list[Teammate] = []
    for team in SAMPLE_TEAMS:
        for person in team.people:
            name = person.full_name
            if login_email(name, workspace_slug) == owner_email:
                name = next(spares)
            result.append(Teammate(name, login_email(name, workspace_slug), person.role, team.slug))
    return result


@dataclass(frozen=True)
class PlannedTask:
    """A sample task as it should look after a few weeks of work."""

    title: str
    description: str
    status: str  # todo, in_progress, done or cancelled
    priority: str  # low, medium, high or urgent
    reporter_id: uuid.UUID
    assignee_id: uuid.UUID | None
    due_date: date | None
    finished_at: datetime | None


def planned_tasks(
    spec: ProjectSpec, workers: list[uuid.UUID], today: date, now: datetime
) -> list[PlannedTask]:
    """The project's sample tasks, oldest first. `workers` are the people who may report and be
    assigned tasks (owners and contributors). The same project always gets the same tasks."""
    rng = random.Random(spec.key)
    titles = task_titles(spec, rng)
    tasks: list[PlannedTask] = []
    for index, (title, description) in enumerate(titles):
        status = status_for(index / len(titles), rng)
        tasks.append(
            PlannedTask(
                title=title,
                description=description,
                status=status,
                priority=priority_for(rng),
                reporter_id=rng.choice(workers),
                assignee_id=assignee_for(status, workers, rng),
                due_date=due_date_for(status, today, rng),
                finished_at=finished_at_for(status, now, rng),
            )
        )
    return tasks


def task_titles(spec: ProjectSpec, rng: random.Random) -> list[tuple[str, str]]:
    """Some hand-written tasks topped up with templated ones, shuffled: TASKS_PER_PROJECT."""
    hand_written = rng.sample(spec.tasks, min(MAX_HAND_WRITTEN, len(spec.tasks)))
    templated = [
        (template.format(c=component), rng.choice(DESCRIPTIONS).format(c=component))
        for template in spec.templates
        for component in spec.components
    ]
    rng.shuffle(templated)
    chosen = hand_written + templated[: TASKS_PER_PROJECT - len(hand_written)]
    rng.shuffle(chosen)
    return chosen


def status_for(progress: float, rng: random.Random) -> str:
    """Older tasks (low `progress`, 0..1 through the backlog) are more likely to be finished."""
    if progress < 0.4:
        weights = [18, 15, 60, 7]
    elif progress < 0.75:
        weights = [35, 35, 25, 5]
    else:
        weights = [72, 20, 5, 3]
    return rng.choices(["todo", "in_progress", "done", "cancelled"], weights)[0]


def is_finished(status: str) -> bool:
    return status in ("done", "cancelled")


def priority_for(rng: random.Random) -> str:
    return rng.choices(["low", "medium", "high", "urgent"], [20, 45, 25, 10])[0]


def due_date_for(status: str, today: date, rng: random.Random) -> date | None:
    """About half the tasks have one; finished ones in the past, some open ones overdue."""
    if rng.random() > 0.55:
        return None
    if is_finished(status):
        return today - timedelta(days=rng.randint(1, 60))
    return today + timedelta(days=rng.randint(-14, 75))


def finished_at_for(status: str, now: datetime, rng: random.Random) -> datetime | None:
    """Spread over the last month, so some finished tasks have already left the board (it shows
    two weeks)."""
    if not is_finished(status):
        return None
    return now - timedelta(minutes=rng.randint(10, 30 * 24 * 60))


def assignee_for(status: str, workers: list[uuid.UUID], rng: random.Random) -> uuid.UUID | None:
    """Work in progress or done always has someone; a fair share of to-dos are unassigned."""
    unassigned_odds = 0.4 if status == "todo" else 0.05
    return None if rng.random() < unassigned_odds else rng.choice(workers)
