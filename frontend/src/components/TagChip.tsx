import type { TagColor } from '@/api/generated'
import { cn } from '@/lib/utils'
import { TAG_COLOR_CLASSES } from './tagColors'

const SIZES = {
  md: 'h-6 px-2.5 text-xs',
  sm: 'h-5 px-2 text-[11px]',
}

interface Props {
  name: string
  color: TagColor
  /** `sm` for cards and table rows, where several sit under a title. */
  size?: keyof typeof SIZES
  /** An inactive tag is dimmed and says so to screen readers. */
  inactive?: boolean
  className?: string
}

/** A tag as a small colored pill, readable in light and dark themes. */
export function TagChip({ name, color, size = 'md', inactive = false, className }: Props) {
  return (
    <span
      title={inactive ? `${name} (inactive)` : undefined}
      className={cn(
        'inline-flex max-w-full items-center rounded-full font-medium',
        SIZES[size],
        TAG_COLOR_CLASSES[color],
        inactive && 'opacity-55',
        className,
      )}
    >
      <span className="truncate">{name}</span>
      {inactive && <span className="sr-only"> (inactive)</span>}
    </span>
  )
}
