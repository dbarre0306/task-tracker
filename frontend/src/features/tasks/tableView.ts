import type { Priority, SortDirection, TaskSort, TaskStatus } from '@/api/generated'
import { PRIORITIES, STATUSES } from './schemas'

/** How many rows "Load more" adds, and the most the table ever shows. */
export const PAGE_SIZE = 25
export const MAX_ROWS = 100

export const SORTS: readonly TaskSort[] = [
  'key',
  'title',
  'assignee',
  'status',
  'priority',
  'due_date',
]

/** The `assignee` filter value for tasks nobody is assigned to. */
export const UNASSIGNED = 'unassigned'

/** The longest search the server accepts. */
export const SEARCH_MAX = 200

/** The most tags the server filters by at once. */
export const TAGS_MAX = 50

/** Which tasks the table shows; an unset filter lets every task through. */
export interface TaskFilters {
  search: string
  status?: TaskStatus
  priority?: Priority
  /** A user id, or `UNASSIGNED`. */
  assignee?: string
  /** Tag ids: tasks with any of them. Unset (rather than empty) when none are picked. */
  tags?: string[]
  /** List only the deleted tasks instead of the live ones (owners only). */
  deleted?: boolean
}

/**
 * What the address says about the table:
 * `?search=login&status=todo&priority=high&assignee=<id>&tag=<id>&tag=<id>&deleted=true
 * &sort=title&dir=asc&rows=50`.
 */
export interface TableView {
  filters: TaskFilters
  sort: TaskSort
  dir: SortDirection
  rows: number
}

export const NO_FILTERS: TaskFilters = { search: '' }

/** With nothing in the address the table shows every task, sorted by key, newest first. */
const DEFAULT_VIEW: TableView = { filters: NO_FILTERS, sort: 'key', dir: 'desc', rows: PAGE_SIZE }

const isDefaultOrder = (view: TableView) =>
  view.sort === DEFAULT_VIEW.sort && view.dir === DEFAULT_VIEW.dir

const isSort = (value: string | null): value is TaskSort => SORTS.includes(value as TaskSort)

const isStatus = (value: string | null): value is TaskStatus =>
  STATUSES.some((s) => s.value === value)

const isPriority = (value: string | null): value is Priority =>
  PRIORITIES.some((p) => p.value === value)

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

const isAssignee = (value: string | null): value is string =>
  value === UNASSIGNED || (value !== null && UUID_PATTERN.test(value))

/** The `tag` ids in the address that look like ids, once each, at most `TAGS_MAX`. */
function parseTags(params: URLSearchParams): string[] {
  const ids = params.getAll('tag').filter((id) => UUID_PATTERN.test(id))
  return [...new Set(ids)].slice(0, TAGS_MAX)
}

export const hasFilters = (filters: TaskFilters) =>
  filters.search !== '' ||
  !!filters.status ||
  !!filters.priority ||
  !!filters.assignee ||
  !!filters.tags?.length ||
  !!filters.deleted

/**
 * Filters the server would reject are read as not set, so a bad address still shows tasks; that
 * includes the deleted tasks for someone who may not see them.
 */
function parseFilters(params: URLSearchParams, canSeeDeleted: boolean): TaskFilters {
  const status = params.get('status')
  const priority = params.get('priority')
  const assignee = params.get('assignee')
  const tags = parseTags(params)
  return {
    search: (params.get('search') ?? '').trim().slice(0, SEARCH_MAX),
    ...(isStatus(status) && { status }),
    ...(isPriority(priority) && { priority }),
    ...(isAssignee(assignee) && { assignee }),
    ...(tags.length > 0 && { tags }),
    ...(canSeeDeleted && params.get('deleted') === 'true' && { deleted: true }),
  }
}

/** Whole pages only, 25 to 100; anything else in the address is read as the first page. */
function parseRows(value: string | null): number {
  const rows = Number(value)
  if (!Number.isInteger(rows) || rows < 1) return PAGE_SIZE
  return Math.min(MAX_ROWS, Math.ceil(rows / PAGE_SIZE) * PAGE_SIZE)
}

export function parseTableView(params: URLSearchParams, canSeeDeleted: boolean): TableView {
  const sort = params.get('sort')
  const filters = parseFilters(params, canSeeDeleted)
  const rows = parseRows(params.get('rows'))
  if (!isSort(sort)) return { ...DEFAULT_VIEW, filters, rows }
  return { filters, sort, dir: params.get('dir') === 'desc' ? 'desc' : 'asc', rows }
}

/** Unset filters and the default order stay out of the address; a bare one is the default. */
export function toSearchParams(view: TableView): URLSearchParams {
  const params = new URLSearchParams()
  const { search, status, priority, assignee, tags, deleted } = view.filters
  if (search) params.set('search', search)
  if (status) params.set('status', status)
  if (priority) params.set('priority', priority)
  if (assignee) params.set('assignee', assignee)
  for (const tag of tags ?? []) params.append('tag', tag)
  if (deleted) params.set('deleted', 'true')
  if (!isDefaultOrder(view)) {
    params.set('sort', view.sort)
    params.set('dir', view.dir)
  }
  if (view.rows > PAGE_SIZE) params.set('rows', String(view.rows))
  return params
}

/**
 * Another column starts ascending. The same column goes ascending, then descending, then back to
 * the default order; the key column is already the default descending, so it just flips.
 */
export function afterHeaderClick(view: TableView, column: TaskSort): TableView {
  const first = { filters: view.filters, rows: PAGE_SIZE }
  if (view.sort !== column) return { ...first, sort: column, dir: 'asc' }
  if (view.dir === 'asc') return { ...first, sort: column, dir: 'desc' }
  if (column === 'key') return { ...first, sort: 'key', dir: 'asc' }
  return { ...DEFAULT_VIEW, ...first }
}

/** A different set of tasks starts again from the first page, in the same order. */
export function withFilters(view: TableView, filters: TaskFilters): TableView {
  return { ...view, filters, rows: PAGE_SIZE }
}

export function withMoreRows(view: TableView): TableView {
  return { ...view, rows: Math.min(MAX_ROWS, view.rows + PAGE_SIZE) }
}
