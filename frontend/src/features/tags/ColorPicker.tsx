import { Check } from 'lucide-react'
import type { UseFormRegisterReturn } from 'react-hook-form'
import type { TagColor } from '@/api/generated'
import { TAG_COLOR_CLASSES, TAG_COLORS } from '@/components/tagColors'
import { cn } from '@/lib/utils'

/** The palette as a radio group: arrow keys move between swatches, each named for readers. */
export function ColorPicker({ field }: { field: UseFormRegisterReturn<'color'> }) {
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-2 text-sm leading-none font-medium">Color</legend>
      <div className="flex flex-wrap gap-2">
        {TAG_COLORS.map((c) => (
          <Swatch key={c} color={c} field={field} />
        ))}
      </div>
    </fieldset>
  )
}

const colorLabel = (c: TagColor) => c[0].toUpperCase() + c.slice(1)

function Swatch({ color, field }: { color: TagColor; field: UseFormRegisterReturn<'color'> }) {
  return (
    <label className="cursor-pointer">
      <input type="radio" value={color} className="peer sr-only" {...field} />
      <span className="sr-only">{colorLabel(color)}</span>
      <span
        aria-hidden
        className={cn(
          'grid size-7 place-items-center rounded-full border border-foreground/10',
          'ring-offset-2 ring-offset-background transition-shadow',
          'peer-checked:ring-2 peer-checked:ring-foreground',
          'peer-focus-visible:ring-2 peer-focus-visible:ring-ring',
          '[&>svg]:invisible peer-checked:[&>svg]:visible',
          TAG_COLOR_CLASSES[color],
        )}
      >
        <Check className="size-3.5" strokeWidth={3} />
      </span>
    </label>
  )
}
