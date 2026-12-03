import type { ReactNode } from 'react'

interface Props {
  title: ReactNode
  /** Shown before the title, e.g. a project's key stamp. */
  lead?: ReactNode
  /** One plain sentence under the title. */
  description?: ReactNode
  /** Buttons on the right, e.g. "Create task". */
  actions?: ReactNode
}

/** The title row every page opens with. */
export function PageHeader({ title, lead, description, actions }: Props) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
      <div className="flex min-w-0 items-center gap-4">
        {lead}
        <div className="min-w-0">
          <h1
            className={
              'truncate font-heading text-3xl font-semibold tracking-tight [font-stretch:92%]'
            }
          >
            {title}
          </h1>
          {description && <p className="mt-1 text-sm text-muted-foreground">{description}</p>}
        </div>
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </header>
  )
}
