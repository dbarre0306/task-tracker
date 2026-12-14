import type { MemberLoadOut } from '@/api/generated'
import { DataTable, TD, TH, TR } from '@/components/DataTable'
import { cn } from '@/lib/utils'
import { isAtWipLimit } from './dashboardModel'

interface Props {
  workload: MemberLoadOut[]
  /** Name each org's table (when more than one org is in view). */
  showOrg: boolean
}

/** Each member's open tasks per org, against their WIP limit: who is full and who has room. */
export function Workload({ workload, showOrg }: Props) {
  const byOrg = groupByOrg(workload)
  return (
    <section aria-labelledby="workload" className="space-y-2">
      <h3 id="workload" className="font-heading text-lg font-semibold">
        Workload
      </h3>
      <div className="space-y-4">
        {byOrg.map((members) => (
          <div key={members[0].org.id} className="space-y-1.5">
            {showOrg && (
              <h4 className="text-sm font-medium text-muted-foreground">{members[0].org.name}</h4>
            )}
            <DataTable>
              {/* The same widths in every org's table, so their columns line up. */}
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
                  <tr key={m.user.id} className={TR}>
                    <td className={cn(TD, 'font-medium whitespace-nowrap')}>{m.user.name}</td>
                    <td className={TD}>
                      <WipMeter inProgress={m.in_progress} limit={m.wip_limit} />
                    </td>
                    <td className={cn(TD, 'text-right tabular-nums')}>{m.open}</td>
                    <td
                      className={cn(
                        TD,
                        'text-right tabular-nums',
                        m.overdue ? 'font-medium text-destructive' : 'text-muted-foreground',
                      )}
                    >
                      {m.overdue}
                    </td>
                  </tr>
                ))}
              </tbody>
            </DataTable>
          </div>
        ))}
      </div>
    </section>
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

/** The members of each org together, orgs in the order they came (by name). */
function groupByOrg(workload: MemberLoadOut[]): MemberLoadOut[][] {
  const groups = new Map<string, MemberLoadOut[]>()
  for (const m of workload) {
    const list = groups.get(m.org.id) ?? []
    list.push(m)
    groups.set(m.org.id, list)
  }
  return [...groups.values()]
}
