import type { BoardCardOut, BoardColumnOut, TaskStatus } from '@/api/generated'
import { STATUSES } from '@/features/tasks/schemas'

/** Each status column's task ids, top first. */
export type Columns = Record<TaskStatus, string[]>

/** The board's cards grouped into columns, each in position order (the server sends them so). */
export function toColumns(cards: BoardCardOut[]): Columns {
  const columns = Object.fromEntries(STATUSES.map((s) => [s.value, [] as string[]])) as Columns
  const sorted = [...cards].sort((a, b) => a.position - b.position || a.number - b.number)
  for (const card of sorted) columns[card.status].push(card.id)
  return columns
}

/** Where a task sits on the board: its column and its index in it. */
export interface Place {
  status: TaskStatus
  index: number
}

/** The task's place in `columns`, or undefined if it is not on the board. */
export function placeOf(columns: Columns, taskId: string): Place | undefined {
  for (const s of STATUSES) {
    const index = columns[s.value].indexOf(taskId)
    if (index >= 0) return { status: s.value, index }
  }
  return undefined
}

/** True when a drag ended somewhere other than where the task started. */
export function isMove(from: Place | undefined, to: Place | undefined): to is Place {
  return !!from && !!to && (from.status !== to.status || from.index !== to.index)
}

/**
 * The cards after moving one to `index` in the `status` column, as `tasks.move` does it: the
 * index is clamped to the column, and the source and target columns are renumbered 0, 1, 2, ...
 */
export function moveCard(
  cards: BoardCardOut[],
  taskId: string,
  status: TaskStatus,
  index: number,
): BoardCardOut[] {
  const columns = toColumns(cards)
  const from = placeOf(columns, taskId)
  if (!from) return cards
  columns[from.status].splice(from.index, 1)
  const target = columns[status]
  target.splice(Math.max(0, Math.min(index, target.length)), 0, taskId)
  const placed = new Map<string, Place>()
  for (const s of [from.status, status]) {
    columns[s].forEach((id, i) => placed.set(id, { status: s, index: i }))
  }
  return cards.map((card) => {
    const place = placed.get(card.id)
    return place ? { ...card, status: place.status, position: place.index } : card
  })
}

/** A board as `tasks.board` sends it: the cards shown, and each column's counts. */
export interface BoardData {
  tasks: BoardCardOut[]
  columns: BoardColumnOut[]
}

/** The board after a move: the cards as `moveCard` places them, and the count of tasks in each
 * column moved from the source column to the target when the card changes columns. */
export function moveOnBoard(
  board: BoardData,
  taskId: string,
  status: TaskStatus,
  index: number,
): BoardData {
  const from = board.tasks.find((c) => c.id === taskId)?.status
  const tasks = moveCard(board.tasks, taskId, status, index)
  if (!from || from === status) return { ...board, tasks }
  const columns = board.columns.map((c) => {
    if (c.status === from) return { ...c, total: c.total - 1 }
    if (c.status === status) return { ...c, total: c.total + 1 }
    return c
  })
  return { ...board, tasks, columns }
}
