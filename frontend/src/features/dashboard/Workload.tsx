import type { MemberLoadOut, UnassignedLoadOut } from '@/api/generated'
import { DataTable, TD, TH, TR } from '@/components/DataTable'
import { cn } from '@/lib/utils'
import { isAtWipLimit } from './dashboardModel'

interface Props {
  workload: MemberLoadOut[]
  /** Each team's open tasks with no assignee; a team with none is absent. */
  unassigned: UnassignedLoadOut[]
  /** Name each team's table (when more than one team is in view). */
  showTeam: boolean
}

/**
 * Each member's open tasks per team, against their WIP limit: who is full and who has room.
 * Inactive members still holding open tasks come after the others, then the team's unassigned
 * tasks: work that needs handing on.
 */
export function Workload({ workload, unassigned, showTeam }: Props) {
  const byTeam = groupByTeam(workload)
  const unassignedByTeam = new Map(unassigned.map((u) => [u.team.id, u]))
  return (
    <section aria-labelledby="workload" className="space-y-2">
      <h3 id="workload" className="font-heading text-lg font-semibold">
        Workload
      </h3>
      <div className="space-y-4">
        {byTeam.map((members) => (
          <div key={members[0].team.id} className="space-y-1.5">
            {showTeam && (
              <h4 className="text-sm font-medium text-muted-foreground">{members[0].team.name}</h4>
            )}
            <DataTable>
              {/* The same widths in every team's table, so their columns line up. */}
              <colgroup>
                <col className="w-[38%]" />
                <col className="w-[32%]" />
                <col className="w-[15%]" />
                <col className="w-[15%]" />
              </colgroup>
              <thead>
                <tr>
                  <th className={TH}>Person</th>
                  <th className={TH}>In progress</th>
                  <th className={cn(TH, 'text-right')}>Open</th>
                  <th className={cn(TH, 'text-right')}>Overdue</th>
                </tr>
              </thead>
              <tbody>
                {members.map((m) => (
                  <tr key={m.user.id} className={cn(TR, !m.is_active && 'text-muted-foreground')}>
                    <td className={cn(TD, 'font-medium whitespace-nowrap')}>
                      {m.user.name}
                      {!m.is_active && <InactiveTag />}
                    </td>
                    <td className={TD}>
                      {m.is_active ? (
                        <WipMeter inProgress={m.in_progress} limit={m.wip_limit} />
                      ) : (
                        <span className="tabular-nums">{m.in_progress}</span>
                      )}
                    </td>
                    <td className={cn(TD, 'text-right tabular-nums')}>{m.open}</td>
                    <OverdueCell overdue={m.overdue} />
                  </tr>
                ))}
                <UnassignedRow load={unassignedByTeam.get(members[0].team.id)} />
              </tbody>
            </DataTable>
          </div>
        ))}
      </div>
    </section>
  )
}

/** The team's tasks nobody is assigned, as a last row; nothing when there are none. */
function UnassignedRow({ load }: { load: UnassignedLoadOut | undefined }) {
  if (!load) return null
  return (
    <tr className={cn(TR, 'text-muted-foreground')}>
      <td className={cn(TD, 'whitespace-nowrap italic')}>Unassigned</td>
      <td className={cn(TD, 'tabular-nums')}>{load.in_progress}</td>
      <td className={cn(TD, 'text-right tabular-nums')}>{load.open}</td>
      <OverdueCell overdue={load.overdue} />
    </tr>
  )
}

function OverdueCell({ overdue }: { overdue: number }) {
  return (
    <td
      className={cn(
        TD,
        'text-right tabular-nums',
        overdue ? 'font-medium text-destructive' : 'text-muted-foreground',
      )}
    >
      {overdue}
    </td>
  )
}

/** Marks a deactivated account, listed only because it still holds open tasks. */
function InactiveTag() {
  return (
    <span className="ml-2 rounded border border-border px-1.5 py-px text-xs font-normal">
      Inactive
    </span>
  )
}

/** One cell per slot of the limit, filled for each task in progress; a number when unlimited. */
export function WipMeter({ inProgress, limit }: { inProgress: number; limit: number | null }) {
  const full = isAtWipLimit(inProgress, limit)
  return (
    <span className="inline-flex items-center gap-2.5 whitespace-nowrap">
      {limit !== null && (
        <span aria-hidden className="flex gap-0.5">
          {Array.from({ length: limit }, (_, i) => (
            <span
              key={i}
              className={cn(
                'h-3 w-2.5 rounded-[2px]',
                i < inProgress ? (full ? 'bg-[#d07a10]' : 'bg-foreground/70') : 'bg-muted',
              )}
            />
          ))}
        </span>
      )}
      <span
        className={cn('tabular-nums', full && 'font-medium text-[#a35d06] dark:text-[#eea04a]')}
      >
        {limit === null ? `${inProgress}, no limit` : `${inProgress} of ${limit}`}
      </span>
    </span>
  )
}

/** The members of each team together, teams in the order they came (by name). */
function groupByTeam(workload: MemberLoadOut[]): MemberLoadOut[][] {
  const groups = new Map<string, MemberLoadOut[]>()
  for (const m of workload) {
    const list = groups.get(m.team.id) ?? []
    list.push(m)
    groups.set(m.team.id, list)
  }
  return [...groups.values()]
}
