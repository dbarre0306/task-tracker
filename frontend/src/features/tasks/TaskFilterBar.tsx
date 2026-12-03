import { useEffect, useRef, useState } from 'react'
import { useOrgsListMembersQuery } from '@/api/enhanced'
import type { Priority, TaskStatus } from '@/api/generated'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { PRIORITIES, STATUSES } from './schemas'
import { NO_FILTERS, SEARCH_MAX, UNASSIGNED, hasFilters, type TaskFilters } from './tableView'

/** How long typing pauses before the search goes into the address. */
export const SEARCH_DELAY_MS = 300

const selectClass =
  'h-9 rounded-lg border border-input bg-surface px-2.5 text-sm outline-none ' +
  'focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50'

interface Props {
  orgId: string
  /** Offer the "Deleted only" toggle (owners only). */
  canSeeDeleted: boolean
  filters: TaskFilters
  /** `typing` is set for search keystrokes, so they replace the address instead of piling up. */
  onChange: (filters: TaskFilters, typing?: boolean) => void
}

/** The search box and the status, priority and assignee filters above the task table. */
export function TaskFilterBar({ orgId, canSeeDeleted, filters, onChange }: Props) {
  const { data } = useOrgsListMembersQuery({ orgId })
  const members = [...(data?.members ?? [])].sort((a, b) => a.full_name.localeCompare(b.full_name))
  const set = (changed: Partial<TaskFilters>) => onChange({ ...filters, ...changed })

  return (
    <div role="search" className="flex flex-wrap items-center gap-2">
      <SearchBox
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

interface SearchProps {
  /** The search in the address. */
  search: string
  onSearch: (search: string) => void
}

/** A search box that applies what is typed once typing pauses. */
function SearchBox({ search, onSearch }: SearchProps) {
  const [draft, setDraft] = useState(search)
  const [applied, setApplied] = useState(search)
  // The address changed by itself (Clear filters, back button): show its search. A change that
  // is just this box's own typing, trimmed, leaves the draft alone so a trailing space survives.
  if (search !== applied) {
    setApplied(search)
    if (search !== draft.trim()) setDraft(search)
  }

  // The latest callback, so a re-render (new data, say) neither restarts the wait nor applies
  // the search on top of filters that have since changed.
  const onSearchRef = useRef(onSearch)
  useEffect(() => {
    onSearchRef.current = onSearch
  })

  useEffect(() => {
    const next = draft.trim()
    if (next === search) return
    const timer = setTimeout(() => onSearchRef.current(next), SEARCH_DELAY_MS)
    return () => clearTimeout(timer)
  }, [draft, search])

  return (
    <Input
      type="search"
      aria-label="Search tasks"
      placeholder="Search key, title or description"
      className="w-72 max-w-full"
      maxLength={SEARCH_MAX}
      value={draft}
      onChange={(e) => setDraft(e.target.value)}
    />
  )
}
