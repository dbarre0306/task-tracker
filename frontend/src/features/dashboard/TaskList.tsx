import { Link, useLocation } from 'react-router'
import type { DashboardTaskListOut, DashboardTaskOut } from '@/api/generated'
import { KeyStamp } from '@/components/KeyStamp'
import { PriorityMark, StatusMark } from '@/features/tasks/TaskMarks'
import { cn } from '@/lib/utils'
import { duePhrase, isLate } from './dashboardModel'

interface Props {
  id: string
  title: string
  list: DashboardTaskListOut
  today: string
  /** What the section says when it has nothing. */
  empty: string
  /** Show who each task is assigned to (the owner lists). */
  showAssignee?: boolean
  /** Show each task's team (when more than one is in view). */
  showTeam?: boolean
  /** Show each task's status (lists that mix to-do and in-progress). */
  showStatus?: boolean
  /** h3 inside the owner sections, which have their own h2. */
  headingLevel?: 'h2' | 'h3'
}

/** One section of tasks: a heading with its count, then the most pressing first. */
export function TaskList(props: Props) {
  const { id, title, list, empty } = props
  return (
    <section aria-labelledby={id} className="space-y-2">
      {/* scroll-mt-20 clears AppShell's sticky header (h-14) when a "You have …" link jumps here. */}
      <h2
        id={id}
        className="flex scroll-mt-20 items-baseline gap-2 font-heading text-lg font-semibold"
      >
        {title}
        <span className="text-sm font-normal text-muted-foreground tabular-nums">{list.total}</span>
      </h2>
      {list.tasks.length === 0 ? (
        <p className="text-sm text-muted-foreground">{empty}</p>
      ) : (
        <ul className="divide-y overflow-hidden rounded-xl border bg-surface">
          {list.tasks.map((task) => (
            <TaskRow key={task.id} task={task} {...props} />
          ))}
        </ul>
      )}
      {list.total > list.tasks.length && (
        <p className="text-sm text-muted-foreground">
          Showing the first {list.tasks.length} of {list.total}.
        </p>
      )}
    </section>
  )
}

/** Two lines: the task and when it is due, then where it lives and how pressing it is. */
function TaskRow({
  task,
  today,
  showAssignee,
  showTeam,
  showStatus,
}: Props & { task: DashboardTaskOut }) {
  const due = duePhrase(task.due_date, today)
  const late = isLate(task.due_date, today)
  // Opens over the dashboard, keeping its team filter for when the sheet closes.
  const { search } = useLocation()
  const to = `/tasks/${task.team.slug}/${task.key}${search}`
  return (
    <li className="flex gap-3 px-4 py-2.5 text-sm transition-colors hover:bg-muted/40">
      <KeyStamp projectKey={task.project.key} size="sm" className="mt-px" />
      <div className="min-w-0 flex-1 space-y-1">
        <div className="flex items-baseline gap-3">
          <Link
            to={to}
            className="min-w-0 flex-1 truncate rounded-sm font-medium underline-offset-4 hover:underline"
          >
            <span className="font-normal text-muted-foreground tabular-nums">{task.key}</span>{' '}
            {task.title}
          </Link>
          {due && (
            <span
              className={cn(
                'shrink-0 whitespace-nowrap tabular-nums',
                late ? 'font-medium text-destructive' : 'text-muted-foreground',
              )}
            >
              {due}
            </span>
          )}
        </div>
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted-foreground">
          <PriorityMark priority={task.priority} />
          {showStatus && <StatusMark status={task.status} />}
          {showAssignee && (
            <span
              className={cn(
                'whitespace-nowrap',
                !task.assignee && 'font-medium text-[#a35d06] dark:text-[#eea04a]',
              )}
            >
              {task.assignee?.name ?? 'Unassigned'}
            </span>
          )}
          <span className="truncate">
            {showTeam ? `${task.project.name}, ${task.team.name}` : task.project.name}
          </span>
        </div>
      </div>
    </li>
  )
}
