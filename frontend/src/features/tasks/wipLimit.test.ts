import { describe, expect, it } from 'vitest'
import { wipLimitMessage } from './wipLimit'

const refused = (details: unknown, message = 'Server says no.') => ({
  status: 409,
  data: { ok: false, error: 'wip_limit_exceeded', message, details },
})

describe('wipLimitMessage', () => {
  it('says how many tasks the assignee has in progress', () => {
    expect(wipLimitMessage(refused({ wip_limit: 3, in_progress: 3 }))).toBe(
      'The assignee already has 3 tasks in progress, their WIP limit. ' +
        'Finish or hand one over first.',
    )
    expect(wipLimitMessage(refused({ wip_limit: 1, in_progress: 1 }))).toMatch(/has 1 task in/)
  })

  it("falls back to the server's message without details", () => {
    expect(wipLimitMessage(refused(null))).toBe('Server says no.')
  })

  it('is null for any other error', () => {
    expect(wipLimitMessage({ status: 404, data: { error: 'not_found' } })).toBeNull()
    expect(wipLimitMessage({ status: 'FETCH_ERROR' })).toBeNull()
    expect(wipLimitMessage(undefined)).toBeNull()
  })
})
