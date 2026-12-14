import { Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, Outlet, useLocation, useSearchParams } from 'react-router'
import { useTasksListQuery } from '@/api/enhanced'
import type { TaskListItemOut, TaskSort } from '@/api/generated'
import { DataTable, EmptyState, TD, TH, TR } from '@/components/DataTable'
import { KeyStamp } from '@/components/KeyStamp'
import { PageHeader } from '@/components/layout/PageHeader'
import { RowActionButton } from '@/components/RowActionButton'
import { SortHeader } from '@/components/SortHeader'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { TagChips } from '@/components/TagChips'
import { cn } from '@/lib/utils'
import { CreateTaskDialog } from './CreateTaskDialog'
import { DeleteTaskDialog, type DeletableTask } from './DeleteTaskDialog'
import { ProjectGate, type ProjectPageProps } from './ProjectGate'
import { DueDate, PriorityMark, StatusMark } from './TaskMarks'
import { TaskFilterBar } from './TaskFilterBar'
import { TaskViewToggle } from './TaskViewToggle'
import { useRememberTaskView } from './useRememberTaskView'
import {
  MAX_ROWS,
  afterHeaderClick,
  hasFilters,
  parseTableView,
  toSearchParams,
  withFilters,
  withMoreRows,
  type TableView,
} from './tableView'

/** What the task list shares with the detail sheet rendered in its `<Outlet />`. */
export interface TasksOutletContext {
  teamId: string
  /** Where closing the sheet goes back to. */
  listPath: string
  /** Whether the user may edit the task (viewers may not). */
  canWrite: boolean
  /** Owners may delete anyone's comment; everyone else only their own. */
  isOwner: boolean
}

export function TasksPage() {
  return <ProjectGate render={(props) => <TasksList {...props} />} />
}

