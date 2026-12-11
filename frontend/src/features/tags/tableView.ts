import type { ActiveFilter, SortDirection, TagSort } from '@/api/generated'

/** How many rows "Load more" adds, and the most the table ever shows. */
export const PAGE_SIZE = 25
export const MAX_ROWS = 100

export const SORTS: readonly TagSort[] = ['name', 'active']
export const STATES: readonly ActiveFilter[] = ['all', 'active', 'inactive']

/** The longest search the server accepts. */
export const SEARCH_MAX = 200

/** What the address says about the table: `?search=bug&state=inactive&sort=active&dir=desc`. */
export interface TableView {
  search: string
  state: ActiveFilter
  sort: TagSort
  dir: SortDirection
  rows: number
}

/** With nothing in the address the table shows every tag, by name from A to Z. */
const DEFAULT_VIEW: TableView = {
  search: '',
  state: 'all',
  sort: 'name',
  dir: 'asc',
  rows: PAGE_SIZE,
}

const isDefaultOrder = (view: TableView) =>
  view.sort === DEFAULT_VIEW.sort && view.dir === DEFAULT_VIEW.dir

const isSort = (value: string | null): value is TagSort => SORTS.includes(value as TagSort)
const isState = (value: string | null): value is ActiveFilter =>
  STATES.includes(value as ActiveFilter)

/** Whole pages only, 25 to 100; anything else in the address is read as the first page. */
function parseRows(value: string | null): number {
  const rows = Number(value)
  if (!Number.isInteger(rows) || rows < 1) return PAGE_SIZE
  return Math.min(MAX_ROWS, Math.ceil(rows / PAGE_SIZE) * PAGE_SIZE)
}

/** Values the server would reject are read as not set, so a bad address still shows tags. */
export function parseTableView(params: URLSearchParams): TableView {
  const sort = params.get('sort')
  const state = params.get('state')
  const view = {
    ...DEFAULT_VIEW,
    search: (params.get('search') ?? '').trim().slice(0, SEARCH_MAX),
    state: isState(state) ? state : DEFAULT_VIEW.state,
    rows: parseRows(params.get('rows')),
  }
  if (!isSort(sort)) return view
  return { ...view, sort, dir: params.get('dir') === 'desc' ? 'desc' : 'asc' }
}

/** Defaults stay out of the address; a bare one is the default view. */
export function toSearchParams(view: TableView): URLSearchParams {
  const params = new URLSearchParams()
  if (view.search) params.set('search', view.search)
  if (view.state !== DEFAULT_VIEW.state) params.set('state', view.state)
  if (!isDefaultOrder(view)) {
    params.set('sort', view.sort)
    params.set('dir', view.dir)
  }
  if (view.rows > PAGE_SIZE) params.set('rows', String(view.rows))
  return params
}

/**
 * Another column starts ascending. The same column goes ascending, then descending, then back to
 * the default order; the name column is already the default ascending, so it just flips.
 */
export function afterHeaderClick(view: TableView, column: TagSort): TableView {
  const first = { search: view.search, state: view.state, rows: PAGE_SIZE }
  if (view.sort !== column) return { ...first, sort: column, dir: 'asc' }
  if (view.dir === 'asc') return { ...first, sort: column, dir: 'desc' }
  return { ...DEFAULT_VIEW, ...first }
}

/** A different search starts again from the first page, in the same order. */
export function withSearch(view: TableView, search: string): TableView {
  return { ...view, search, rows: PAGE_SIZE }
}

/** Another state starts again from the first page, in the same order. */
export function withState(view: TableView, state: ActiveFilter): TableView {
  return { ...view, state, rows: PAGE_SIZE }
}

export function withMoreRows(view: TableView): TableView {
  return { ...view, rows: Math.min(MAX_ROWS, view.rows + PAGE_SIZE) }
}
