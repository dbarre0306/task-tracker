import { describe, expect, it } from 'vitest'
import { hasFilters, NO_FILTERS, parseTableView, TAGS_MAX, toSearchParams } from './tableView'

const A = '00000000-0000-4000-8000-00000000000a'
const B = '00000000-0000-4000-8000-00000000000b'
const parse = (query: string) => parseTableView(new URLSearchParams(query), false)

describe('the tag filter in the address', () => {
  it('reads each tag once, ignoring values that are not ids', () => {
    expect(parse(`tag=${A}&tag=${B}&tag=${A}&tag=nope`).filters.tags).toEqual([A, B])
  })

  it('leaves the filter unset when no tag is given', () => {
    expect(parse('').filters).toEqual(NO_FILTERS)
    expect(hasFilters(parse('').filters)).toBe(false)
    expect(hasFilters(parse(`tag=${A}`).filters)).toBe(true)
  })

  it(`keeps at most ${TAGS_MAX} tags, as the server does`, () => {
    const many = Array.from(
      { length: TAGS_MAX + 5 },
      (_, i) => `00000000-0000-4000-8000-${String(i).padStart(12, '0')}`,
    )
    expect(parse(many.map((id) => `tag=${id}`).join('&')).filters.tags).toHaveLength(TAGS_MAX)
  })

  it('writes a repeated tag parameter that reads back the same', () => {
    const view = parse(`status=todo&tag=${A}&tag=${B}`)
    const written = toSearchParams(view)
    expect(written.getAll('tag')).toEqual([A, B])
    expect(parse(written.toString())).toEqual(view)
  })
})
