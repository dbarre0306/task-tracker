import { ChevronRight, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router'

interface Props {
  to: string
  icon: LucideIcon
  /** The page's name. */
  children: ReactNode
  /** One line on what is there. */
  hint: string
}

/** A large link to another page, with a line saying what the user will find there. */
export function PlaceLink({ to, icon: Icon, children, hint }: Props) {
  return (
    <Link
      to={to}
      className={
        'group flex items-center gap-4 rounded-xl border bg-surface p-4 outline-none ' +
        'transition-colors hover:border-foreground/25 focus-visible:ring-3 ' +
        'focus-visible:ring-ring/50'
      }
    >
      <span className="grid size-10 shrink-0 place-items-center rounded-lg bg-muted">
        <Icon aria-hidden className="size-5" />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block font-medium">{children}</span>
        <span className="block text-sm text-muted-foreground">{hint}</span>
      </span>
      <ChevronRight
        aria-hidden
        className="size-4 text-muted-foreground transition-transform group-hover:translate-x-0.5"
      />
    </Link>
  )
}
