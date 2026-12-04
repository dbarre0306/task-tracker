import type { BoardCardOut, BoardColumnOut, TaskStatus } from '@/api/generated'
import { STATUSES } from '@/features/tasks/schemas'

/** Each status column's task ids, top first. */
export type Columns = Record<TaskStatus, string[]>

/**
 * True for a column whose cards stay where they are dragged (to do, in progress). Done and
 * cancelled are a record of finished work: they show the latest finished first.
 */
export function isOrderedByHand(status: TaskStatus): boolean {
  return status !== 'done' && status !== 'cancelled'
}

/** Board order within a column, as tasks.board sends it: by position in an open column, latest
 * finished first in done and cancelled; then by number. */
function compareInColumn(a: BoardCardOut, b: BoardCardOut): number {
  const byPlace = isOrderedByHand(a.status)
    ? (a.position ?? 0) - (b.position ?? 0)
    : (b.finished_at ?? '').localeCompare(a.finished_at ?? '')
  return byPlace || a.number - b.number
}

/** The board's cards grouped into every status column, each in board order. */
export function toColumns(cards: BoardCardOut[]): Columns {
  const columns = Object.fromEntries(STATUSES.map((s) => [s.value, [] as string[]])) as Columns
  const sorted = [...cards].sort(
    (a, b) => a.status.localeCompare(b.status) || compareInColumn(a, b),
  )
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

/**
 * True when a drag ended somewhere other than where the task started. Within done or cancelled
 * nothing moves: those columns keep the latest finished first.
 */
export function isMove(from: Place | undefined, to: Place | undefined): to is Place {
  if (!from || !to) return false
  if (from.status !== to.status) return true
  return isOrderedByHand(to.status) && from.index !== to.index
}

/**
 * The cards after moving one to `index` in the `status` column, as `tasks.move` does it. In an
 * open column the index is clamped to the column, and the open columns it touches are renumbered
 * 0, 1, 2, ... Done and cancelled ignore the index: the card gets no position and, finished
 * `now`, goes to the top. A move within done or cancelled changes nothing.
 */
export function moveCard(
  cards: BoardCardOut[],
  taskId: string,
  status: TaskStatus,
  index: number,
  now: Date = new Date(),
): BoardCardOut[] {
  const columns = toColumns(cards)
  const from = placeOf(columns, taskId)
  if (!from || !isMove(from, { status, index })) return cards
  columns[from.status].splice(from.index, 1)
  const target = columns[status]
  target.splice(Math.max(0, Math.min(index, target.length)), 0, taskId)
  const positions = new Map<string, number>()
  for (const s of [from.status, status].filter(isOrderedByHand)) {
    columns[s].forEach((id, i) => positions.set(id, i))
  }
  return cards.map((card) => {
    const position = positions.get(card.id)
    if (card.id !== taskId) return position === undefined ? card : { ...card, position }
    // A move within done or cancelled returned early, so a finished column here is a new one.
    const finishedAt = isOrderedByHand(status) ? null : now.toISOString()
    return { ...card, status, position: position ?? null, finished_at: finishedAt }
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
