import type { Priority, TaskStatus } from '@/api/generated'
import { cn } from '@/lib/utils'
import { PRIORITIES, STATUSES } from './schemas'

const labelOf = (options: { value: string; label: string }[], value: string) =>
  options.find((o) => o.value === value)?.label ?? value

const STATUS_COLOR: Record<TaskStatus, string> = {
  todo: 'text-muted-foreground',
  in_progress: 'text-[#3d7bd9] dark:text-[#6f9ff0]',
  done: 'text-[#2e9461] dark:text-[#5cc28f]',
  cancelled: 'text-muted-foreground/70',
}

/** A status as a small glyph (empty, half, checked or struck circle) and its name. */
export function StatusMark({ status }: { status: TaskStatus }) {
  return (
    <span className="inline-flex items-center gap-2 whitespace-nowrap">
      <svg
        viewBox="0 0 16 16"
        aria-hidden
        className={cn('size-3.5 shrink-0', STATUS_COLOR[status])}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.75"
      >
        <circle cx="8" cy="8" r="6.25" strokeDasharray={status === 'todo' ? '3 2.2' : undefined} />
        {status === 'in_progress' && <path d="M8 3.5a4.5 4.5 0 0 1 0 9z" fill="currentColor" />}
        {status === 'done' && (
          <>
            <circle cx="8" cy="8" r="6.25" fill="currentColor" />
            <path d="m5.3 8.2 1.9 1.9 3.6-3.8" stroke="var(--surface)" strokeWidth="1.6" />
          </>
        )}
        {status === 'cancelled' && <path d="m5.5 10.5 5-5" />}
      </svg>
      <span className={status === 'cancelled' ? 'text-muted-foreground' : undefined}>
        {labelOf(STATUSES, status)}
      </span>
    </span>
  )
}

const LEVEL: Record<Priority, number> = { low: 1, medium: 2, high: 3, urgent: 4 }

const PRIORITY_COLOR: Record<Priority, string> = {
  low: 'text-muted-foreground',
  medium: 'text-muted-foreground',
  high: 'text-[#d07a10] dark:text-[#eea04a]',
  urgent: 'text-[#c93c3c] dark:text-[#ee7a7a]',
}

/** A priority as rising signal bars (one to four lit) and its name. */
export function PriorityMark({ priority }: { priority: Priority }) {
  const level = LEVEL[priority]
  return (
    <span className="inline-flex items-center gap-2 whitespace-nowrap">
      <svg
        viewBox="0 0 16 16"
        aria-hidden
        className={cn('size-3.5 shrink-0', PRIORITY_COLOR[priority])}
      >
        {[0, 1, 2, 3].map((i) => (
          <rect
            key={i}
            x={1 + i * 3.75}
            y={11 - i * 3}
            width="2.5"
            height={4 + i * 3}
            rx="0.75"
            fill="currentColor"
            opacity={i < level ? 1 : 0.22}
          />
        ))}
      </svg>
      {labelOf(PRIORITIES, priority)}
    </span>
  )
}
