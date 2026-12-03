import { ArrowDown, ArrowUp } from 'lucide-react'
import type { SortDirection } from '@/api/generated'
import { TH } from '@/components/DataTable'
import { cn } from '@/lib/utils'

interface Props {
  label: string
  /** The direction the table is sorted by this column, or undefined when it is not. */
  sorted?: SortDirection
  onSort: () => void
}

/** A column header that sorts by its column and shows which way it is sorted. */
export function SortHeader({ label, sorted, onSort }: Props) {
  const ariaSort = sorted ? (sorted === 'asc' ? 'ascending' : 'descending') : 'none'
  return (
    <th aria-sort={ariaSort} className={TH}>
      <button
        type="button"
        className={cn(
          '-mx-1.5 inline-flex items-center gap-1 rounded px-1.5 py-0.5 whitespace-nowrap',
          'outline-none hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring',
          sorted && 'text-foreground',
        )}
        onClick={onSort}
      >
        {label}
        {sorted && (sorted === 'asc' ? <ArrowUp size={13} /> : <ArrowDown size={13} />)}
      </button>
    </th>
  )
}
