import type { TaskStatus } from '@/api/generated'

/** How many days ahead a due date counts as "due soon" (today included). */
export const DUE_SOON_DAYS = 3

export type DueState = 'overdue' | 'soon'

export interface DueTask {
  status: TaskStatus
  /** An ISO date (yyyy-mm-dd), or null for none. */
  due_date: string | null
  /** Left out where only live tasks are shown (the detail sheet). */
  deleted_at?: string | null
}

/** Done, cancelled and deleted tasks have no deadline left to miss. */
function isStillOpen(task: DueTask): boolean {
  return !task.deleted_at && task.status !== 'done' && task.status !== 'cancelled'
}

/** Local midnight of a yyyy-mm-dd date, so the day doesn't shift with the time zone. */
function localDay(isoDate: string): Date {
  return new Date(`${isoDate}T00:00:00`)
}

function daysBetween(from: Date, to: Date): number {
  const start = new Date(from.getFullYear(), from.getMonth(), from.getDate())
  // Round, not floor: a daylight-saving day is 23 or 25 hours long.
  return Math.round((to.getTime() - start.getTime()) / 86_400_000)
}

/**
 * Whether an open task's due date has passed ('overdue') or falls within the next
 * `DUE_SOON_DAYS` days, today included ('soon'); null otherwise.
 */
export function dueStateOf(task: DueTask, now: Date = new Date()): DueState | null {
  if (!task.due_date || !isStillOpen(task)) return null
  const daysLeft = daysBetween(now, localDay(task.due_date))
  if (daysLeft < 0) return 'overdue'
  if (daysLeft < DUE_SOON_DAYS) return 'soon'
  return null
}
