import { useMemo } from 'react'
import { Outlet, useParams, useSearchParams } from 'react-router'
import { useDashboardGetQuery } from '@/api/enhanced'
import type { DashboardGetResponse, OrgOut } from '@/api/generated'
import { ErrorNote } from '@/components/ErrorNote'
import { PageHeader } from '@/components/layout/PageHeader'
import { Skeleton } from '@/components/ui/skeleton'
import type { TasksOutletContext } from '@/features/tasks/TasksPage'
import { cn } from '@/lib/utils'
import { joinParts, localToday, longDate, summaryParts } from './dashboardModel'
import { DueStrip } from './DueStrip'
import { TaskList } from './TaskList'
import { Workload, WipMeter } from './Workload'

/** Section ids, so the summary's counts can link to their lists. */
const SECTION = {
  overdue: 'mine-overdue',
  dueSoon: 'mine-due-soon',
  inProgress: 'mine-in-progress',
  upNext: 'mine-up-next',
} as const

/**
 * The workspace's front page: the user's own open tasks across the orgs they are in, and, for
 * the orgs they own, what is late, what is pressing and who has room.
 */
export function DashboardPage({ orgs }: { orgs: OrgOut[] }) {
  const [searchParams, setSearchParams] = useSearchParams()
  const today = useMemo(() => localToday(), [])
  // Narrowed to one org by its slug in the address; an unknown slug shows them all.
  const org = orgs.find((o) => o.slug === searchParams.get('org'))
  const { data, isLoading, isError } = useDashboardGetQuery({ today, orgId: org?.id })
  const pickOrg = (slug: string | null) =>
    setSearchParams(slug ? { org: slug } : {}, { replace: true })
  const manyOrgs = orgs.length > 1 && !org

  return (
    <section className="space-y-8">
      <OpenTask orgs={orgs} />
      <PageHeader title="Dashboard" description={longDate(today)} />
      {orgs.length > 1 && <OrgFilter orgs={orgs} current={org} onPick={pickOrg} />}
      {isLoading && <Skeleton className="h-40 w-full" />}
      {isError && (
        <ErrorNote title="Could not load your dashboard.">Reload the page to try again.</ErrorNote>
      )}
      {data && <Mine data={data} today={today} showOrg={manyOrgs} />}
      {data?.owned && <Owned owned={data.owned} today={today} showOrg={manyOrgs} />}
    </section>
  )
}

/**
 * The task opened from a list, as a sheet over the dashboard (its address names the task's org,
 * `/tasks/<org>/<key>`); closing it comes back here with the same org filter. An org the user is
 * not in opens nothing.
 */
function OpenTask({ orgs }: { orgs: OrgOut[] }) {
  const { taskOrgSlug } = useParams()
  const [searchParams] = useSearchParams()
  const taskOrg = orgs.find((o) => o.slug === taskOrgSlug)
  if (!taskOrg) return null
  const query = searchParams.toString()
  const context: TasksOutletContext = {
    orgId: taskOrg.id,
    listPath: query ? `/?${query}` : '/',
    canWrite: taskOrg.role !== 'viewer',
    isOwner: taskOrg.role === 'owner',
  }
  return <Outlet context={context} />
}