function TasksList({ teamId, teamSlug, project, canWrite, isOwner }: ProjectPageProps) {
  useRememberTaskView('list')
  const [searchParams, setSearchParams] = useSearchParams()
  const { search } = useLocation()
  const view = parseTableView(searchParams, isOwner)
  const { search: text, status, priority, assignee, tags, deleted } = view.filters
  const { data, isLoading, isError } = useTasksListQuery({
    projectId: project.id,
    // Unset filters are left out of the request rather than sent empty.
    search: text || undefined,
    status,
    priority,
    assignee,
    tags,
    deleted,
    sort: view.sort,
    dir: view.dir,
    limit: view.rows,
  })
  const [creating, setCreating] = useState(false)
  const [deleting, setDeleting] = useState<DeletableTask | null>(null)
  const projectPath = `/teams/${teamSlug}/projects/${project.key}`
  const basePath = `${projectPath}/tasks`
  // Closing the sheet comes back to the same filters, sort and size.
  const context: TasksOutletContext = { teamId, listPath: basePath + search, canWrite, isOwner }
  const show = (next: TableView, replace = false) =>
    setSearchParams(toSearchParams(next), { replace })
  const filtered = hasFilters(view.filters)

  return (
    <section className="space-y-6">
      <PageHeader
        lead={<KeyStamp projectKey={project.key} size="lg" />}
        title={project.name}
        actions={
          <>
            <TaskViewToggle projectPath={projectPath} current="list" />
            {canWrite && (
              <Button size="lg" onClick={() => setCreating(true)}>
                <Plus aria-hidden />
                Create task
              </Button>
            )}
          </>
        }
      />
      {isLoading && <Skeleton className="h-24 w-full" />}
      {isError && (
        <p role="alert" className="text-destructive">
          Could not load tasks.
        </p>
      )}
      <TaskFilterBar
        teamId={teamId}
        canSeeDeleted={isOwner}
        filters={view.filters}
        onChange={(filters, typing) => show(withFilters(view, filters), typing)}
      />
      {data && data.tasks.length === 0 && (
        <EmptyState>{filtered ? 'No tasks match these filters.' : 'No tasks yet.'}</EmptyState>
      )}
      {data && data.tasks.length > 0 && (
        <DataTable>
          <thead>
            <tr>
              <SortColumn column="key" label="ID" view={view} onSort={show} />
              <SortColumn column="title" label="Title" view={view} onSort={show} />
              <SortColumn column="assignee" label="Assignee" view={view} onSort={show} />
              <SortColumn column="priority" label="Priority" view={view} onSort={show} />
              <SortColumn column="status" label="Status" view={view} onSort={show} />
              <SortColumn column="due_date" label="Due date" view={view} onSort={show} />
              {canWrite && (
                <th className={TH}>
                  <span className="sr-only">Actions</span>
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            <TaskRows
              tasks={data.tasks}
              basePath={basePath}
              search={search}
              onDelete={canWrite ? setDeleting : undefined}
            />
          </tbody>
        </DataTable>
      )}
      {data?.has_more && view.rows < MAX_ROWS && (
        <Button variant="outline" onClick={() => show(withMoreRows(view))}>
          Load more
        </Button>
      )}
      {data?.has_more && view.rows >= MAX_ROWS && (
        <p className="text-sm text-muted-foreground">
          Showing the first {MAX_ROWS} tasks. Filter to narrow the list.
        </p>
      )}
      <CreateTaskDialog
        open={creating}
        teamId={teamId}
        projectId={project.id}
        onOpenChange={setCreating}
      />
      <DeleteTaskDialog task={deleting} onClose={() => setDeleting(null)} />
      <Outlet context={context} />
    </section>
  )
}

interface ColumnProps {
  column: TaskSort
  label: string
  view: TableView
  onSort: (next: TableView) => void
}

function SortColumn({ column, label, view, onSort }: ColumnProps) {
  const sorted = view.sort === column ? view.dir : undefined
  return (
    <SortHeader
      label={label}
      sorted={sorted}
      onSort={() => onSort(afterHeaderClick(view, column))}
    />
  )
}

const isDeleted = (task: TaskListItemOut) => task.deleted_at !== null

function Assignee({ task }: { task: TaskListItemOut }) {
  if (task.assignee) return <>{task.assignee.name}</>
  return <span className="text-muted-foreground">Unassigned</span>
}

interface RowsProps {
  tasks: TaskListItemOut[]
  basePath: string
  /** The table's `?search=...&sort=...` so a row's link keeps it. */
  search: string
  /** Set only for people who may delete; without it the rows have no actions. */
  onDelete?: (task: DeletableTask) => void
}

function TaskRows({ tasks, basePath, search, onDelete }: RowsProps) {
  return (
    <>
      {tasks.map((t) => (
        <tr key={t.id} className={cn(TR, isDeleted(t) && 'text-muted-foreground')}>
          <td className={cn(TD, 'whitespace-nowrap')}>
            {/* The detail sheet only opens live tasks, so a deleted one's key is plain text. */}
            {isDeleted(t) ? (
              <span className="font-heading font-semibold line-through">{t.key}</span>
            ) : (
              <Link
                to={`${basePath}/${t.key}${search}`}
                className={cn(
                  'rounded-sm font-heading font-semibold underline-offset-4 outline-none',
                  'hover:underline focus-visible:ring-2 focus-visible:ring-ring',
                )}
              >
                {t.key}
              </Link>
            )}
          </td>
          <td className={cn(TD, 'min-w-52 font-medium', !isDeleted(t) && 'text-foreground')}>
            {t.title}
            <TagChips tags={t.tags} className="mt-1.5" />
          </td>
          <td className={cn(TD, 'whitespace-nowrap')}>
            <Assignee task={t} />
          </td>
          <td className={TD}>
            <PriorityMark priority={t.priority} />
          </td>
          <td className={TD}>
            <StatusMark status={t.status} />
          </td>
          <td className={cn(TD, 'whitespace-nowrap')}>
            <DueDate task={t} />
          </td>
          {onDelete && (
            <td className={cn(TD, 'py-1 text-right')}>
              {/* A deleted task cannot be deleted again. */}
              {!isDeleted(t) && (
                <RowActionButton
                  icon={Trash2}
                  tooltip="Delete"
                  label={`Delete ${t.key}`}
                  onClick={() => onDelete(t)}
                />
              )}
            </td>
          )}
        </tr>
      ))}
    </>
  )
}
