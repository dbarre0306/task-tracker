import { describe, expect, it } from 'vitest'
import { createTeamSchema } from './schemas'
import { slugify } from './slug'

describe('slugify', () => {
  it.each([
    ['Acme Corp', 'acme-corp'],
    ['  Acme   Corp  ', 'acme-corp'],
    ['Café Déjà Vu', 'cafe-deja-vu'],
    ['R&D / Ops!', 'r-d-ops'],
    ['--a--b--', 'a-b'],
    ['', ''],
    ['!!!', ''],
  ])('%j -> %j', (input, expected) => {
    expect(slugify(input)).toBe(expected)
  })

  it('caps at 40 chars without a trailing hyphen', () => {
    const out = slugify('a'.repeat(39) + ' b')
    expect(out).toHaveLength(39)
    expect(out.endsWith('-')).toBe(false)
  })
})

describe('createTeamSchema', () => {
  const ok = { name: 'Acme', slug: 'acme' }

  it('accepts valid values and trims the name', () => {
    expect(createTeamSchema.parse({ name: '  Acme  ', slug: 'acme' })).toEqual(ok)
  })

  it('requires a name of at most 80 chars', () => {
    expect(createTeamSchema.safeParse({ ...ok, name: '   ' }).success).toBe(false)
    expect(createTeamSchema.safeParse({ ...ok, name: 'x'.repeat(81) }).success).toBe(false)
    expect(createTeamSchema.safeParse({ ...ok, name: 'x'.repeat(80) }).success).toBe(true)
  })

  it.each(['ab', 'a'.repeat(41), 'Acme', 'a_b', '-abc', 'abc-', 'a--b', 'a b'])(
    'rejects slug %j',
    (slug) => {
      expect(createTeamSchema.safeParse({ ...ok, slug }).success).toBe(false)
    },
  )

  it.each(['abc', 'a-b', 'a1-b2-c3', 'a'.repeat(40)])('accepts slug %j', (slug) => {
    expect(createTeamSchema.safeParse({ ...ok, slug }).success).toBe(true)
  })
})
