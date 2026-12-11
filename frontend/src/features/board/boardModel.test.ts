import { describe, expect, it } from 'vitest'
import type { BoardCardOut, TaskStatus } from '@/api/generated'
import { isMove, isOrderedByHand, moveCard, moveOnBoard, placeOf, toColumns } from './boardModel'

const card = (number: number, status: TaskStatus, position: number): BoardCardOut => ({
  id: `t${number}`,
  number,
  key: `API-${number}`,
  title: `Task ${number}`,
  status,
  priority: 'medium',
  position,
  finished_at: null,
  assignee: null,
  due_date: null,
  tags: [],
})

/** A done or cancelled card, finished at `finishedAt`; such cards have no position. */
const finished = (number: number, status: TaskStatus, finishedAt: string): BoardCardOut => ({
  ...card(number, status, 0),
  position: null,
  finished_at: finishedAt,
})

const NOW = new Date('2027-03-01T12:00:00Z')

const board = [
  card(1, 'todo', 0),
  card(2, 'todo', 1),
  card(3, 'todo', 2),
  card(4, 'in_progress', 0),
]

describe('the board model', () => {
  it('groups cards into every status column in position order', () => {
    expect(toColumns([card(2, 'todo', 1), card(1, 'todo', 0)])).toEqual({
      todo: ['t1', 't2'],
      in_progress: [],
      done: [],
      cancelled: [],
    })
  })

  it('shows the latest finished first in done and cancelled', () => {
    const columns = toColumns([
      finished(1, 'done', '2027-03-01T09:00:00Z'),
      finished(2, 'done', '2027-03-01T11:00:00Z'),
      finished(3, 'cancelled', '2027-02-01T09:00:00Z'),
      finished(4, 'cancelled', '2027-02-02T09:00:00Z'),
    ])
    expect(columns.done).toEqual(['t2', 't1'])
    expect(columns.cancelled).toEqual(['t4', 't3'])
    expect(
      ['todo', 'in_progress', 'done', 'cancelled'].map((s) => isOrderedByHand(s as TaskStatus)),
    ).toEqual([true, true, false, false])
  })

  it('puts a card moved to done at the top, whatever the index, with no position', () => {
    const cards = [...board, finished(5, 'done', '2027-02-28T09:00:00Z')]
    const moved = moveCard(cards, 't2', 'done', 1, NOW)
    expect(toColumns(moved).done).toEqual(['t2', 't5'])
    expect(toColumns(moved).todo).toEqual(['t1', 't3'])
    const t2 = moved.find((c) => c.id === 't2')
    expect([t2?.position, t2?.finished_at]).toEqual([null, NOW.toISOString()])
    expect(moved.find((c) => c.id === 't3')?.position).toBe(1)
  })

  it('reopening a finished card places it and clears when it was finished', () => {
    const cards = [...board, finished(5, 'done', '2027-02-28T09:00:00Z')]
    const moved = moveCard(cards, 't5', 'todo', 1, NOW)
    expect(toColumns(moved).todo).toEqual(['t1', 't5', 't2', 't3'])
    const t5 = moved.find((c) => c.id === 't5')
    expect([t5?.position, t5?.finished_at]).toEqual([1, null])
  })

  it('does not reorder within done or cancelled', () => {
    const cards = [finished(1, 'done', '2027-03-01T09:00:00Z'), finished(2, 'done', '2027-02-01')]
    expect(moveCard(cards, 't1', 'done', 1, NOW)).toBe(cards)
    expect(isMove({ status: 'done', index: 0 }, { status: 'done', index: 1 })).toBe(false)
  })

  it('reorders within a column, renumbering it', () => {
    const moved = moveCard(board, 't1', 'todo', 2)
    expect(toColumns(moved).todo).toEqual(['t2', 't3', 't1'])
    expect(moved.filter((c) => c.status === 'todo').map((c) => c.position)).toEqual([2, 0, 1])
  })

  it('moves across columns, closing the gap and clamping the index', () => {
    const moved = moveCard(board, 't2', 'in_progress', 9)
    const columns = toColumns(moved)
    expect(columns.todo).toEqual(['t1', 't3'])
    expect(columns.in_progress).toEqual(['t4', 't2'])
    expect(moved.find((c) => c.id === 't3')?.position).toBe(1)
  })

  it('knows where a task is and whether a drag moved it', () => {
    const columns = toColumns(board)
    expect(placeOf(columns, 't3')).toEqual({ status: 'todo', index: 2 })
    expect(placeOf(columns, 'nope')).toBeUndefined()
    expect(isMove({ status: 'todo', index: 1 }, { status: 'todo', index: 1 })).toBe(false)
    expect(isMove({ status: 'todo', index: 1 }, { status: 'done', index: 1 })).toBe(true)
  })

  it('moves the task count from its column to the new one', () => {
    const columns = [
      { status: 'todo' as const, total: 30, older: 0 },
      { status: 'in_progress' as const, total: 1, older: 0 },
      { status: 'done' as const, total: 0, older: 4 },
      { status: 'cancelled' as const, total: 0, older: 0 },
    ]
    const across = moveOnBoard({ tasks: board, columns }, 't1', 'done', 0)
    expect(across.columns.map((c) => c.total)).toEqual([29, 1, 1, 0])
    expect(across.columns[2].older).toBe(4)
    const within = moveOnBoard({ tasks: board, columns }, 't1', 'todo', 2)
    expect(within.columns).toBe(columns)
  })
})
