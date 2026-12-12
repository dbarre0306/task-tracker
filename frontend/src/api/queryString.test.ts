import { describe, expect, it } from 'vitest'
import { toQueryString } from './queryString'

describe('toQueryString', () => {
  it('repeats the key for each item of a list', () => {
    expect(toQueryString({ project_id: 'p', tags: ['a', 'b'] })).toBe('project_id=p&tags=a&tags=b')
  })

  it('leaves out undefined values and empty lists, and keeps false and 0', () => {
    expect(toQueryString({ a: undefined, tags: [], deleted: false, limit: 0 })).toBe(
      'deleted=false&limit=0',
    )
  })
})
