import { describe, expect, it } from 'vitest'
import { initials } from './initials'

describe('initials', () => {
  it.each([
    ['Ada Lovelace', 'AL'],
    ['Bob', 'B'],
    ['  grace  brewster murray hopper ', 'GH'],
    ['', '?'],
  ])('%j is %s', (name, expected) => {
    expect(initials(name)).toBe(expected)
  })
})
