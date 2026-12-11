import type { TagColor } from '@/api/generated'
import { cn } from '@/lib/utils'
import { TAG_COLOR_CLASSES } from './tagColors'

interface Props {
  name: string
  color: TagColor
  className?: string
}

/** A tag as a small colored pill, readable in light and dark themes. */
export function TagChip({ name, color, className }: Props) {
  return (
    <span
      className={cn(
        'inline-flex h-6 max-w-full items-center rounded-full px-2.5 text-xs font-medium',
        TAG_COLOR_CLASSES[color],
        className,
      )}
    >
      <span className="truncate">{name}</span>
    </span>
  )
}
