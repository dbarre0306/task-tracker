import { describe, expect, it } from 'vitest'
import {
  afterHeaderClick,
  parseTableView,
  toSearchParams,
  withMoreRows,
  withSearch,
  withState,
  type TableView,
} from './tableView'

const view = (overrides: Partial<TableView> = {}): TableView => ({
  search: '',
  state: 'all',
  sort: 'name',
  dir: 'asc',
  rows: 25,
  ...overrides,
})

const parse = (query: string) => parseTableView(new URLSearchParams(query))

describe('tag table view', () => {
  it('reads a bare address as every tag by name, A to Z', () => {
    expect(parse('')).toEqual(view())
    expect(toSearchParams(view()).toString()).toBe('')
  })

  it('round-trips a full view through the address', () => {
    const full = view({ search: 'bug', state: 'inactive', sort: 'active', dir: 'desc', rows: 50 })
    expect(parse(toSearchParams(full).toString())).toEqual(full)
  })

  it('reads values the server would reject as not set', () => {
    expect(parse('state=deleted&sort=color&dir=up&rows=abc')).toEqual(view())
    expect(parse('sort=active&dir=up')).toEqual(view({ sort: 'active', dir: 'asc' }))
    expect(parse('rows=30').rows).toBe(50)
    expect(parse('rows=1000').rows).toBe(100)
  })

  it('cycles a header click through ascending, descending, then the default', () => {
    const asc = afterHeaderClick(view({ state: 'active', rows: 50 }), 'active')
    expect(asc).toEqual(view({ state: 'active', sort: 'active', dir: 'asc' }))
    const desc = afterHeaderClick(asc, 'active')
    expect(desc).toEqual(view({ state: 'active', sort: 'active', dir: 'desc' }))
    expect(afterHeaderClick(desc, 'active')).toEqual(view({ state: 'active' }))
    expect(afterHeaderClick(view(), 'name')).toEqual(view({ dir: 'desc' }))
  })

  it('starts again from the first page on a new search or state', () => {
    const deep = view({ rows: 75, sort: 'active' })
    expect(withSearch(deep, 'bug')).toEqual(view({ search: 'bug', sort: 'active' }))
    expect(withState(deep, 'active')).toEqual(view({ state: 'active', sort: 'active' }))
  })

  it('adds a page at a time, up to 100 rows', () => {
    expect(withMoreRows(view()).rows).toBe(50)
    expect(withMoreRows(view({ rows: 100 })).rows).toBe(100)
  })
})
