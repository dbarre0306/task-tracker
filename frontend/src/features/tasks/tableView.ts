import type { SortDirection, TaskSort } from '@/api/generated'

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

/** What the address says about the table: `?sort=title&dir=asc&rows=50`. */
export interface TableView {
  sort: TaskSort
  dir: SortDirection
  rows: number
}

/** With nothing in the address the table is sorted by key, newest first. */
const DEFAULT_VIEW: TableView = { sort: 'key', dir: 'desc', rows: PAGE_SIZE }

const isDefaultOrder = (view: TableView) =>
  view.sort === DEFAULT_VIEW.sort && view.dir === DEFAULT_VIEW.dir

const isSort = (value: string | null): value is TaskSort => SORTS.includes(value as TaskSort)

/** Whole pages only, 25 to 100; anything else in the address is read as the first page. */
function parseRows(value: string | null): number {
  const rows = Number(value)
  if (!Number.isInteger(rows) || rows < 1) return PAGE_SIZE
  return Math.min(MAX_ROWS, Math.ceil(rows / PAGE_SIZE) * PAGE_SIZE)
}

export function parseTableView(params: URLSearchParams): TableView {
  const sort = params.get('sort')
  const rows = parseRows(params.get('rows'))
  if (!isSort(sort)) return { ...DEFAULT_VIEW, rows }
  return { sort, dir: params.get('dir') === 'desc' ? 'desc' : 'asc', rows }
}

/** The default order stays out of the address, so a bare address means the default. */
export function toSearchParams(view: TableView): URLSearchParams {
  const params = new URLSearchParams()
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
  const first = PAGE_SIZE
  if (view.sort !== column) return { sort: column, dir: 'asc', rows: first }
  if (view.dir === 'asc') return { sort: column, dir: 'desc', rows: first }
  if (column === 'key') return { sort: 'key', dir: 'asc', rows: first }
  return { ...DEFAULT_VIEW, rows: first }
}

export function withMoreRows(view: TableView): TableView {
  return { ...view, rows: Math.min(MAX_ROWS, view.rows + PAGE_SIZE) }
}
