import type { ActiveFilter } from '@/api/generated'
import { cn } from '@/lib/utils'
import { STATES } from './tableView'

const LABELS: Record<ActiveFilter, string> = {
  all: 'All',
  active: 'Active',
  inactive: 'Inactive',
}

interface Props {
  value: ActiveFilter
  onChange: (state: ActiveFilter) => void
}

/** All, active or inactive tags: a radio group drawn as a segmented switch (arrow keys move). */
export function StateFilter({ value, onChange }: Props) {
  return (
    <fieldset className="inline-flex rounded-lg border bg-muted/40 p-0.5">
      <legend className="sr-only">Show</legend>
      {STATES.map((state) => (
        <label key={state} className="cursor-pointer">
          <input
            type="radio"
            name="tag-state"
            value={state}
            checked={value === state}
            onChange={() => onChange(state)}
            className="peer sr-only"
          />
          <span
            className={cn(
              'inline-flex h-7 items-center rounded-md px-2.5 text-sm',
              'text-muted-foreground transition-colors hover:text-foreground',
              'peer-focus-visible:ring-2 peer-focus-visible:ring-ring',
              'peer-checked:bg-background peer-checked:font-medium peer-checked:text-foreground',
              'peer-checked:shadow-xs',
            )}
          >
            {LABELS[state]}
          </span>
        </label>
      ))}
    </fieldset>
  )
}
