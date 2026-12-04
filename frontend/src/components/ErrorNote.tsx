import { OctagonX } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { cn } from '@/lib/utils'

interface Props {
  /** What failed, or the whole message when it needs no more. */
  title: string
  /** Why, and what to do about it. */
  children?: React.ReactNode
  id?: string
  className?: string
}

/**
 * An error shown where it happened, marked like an error toast (a destructive rule on a faint
 * tint). It scrolls itself into view, since a save button often sits below the field it is about.
 */
export function ErrorNote({ title, children, id, className }: Props) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const smooth = !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    ref.current?.scrollIntoView?.({ block: 'nearest', behavior: smooth ? 'smooth' : 'auto' })
  }, [title])
  return (
    <div
      ref={ref}
      id={id}
      role="alert"
      className={cn(
        'flex gap-2.5 rounded-md border border-destructive/35 bg-destructive/6 py-2.5 pr-3 pl-3.5',
        'text-sm shadow-[inset_3px_0_0_var(--destructive)]',
        className,
      )}
    >
      <OctagonX aria-hidden className="mt-0.5 size-4 shrink-0 text-destructive" />
      <div className="space-y-0.5">
        <p className="font-heading font-semibold">{title}</p>
        {children && <p className="leading-snug">{children}</p>}
      </div>
    </div>
  )
}
