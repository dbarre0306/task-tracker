import type { TaskTagOut } from '@/api/generated'
import { cn } from '@/lib/utils'
import { TagChip } from './TagChip'

/** How many chips a card or row shows before folding the rest into "+N". */
export const VISIBLE_TAGS = 3

interface Props {
  tags: TaskTagOut[]
  className?: string
}

/** A task's tags as small chips, in the order given (by name); nothing when it has none. */
export function TagChips({ tags, className }: Props) {
  if (tags.length === 0) return null
  const shown = tags.slice(0, VISIBLE_TAGS)
  const rest = tags.slice(VISIBLE_TAGS)
  const restNames = rest.map((t) => t.name).join(', ')
  return (
    <ul aria-label="Tags" className={cn('flex flex-wrap items-center gap-1', className)}>
      {shown.map((t) => (
        <li key={t.id} className="min-w-0">
          <TagChip name={t.name} color={t.color} size="sm" inactive={!t.is_active} />
        </li>
      ))}
      {rest.length > 0 && (
        <li
          title={restNames}
          className={cn(
            'inline-flex h-5 items-center rounded-full border px-1.5 text-[11px] font-medium',
            'text-muted-foreground',
          )}
        >
          <span aria-hidden>+{rest.length}</span>
          <span className="sr-only">and {restNames}</span>
        </li>
      )}
    </ul>
  )
}
