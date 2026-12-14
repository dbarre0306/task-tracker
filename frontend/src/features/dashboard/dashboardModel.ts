/** Plain rules for the dashboard: dates on the user's own calendar and the summary sentence. */

/** How far ahead the due-date strip looks, today included (the server sends the same span). */
export const STRIP_DAYS = 14

/** Today on the user's calendar as yyyy-mm-dd: the server's "overdue" uses this day. */
export function localToday(now: Date = new Date()): string {
  return isoDay(now)
}

function isoDay(d: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

/** Local midnight of a yyyy-mm-dd day, so it doesn't shift with the time zone. */
export function localDay(iso: string): Date {
  return new Date(`${iso}T00:00:00`)
}

/** Whole days from `from` to `to` (negative when `to` is earlier). */
export function daysFrom(from: string, to: string): number {
  // Round, not floor: a daylight-saving day is 23 or 25 hours long.
  return Math.round((localDay(to).getTime() - localDay(from).getTime()) / 86_400_000)
}

/** The days of the strip, today first. */
export function stripDays(today: string): string[] {
  const start = localDay(today)
  return Array.from({ length: STRIP_DAYS }, (_, i) =>
    isoDay(new Date(start.getFullYear(), start.getMonth(), start.getDate() + i)),
  )
}

export function isWeekend(iso: string): boolean {
  const day = localDay(iso).getDay()
  return day === 0 || day === 6
}

/**
 * When a task is due, said the way people say it: "3 days late", "Today", "Tomorrow",
 * a weekday within the week, else the date; null when it has none.
 */
export function duePhrase(dueDate: string | null, today: string): string | null {
  if (!dueDate) return null
  const days = daysFrom(today, dueDate)
  if (days < 0) return days === -1 ? '1 day late' : `${-days} days late`
  if (days === 0) return 'Today'
  if (days === 1) return 'Tomorrow'
  const date = localDay(dueDate)
  if (days < 7) return date.toLocaleDateString(undefined, { weekday: 'long' })
  return date.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
}

export function isLate(dueDate: string | null, today: string): boolean {
  return dueDate !== null && daysFrom(today, dueDate) < 0
}

/** The header's date: "Sunday 13 December". */
export function longDate(today: string): string {
  return localDay(today).toLocaleDateString(undefined, {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  })
}

export interface Counts {
  overdue: number
  dueSoon: number
  inProgress: number
  upNext: number
}

export interface SummaryPart {
  /** The section it links to. */
  id: keyof Counts
  text: string
}

/** The pieces of "You have 2 overdue, 1 due this week and 3 in progress.", zeros left out. */
export function summaryParts(counts: Counts): SummaryPart[] {
  const parts: SummaryPart[] = []
  if (counts.overdue) parts.push({ id: 'overdue', text: `${counts.overdue} overdue` })
  if (counts.dueSoon) parts.push({ id: 'dueSoon', text: `${counts.dueSoon} due this week` })
  if (counts.inProgress)
    parts.push({ id: 'inProgress', text: `${counts.inProgress} more in progress` })
  if (counts.upNext) parts.push({ id: 'upNext', text: `${counts.upNext} up next` })
  return parts
}

/** "a", "a and b", "a, b and c". */
export function joinParts<T>(parts: T[]): (T | string)[] {
  return parts.flatMap((p, i) => {
    if (i === 0) return [p]
    return [i === parts.length - 1 ? ' and ' : ', ', p]
  })
}

/** At or past the limit, the member can't start anything new (null: no limit). */
export function isAtWipLimit(inProgress: number, limit: number | null): boolean {
  return limit !== null && inProgress >= limit
}
