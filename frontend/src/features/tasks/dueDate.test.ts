import { describe, expect, it } from 'vitest'
import { dueStateOf } from './dueDate'

// Wednesday 10 June 2026, mid-afternoon local time.
const now = new Date(2026, 5, 10, 15, 30)
const open = { status: 'todo' as const, deleted_at: null }

describe('dueStateOf', () => {
  it.each([
    ['2026-06-09', 'overdue'],
    ['2026-01-01', 'overdue'],
    ['2026-06-10', 'soon'],
    ['2026-06-11', 'soon'],
    ['2026-06-12', 'soon'],
    ['2026-06-13', null],
    ['2027-06-10', null],
  ])('a task due %s is %s', (dueDate, state) => {
    expect(dueStateOf({ ...open, due_date: dueDate }, now)).toBe(state)
  })

  it('has no state without a due date', () => {
    expect(dueStateOf({ ...open, due_date: null }, now)).toBeNull()
  })

  it('counts an in-progress task like a to-do one', () => {
    expect(dueStateOf({ ...open, status: 'in_progress', due_date: '2026-06-01' }, now)).toBe(
      'overdue',
    )
  })

  it.each(['done', 'cancelled'] as const)('ignores a %s task', (status) => {
    expect(dueStateOf({ ...open, status, due_date: '2026-06-01' }, now)).toBeNull()
  })

  it('ignores a deleted task', () => {
    const deleted = { ...open, deleted_at: '2026-06-02T10:00:00Z', due_date: '2026-06-01' }
    expect(dueStateOf(deleted, now)).toBeNull()
  })

  it('treats a due date of today as due soon at any hour', () => {
    const task = { ...open, due_date: '2026-06-10' }
    expect(dueStateOf(task, new Date(2026, 5, 10, 0, 0))).toBe('soon')
    expect(dueStateOf(task, new Date(2026, 5, 10, 23, 59))).toBe('soon')
  })
})
