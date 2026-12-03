import type { ReactNode } from 'react'

/** Header cell, body cell and body row classes shared by the list tables. */
export const TH = 'h-10 px-4 text-xs font-medium text-muted-foreground'
export const TD = 'px-4 py-3 align-top'
export const TR = 'border-t transition-colors hover:bg-muted/40'

/** A list table on a raised surface; scrolls sideways on its own rather than the page. */
export function DataTable({ children }: { children: ReactNode }) {
  return (
    <div className="overflow-x-auto rounded-xl border bg-surface">
      <table className="w-full text-left text-sm [&_thead]:bg-muted/50">{children}</table>
    </div>
  )
}

/** What an empty list says, in a dashed outline where the table would be. */
export function EmptyState({ children, action }: { children: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-start gap-3 rounded-xl border border-dashed px-6 py-10">
      <p className="text-muted-foreground">{children}</p>
      {action}
    </div>
  )
}
