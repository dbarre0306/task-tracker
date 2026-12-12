import { ChevronDown } from 'lucide-react'
import { useTagsListQuery } from '@/api/enhanced'
import type { TagOut } from '@/api/generated'
import { TagChip } from '@/components/TagChip'
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { cn } from '@/lib/utils'

/** The most tags the menu lists; an org past it is far beyond what a menu suits. */
const MENU_LIMIT = 100

interface Props {
  orgId: string
  /** The picked tag ids; empty lets every task through. */
  value: string[]
  onChange: (tags: string[]) => void
  className?: string
}

/** What the button says: all tags, the one picked, or how many. */
function summary(picked: string[], tags: TagOut[]): string {
  if (picked.length === 0) return 'All tags'
  if (picked.length > 1) return `${picked.length} tags`
  return tags.find((t) => t.id === picked[0])?.name ?? '1 tag'
}

/** A menu of the org's tags (inactive ones too, to find the tasks still carrying them) that
 * keeps tasks with any of the ticked tags. */
export function TagFilter({ orgId, value, onChange, className }: Props) {
  const { data } = useTagsListQuery({ orgId, limit: MENU_LIMIT })
  const tags = data?.tags ?? []
  const picked = new Set(value)
  const toggle = (id: string, checked: boolean) =>
    onChange(checked ? [...value, id] : value.filter((v) => v !== id))

  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        aria-label={`Filter by tag: ${summary(value, tags)}`}
        className={cn(className, 'inline-flex items-center gap-1.5')}
      >
        {summary(value, tags)}
        <ChevronDown aria-hidden className="size-3.5 opacity-60" />
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" className="max-h-80 min-w-52">
        <DropdownMenuGroup>
          <DropdownMenuLabel>Tasks with any of</DropdownMenuLabel>
          {tags.length === 0 && (
            <DropdownMenuItem disabled>This organization has no tags yet.</DropdownMenuItem>
          )}
          {tags.map((t) => (
            <DropdownMenuCheckboxItem
              key={t.id}
              label={t.name}
              checked={picked.has(t.id)}
              onCheckedChange={(checked) => toggle(t.id, checked)}
            >
              <TagChip name={t.name} color={t.color} size="sm" inactive={!t.is_active} />
            </DropdownMenuCheckboxItem>
          ))}
        </DropdownMenuGroup>
        {value.length > 0 && (
          <>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => onChange([])}>Any tag</DropdownMenuItem>
          </>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
