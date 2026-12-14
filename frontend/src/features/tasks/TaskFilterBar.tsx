import { useTeamsListMembersQuery } from '@/api/enhanced'
import type { Priority, TaskStatus } from '@/api/generated'
import { SearchBox } from '@/components/SearchBox'
import { Button } from '@/components/ui/button'
import { PRIORITIES, STATUSES } from './schemas'
import { TagFilter } from './TagFilter'
import { NO_FILTERS, SEARCH_MAX, UNASSIGNED, hasFilters, type TaskFilters } from './tableView'

const selectClass =
  'h-9 rounded-lg border border-input bg-surface px-2.5 text-sm outline-none ' +
  'focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50'

interface Props {
  teamId: string
  /** Offer the "Deleted only" toggle (owners only). */
  canSeeDeleted: boolean
  filters: TaskFilters
  /** `typing` is set for search keystrokes, so they replace the address instead of piling up. */
  onChange: (filters: TaskFilters, typing?: boolean) => void
}

/** The search box and the status, priority, assignee and tag filters above the task table. */
export function TaskFilterBar({ teamId, canSeeDeleted, filters, onChange }: Props) {
  const { data } = useTeamsListMembersQuery({ teamId })
  const members = [...(data?.members ?? [])].sort((a, b) => a.full_name.localeCompare(b.full_name))
  const set = (changed: Partial<TaskFilters>) => onChange({ ...filters, ...changed })

  return (
    <div role="search" className="flex flex-wrap items-center gap-2">
      <SearchBox
        label="Search tasks"
        placeholder="Search ID or title"
        maxLength={SEARCH_MAX}
        search={filters.search}
        onSearch={(search) => onChange({ ...filters, search }, true)}
      />
      <select
        aria-label="Filter by status"
        className={selectClass}
        value={filters.status ?? ''}
        onChange={(e) => set({ status: (e.target.value as TaskStatus) || undefined })}
      >
        <option value="">All statuses</option>
        {STATUSES.map((s) => (
          <option key={s.value} value={s.value}>
            {s.label}
          </option>
        ))}
      </select>
      <select
        aria-label="Filter by priority"
        className={selectClass}
        value={filters.priority ?? ''}
        onChange={(e) => set({ priority: (e.target.value as Priority) || undefined })}
      >
        <option value="">All priorities</option>
        {PRIORITIES.map((p) => (
          <option key={p.value} value={p.value}>
            {p.label}
          </option>
        ))}
      </select>
      <select
        aria-label="Filter by assignee"
        className={selectClass}
        value={filters.assignee ?? ''}
        onChange={(e) => set({ assignee: e.target.value || undefined })}
      >
        <option value="">All assignees</option>
        <option value={UNASSIGNED}>Unassigned</option>
        {members.map((m) => (
          <option key={m.user_id} value={m.user_id}>
            {m.full_name}
          </option>
        ))}
      </select>
      <TagFilter
        teamId={teamId}
        className={selectClass}
        value={filters.tags ?? []}
        onChange={(tags) => set({ tags: tags.length > 0 ? tags : undefined })}
      />
      {canSeeDeleted && (
        <label className="ml-1 inline-flex items-center gap-2 text-sm text-muted-foreground">
          <input
            type="checkbox"
            className="size-4 accent-primary"
            checked={!!filters.deleted}
            onChange={(e) => set({ deleted: e.target.checked || undefined })}
          />
          Deleted only
        </label>
      )}
      {hasFilters(filters) && (
        <Button variant="ghost" size="sm" onClick={() => onChange(NO_FILTERS)}>
          Clear filters
        </Button>
      )}
    </div>
  )
}
