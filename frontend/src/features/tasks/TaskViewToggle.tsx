import { Columns3, List } from 'lucide-react'
import { Link, Navigate } from 'react-router'
import { useAppSelector } from '@/app/store'
import { cn } from '@/lib/utils'
import { selectTaskView, type TaskView } from '@/ui/uiSlice'

const VIEWS = [
  { view: 'list', label: 'List', icon: List, path: 'tasks' },
  { view: 'board', label: 'Board', icon: Columns3, path: 'board' },
] as const

/** The project's address opens the view the user last picked: the list or the board. */
export function ProjectHome() {
  const view = useAppSelector(selectTaskView)
  return <Navigate to={view === 'board' ? 'board' : 'tasks'} replace />
}

interface Props {
  /** The project's address, e.g. `/teams/acme/projects/API`. */
  projectPath: string
  current: TaskView
}

/** Switches a project's tasks between the list and the board. */
export function TaskViewToggle({ projectPath, current }: Props) {
  return (
    <nav aria-label="Task view" className="inline-flex rounded-lg border bg-muted/40 p-0.5">
      {VIEWS.map(({ view, label, icon: Icon, path }) => (
        <Link
          key={view}
          to={`${projectPath}/${path}`}
          aria-current={view === current ? 'page' : undefined}
          className={cn(
            'inline-flex h-7 items-center gap-1.5 rounded-md px-2.5 text-sm outline-none',
            'text-muted-foreground transition-colors hover:text-foreground',
            'focus-visible:ring-2 focus-visible:ring-ring',
            view === current && 'bg-background font-medium text-foreground shadow-xs',
          )}
        >
          <Icon aria-hidden className="size-3.5" />
          {label}
        </Link>
      ))}
    </nav>
  )
}
