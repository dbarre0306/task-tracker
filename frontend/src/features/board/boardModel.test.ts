import { describe, expect, it } from 'vitest'
import type { BoardCardOut, TaskStatus } from '@/api/generated'
import { isMove, moveCard, placeOf, toColumns } from './boardModel'

const card = (number: number, status: TaskStatus, position: number): BoardCardOut => ({
  id: `t${number}`,
  number,
  key: `API-${number}`,
  title: `Task ${number}`,
  status,
  priority: 'medium',
  position,
  assignee: null,
  due_date: null,
})

const board = [
  card(1, 'todo', 0),
  card(2, 'todo', 1),
  card(3, 'todo', 2),
  card(4, 'in_progress', 0),
]

describe('the board model', () => {
  it('groups cards into every status column in position order', () => {
    expect(toColumns([card(2, 'done', 1), card(1, 'done', 0)])).toEqual({
      todo: [],
      in_progress: [],
      done: ['t1', 't2'],
      cancelled: [],
    })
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
})
