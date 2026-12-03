import type { ProjectSort, SortDirection } from '@/api/generated'

/** How many rows "Load more" adds, and the most the table ever shows. */
export const PAGE_SIZE = 25
export const MAX_ROWS = 100

export const SORTS: readonly ProjectSort[] = ['key', 'name']

/** The longest search the server accepts. */
export const SEARCH_MAX = 200

/** What the address says about the table: `?search=web&sort=name&dir=desc&rows=50`. */
export interface TableView {
  search: string
  sort: ProjectSort
  dir: SortDirection
  rows: number
}

/** With nothing in the address the table shows every project, by ID from A to Z. */
const DEFAULT_VIEW: TableView = { search: '', sort: 'key', dir: 'asc', rows: PAGE_SIZE }

const isDefaultOrder = (view: TableView) =>
  view.sort === DEFAULT_VIEW.sort && view.dir === DEFAULT_VIEW.dir

const isSort = (value: string | null): value is ProjectSort => SORTS.includes(value as ProjectSort)

/** Whole pages only, 25 to 100; anything else in the address is read as the first page. */
function parseRows(value: string | null): number {
  const rows = Number(value)
  if (!Number.isInteger(rows) || rows < 1) return PAGE_SIZE
  return Math.min(MAX_ROWS, Math.ceil(rows / PAGE_SIZE) * PAGE_SIZE)
}

/** Values the server would reject are read as not set, so a bad address still shows projects. */
export function parseTableView(params: URLSearchParams): TableView {
  const sort = params.get('sort')
  const search = (params.get('search') ?? '').trim().slice(0, SEARCH_MAX)
  const rows = parseRows(params.get('rows'))
  if (!isSort(sort)) return { ...DEFAULT_VIEW, search, rows }
  return { search, sort, dir: params.get('dir') === 'desc' ? 'desc' : 'asc', rows }
}

/** An empty search and the default order stay out of the address; a bare one is the default. */
export function toSearchParams(view: TableView): URLSearchParams {
  const params = new URLSearchParams()
  if (view.search) params.set('search', view.search)
  if (!isDefaultOrder(view)) {
    params.set('sort', view.sort)
    params.set('dir', view.dir)
  }
  if (view.rows > PAGE_SIZE) params.set('rows', String(view.rows))
  return params
}

/**
 * Another column starts ascending. The same column goes ascending, then descending, then back to
 * the default order; the ID column is already the default ascending, so it just flips.
 */
export function afterHeaderClick(view: TableView, column: ProjectSort): TableView {
  const first = { search: view.search, rows: PAGE_SIZE }
  if (view.sort !== column) return { ...first, sort: column, dir: 'asc' }
  if (view.dir === 'asc') return { ...first, sort: column, dir: 'desc' }
  return { ...DEFAULT_VIEW, ...first }
}

/** A different search starts again from the first page, in the same order. */
export function withSearch(view: TableView, search: string): TableView {
  return { ...view, search, rows: PAGE_SIZE }
}

export function withMoreRows(view: TableView): TableView {
  return { ...view, rows: Math.min(MAX_ROWS, view.rows + PAGE_SIZE) }
}
