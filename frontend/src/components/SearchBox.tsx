import { useEffect, useRef, useState } from 'react'
import { Input } from '@/components/ui/input'
import { cn } from '@/lib/utils'

/** How long typing pauses before the search is applied. */
export const SEARCH_DELAY_MS = 300

interface Props {
  /** The search in the address. */
  search: string
  onSearch: (search: string) => void
  /** The accessible name, e.g. "Search tasks". */
  label: string
  placeholder: string
  /** The longest search the server accepts. */
  maxLength: number
  className?: string
}

/** A search box that applies what is typed, trimmed, once typing pauses. */
export function SearchBox({ search, onSearch, label, placeholder, maxLength, className }: Props) {
  const [draft, setDraft] = useState(search)
  const [applied, setApplied] = useState(search)
  // The address changed by itself (Clear filters, back button): show its search. A change that
  // is just this box's own typing, trimmed, leaves the draft alone so a trailing space survives.
  if (search !== applied) {
    setApplied(search)
    if (search !== draft.trim()) setDraft(search)
  }

  // The latest callback, so a re-render (new data, say) neither restarts the wait nor applies
  // the search on top of filters that have since changed.
  const onSearchRef = useRef(onSearch)
  useEffect(() => {
    onSearchRef.current = onSearch
  })

  useEffect(() => {
    const next = draft.trim()
    if (next === search) return
    const timer = setTimeout(() => onSearchRef.current(next), SEARCH_DELAY_MS)
    return () => clearTimeout(timer)
  }, [draft, search])

  return (
    <Input
      type="search"
      aria-label={label}
      placeholder={placeholder}
      className={cn('w-72 max-w-full', className)}
      maxLength={maxLength}
      value={draft}
      onChange={(e) => setDraft(e.target.value)}
    />
  )
}
