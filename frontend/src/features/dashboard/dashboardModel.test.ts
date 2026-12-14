import { describe, expect, it } from 'vitest'
import {
  daysFrom,
  duePhrase,
  isAtWipLimit,
  isLate,
  joinParts,
  localToday,
  stripDays,
  summaryParts,
} from './dashboardModel'

const TODAY = '2027-03-15' // a Monday

describe('dashboardModel', () => {
  it('takes today from the local calendar', () => {
    expect(localToday(new Date(2027, 2, 5, 23, 30))).toBe('2027-03-05')
  })

  it('counts whole days, across a daylight-saving change', () => {
    expect(daysFrom('2027-03-13', '2027-03-15')).toBe(2)
    expect(daysFrom('2027-03-15', '2027-03-13')).toBe(-2)
  })

  it('lays out the strip from today, across a month end', () => {
    const days = stripDays('2027-03-25')
    expect(days).toHaveLength(14)
    expect(days[0]).toBe('2027-03-25')
    expect(days[7]).toBe('2027-04-01')
  })

  it('says when a task is due the way people say it', () => {
    expect(duePhrase(null, TODAY)).toBeNull()
    expect(duePhrase('2027-03-12', TODAY)).toBe('3 days late')
    expect(duePhrase('2027-03-14', TODAY)).toBe('1 day late')
    expect(duePhrase(TODAY, TODAY)).toBe('Today')
    expect(duePhrase('2027-03-16', TODAY)).toBe('Tomorrow')
    expect(duePhrase('2027-03-18', TODAY)).toBe(
      new Date(2027, 2, 18).toLocaleDateString(undefined, { weekday: 'long' }),
    )
    expect(duePhrase('2027-04-02', TODAY)).toBe(
      new Date(2027, 3, 2).toLocaleDateString(undefined, { month: 'short', day: 'numeric' }),
    )
  })

  it('is late only before today', () => {
    expect(isLate('2027-03-14', TODAY)).toBe(true)
    expect(isLate(TODAY, TODAY)).toBe(false)
    expect(isLate(null, TODAY)).toBe(false)
  })

  it('leaves zero counts out of the summary', () => {
    expect(summaryParts({ overdue: 2, dueSoon: 0, inProgress: 1, upNext: 0 })).toEqual([
      { id: 'overdue', text: '2 overdue' },
      { id: 'inProgress', text: '1 more in progress' },
    ])
  })

  it('joins parts as a sentence', () => {
    expect(joinParts(['a'])).toEqual(['a'])
    expect(joinParts(['a', 'b'])).toEqual(['a', ' and ', 'b'])
    expect(joinParts(['a', 'b', 'c'])).toEqual(['a', ', ', 'b', ' and ', 'c'])
  })

  it('is at the WIP limit only with a limit', () => {
    expect(isAtWipLimit(3, 3)).toBe(true)
    expect(isAtWipLimit(2, 3)).toBe(false)
    expect(isAtWipLimit(9, null)).toBe(false)
  })
})