function Mine({
  data,
  today,
  showOrg,
}: {
  data: DashboardGetResponse
  today: string
  showOrg: boolean
}) {
  const { mine } = data
  const parts = summaryParts({
    overdue: mine.overdue.total,
    dueSoon: mine.due_soon.total,
    inProgress: mine.in_progress.total,
    upNext: mine.up_next.total,
  })
  return (
    <div className="space-y-8">
      <div className="space-y-4">
        <p className="font-heading text-xl font-medium tracking-tight [font-stretch:92%]">
          {parts.length === 0 ? (
            'Nothing is assigned to you. Pick something up from a project’s board.'
          ) : (
            <>
              You have{' '}
              {joinParts(parts).map((p, i) =>
                typeof p === 'string' ? (
                  p
                ) : (
                  <a
                    key={i}
                    href={`#${SECTION[p.id]}`}
                    className="underline decoration-border decoration-2 underline-offset-4 hover:decoration-foreground"
                  >
                    {p.text}
                  </a>
                ),
              )}
              .
            </>
          )}
        </p>
        <DueStrip today={today} overdue={mine.overdue.total} dueDays={mine.due_days} />
      </div>
      <div className="grid gap-8 xl:grid-cols-2">
        <TaskList
          id={SECTION.overdue}
          title="Overdue"
          list={mine.overdue}
          today={today}
          empty="Nothing of yours is late."
          showOrg={showOrg}
          showStatus
        />
        <TaskList
          id={SECTION.dueSoon}
          title="Due this week"
          list={mine.due_soon}
          today={today}
          empty="Nothing of yours is due in the next seven days."
          showOrg={showOrg}
          showStatus
        />
        <div className="space-y-3">
          <TaskList
            id={SECTION.inProgress}
            title="In progress"
            list={mine.in_progress}
            today={today}
            empty="Nothing else in progress."
            showOrg={showOrg}
          />
          {mine.wip.length > 0 && (
            <ul className="flex flex-wrap gap-x-6 gap-y-1 text-sm text-muted-foreground">
              {mine.wip.map((w) => (
                <li key={w.org.id} className="inline-flex items-center gap-2">
                  {w.org.name}
                  <WipMeter inProgress={w.in_progress} limit={w.wip_limit} />
                </li>
              ))}
            </ul>
          )}
        </div>
        <TaskList
          id={SECTION.upNext}
          title="Up next"
          list={mine.up_next}
          today={today}
          empty="Nothing waiting to be started."
          showOrg={showOrg}
        />
      </div>
    </div>
  )
}

function Owned({
  owned,
  today,
  showOrg,
}: {
  owned: NonNullable<DashboardGetResponse['owned']>
  today: string
  showOrg: boolean
}) {
  const names = joinParts(owned.orgs.map((o) => o.name)).join('')
  return (
    <div className="space-y-8 border-t pt-8">
      <header>
        <h2 className="font-heading text-2xl font-semibold tracking-tight [font-stretch:92%]">
          {owned.orgs.length === 1 ? owned.orgs[0].name : 'Organizations you own'}
        </h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Everyone’s open tasks in {names}, since you’re an owner.
        </p>
      </header>
      <div className="grid gap-8 xl:grid-cols-2">
        <TaskList
          id="owned-overdue"
          title="Overdue"
          list={owned.overdue}
          today={today}
          empty="Nothing is late."
          showAssignee
          showOrg={showOrg && owned.orgs.length > 1}
          headingLevel="h3"
        />
        <TaskList
          id="owned-pressing"
          title="Urgent and high priority"
          list={owned.pressing}
          today={today}
          empty="Nothing urgent or high priority is open."
          showAssignee
          showOrg={showOrg && owned.orgs.length > 1}
          headingLevel="h3"
        />
      </div>
      <Workload workload={owned.workload} showOrg={owned.orgs.length > 1} />
    </div>
  )
}

/** All the user's orgs, or one of them; the choice is kept in the address. */
function OrgFilter({
  orgs,
  current,
  onPick,
}: {
  orgs: OrgOut[]
  current?: OrgOut
  onPick: (slug: string | null) => void
}) {
  const choices = [{ slug: null, name: 'All organizations' }, ...orgs]
  return (
    <div role="group" aria-label="Organization" className="flex flex-wrap gap-2">
      {choices.map((c) => {
        const pressed = (current?.slug ?? null) === c.slug
        return (
          <button
            key={c.slug ?? 'all'}
            type="button"
            aria-pressed={pressed}
            onClick={() => onPick(c.slug)}
            className={cn(
              'h-8 rounded-full border px-3.5 text-sm transition-colors outline-none',
              'focus-visible:ring-2 focus-visible:ring-signal',
              pressed
                ? 'border-foreground bg-foreground text-background'
                : 'bg-surface text-muted-foreground hover:text-foreground',
            )}
          >
            {c.name}
          </button>
        )
      })}
    </div>
  )
}
