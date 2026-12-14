import type { DueDayOut } from '@/api/generated'
import { cn } from '@/lib/utils'
import { isWeekend, localDay, stripDays } from './dashboardModel'

/** Dots stacked above a day before the rest are a number. */
const MAX_DOTS = 4

interface Props {
  today: string
  overdue: number
  dueDays: DueDayOut[]
}

/**
 * The next two weeks as a strip of days, each of the user's open tasks a dot on the day it is
 * due; what is already late piles up to the left of today, which carries the signal mark.
 */
export function DueStrip({ today, overdue, dueDays }: Props) {
  const due = new Map(dueDays.map((d) => [d.day, d.count]))
  const days = stripDays(today)
  return (
    <figure
      aria-label="Your open tasks by due date over the next two weeks"
      className="rounded-xl border bg-surface px-3 pt-3 pb-2 sm:px-4"
    >
      <ol className="grid grid-cols-[minmax(2.5rem,auto)_repeat(14,minmax(0,1fr))] items-end">
        <li className="flex flex-col items-center gap-1.5 pr-2 sm:pr-3">
          <Dots count={overdue} late />
          <span
            className={cn(
              'text-[0.7rem] leading-tight',
              overdue ? 'font-medium text-destructive' : 'text-muted-foreground',
            )}
          >
            Late
          </span>
          <span className="sr-only">: {count(overdue)}</span>
        </li>
        {days.map((day, i) => (
          <Day key={day} day={day} isToday={i === 0} count={due.get(day) ?? 0} />
        ))}
      </ol>
    </figure>
  )
}

function Day({ day, isToday, count: n }: { day: string; isToday: boolean; count: number }) {
  const date = localDay(day)
  const weekday = date.toLocaleDateString(undefined, { weekday: 'narrow' })
  const full = date.toLocaleDateString(undefined, {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  })
  return (
    <li
      title={`${full}: ${count(n)}`}
      className={cn(
        'relative flex flex-col items-center gap-1.5 border-l pt-1',
        isWeekend(day) && 'bg-muted/40',
      )}
    >
      {/* Today carries the signal: where you are in time. */}
      {isToday && (
        <span aria-hidden className="absolute inset-x-1.5 -top-3 h-1 rounded-b-full bg-signal" />
      )}
      <Dots count={n} />
      <span
        className={cn(
          'flex flex-col items-center text-[0.7rem] leading-tight tabular-nums',
          isToday ? 'font-semibold text-foreground' : 'text-muted-foreground',
        )}
      >
        <span aria-hidden>{weekday}</span>
        <span aria-hidden>{date.getDate()}</span>
      </span>
      <span className="sr-only">
        {isToday ? 'Today' : full}: {count(n)}
      </span>
    </li>
  )
}

/** Up to four dots stacked from the bottom, then the number instead. */
function Dots({ count: n, late }: { count: number; late?: boolean }) {
  const color = late ? 'bg-destructive' : 'bg-foreground/75'
  return (
    <span aria-hidden className="flex h-[3.25rem] flex-col-reverse items-center gap-1">
      {n > MAX_DOTS ? (
        <span
          className={cn(
            'grid size-6 place-items-center rounded-full text-[0.7rem] font-semibold',
            late ? 'bg-destructive text-white' : 'bg-foreground text-background',
          )}
        >
          {n}
        </span>
      ) : (
        Array.from({ length: n }, (_, i) => (
          <span key={i} className={cn('size-2 rounded-full', color)} />
        ))
      )}
    </span>
  )
}

function count(n: number): string {
  return n === 1 ? '1 task' : `${n} tasks`
}
