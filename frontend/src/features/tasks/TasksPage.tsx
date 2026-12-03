import { ArrowDown, ArrowUp, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, Outlet, useLocation, useParams, useSearchParams } from 'react-router'
import { useOrgsListQuery, useProjectsGetQuery, useTasksListQuery } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { TaskListItemOut, TaskSort } from '@/api/generated'
import { RowActionButton } from '@/components/RowActionButton'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { CreateTaskDialog } from './CreateTaskDialog'
import { DeleteTaskDialog, type DeletableTask } from './DeleteTaskDialog'
import { PRIORITIES, STATUSES } from './schemas'
import { TaskFilterBar } from './TaskFilterBar'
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
  orgId: string
  /** Where closing the sheet goes back to. */
  listPath: string
}

export function TasksPage() {
  const { orgSlug, projectKey } = useParams()
  const { data, isLoading, isFetching, isError } = useOrgsListQuery({})
  const org = data?.orgs.find((o) => o.slug === orgSlug)

  if (org && projectKey) {
    return (
      <ProjectTasks
        orgId={org.id}
        orgSlug={org.slug}
        projectKey={projectKey}
        canWrite={org.role !== 'viewer'}
        isOwner={org.role === 'owner'}
      />
    )
  }
  if (isLoading || isFetching) return <Skeleton className="h-8 w-48" />
  if (isError) {
    return (
      <p role="alert" className="text-destructive">
        Could not load organizations.
      </p>
    )
  }
  return <NotFoundPage />
}

interface ProjectProps {
  orgId: string
  orgSlug: string
  projectKey: string
  canWrite: boolean
  /** Only owners may see the deleted tasks. */
  isOwner: boolean
}

function ProjectTasks({ orgId, orgSlug, projectKey, canWrite, isOwner }: ProjectProps) {
  const { data, isLoading, error } = useProjectsGetQuery({ orgId, key: projectKey })

  if (data) {
    return (
      <TasksList
        orgId={orgId}
        orgSlug={orgSlug}
        project={data.project}
        canWrite={canWrite}
        isOwner={isOwner}
      />
    )
  }
  if (isLoading) return <Skeleton className="h-8 w-48" />
  if (isMissingProject(error)) return <NotFoundPage />
  return (
    <p role="alert" className="text-destructive">
      Could not load the project.
    </p>
  )
}

/** A deleted or unknown project is a 404; a key nobody could have created is a 422. */
function isMissingProject(error: unknown): boolean {
  const { status } = apiError(error)
  return status === 404 || status === 422
}

interface ListProps {
  orgId: string
  orgSlug: string
  project: { id: string; key: string; name: string }
  canWrite: boolean
  isOwner: boolean
}

function TasksList({ orgId, orgSlug, project, canWrite, isOwner }: ListProps) {
  const [searchParams, setSearchParams] = useSearchParams()
  const { search } = useLocation()
  const view = parseTableView(searchParams, isOwner)
  const { search: text, status, priority, assignee, deleted } = view.filters
  const { data, isLoading, isError } = useTasksListQuery({
    projectId: project.id,
    // Unset filters are left out of the request rather than sent empty.
    search: text || undefined,
    status,
    priority,
    assignee,
    deleted,
    sort: view.sort,
    dir: view.dir,
    limit: view.rows,
  })
  const [creating, setCreating] = useState(false)
  const [deleting, setDeleting] = useState<DeletableTask | null>(null)
  const basePath = `/orgs/${orgSlug}/projects/${project.key}/tasks`
  // Closing the sheet comes back to the same filters, sort and size.
  const context: TasksOutletContext = { orgId, listPath: basePath + search }
  const show = (next: TableView, replace = false) =>
    setSearchParams(toSearchParams(next), { replace })
  const filtered = hasFilters(view.filters)

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold tracking-tight">Tasks of {project.name}</h1>
        {canWrite && <Button onClick={() => setCreating(true)}>Create task</Button>}
      </div>
      {isLoading && <Skeleton className="h-24 w-full" />}
      {isError && (
        <p role="alert" className="text-destructive">
          Could not load tasks.
        </p>
      )}
      <TaskFilterBar
        orgId={orgId}
        canSeeDeleted={isOwner}
        filters={view.filters}
        onChange={(filters, typing) => show(withFilters(view, filters), typing)}
      />
      {data && data.tasks.length === 0 && (
        <p className="text-muted-foreground">
          {filtered ? 'No tasks match these filters.' : 'No tasks yet.'}
        </p>
      )}
      {data && data.tasks.length > 0 && (
        <table className="w-full text-left text-sm">
          <thead className="border-b text-muted-foreground">
            <tr>
              <SortHeader column="key" label="Key" view={view} onSort={show} />
              <SortHeader column="title" label="Title" view={view} onSort={show} />
              <th className="py-2 font-medium">Description</th>
              <SortHeader column="assignee" label="Assignee" view={view} onSort={show} />
              <SortHeader column="priority" label="Priority" view={view} onSort={show} />
              <SortHeader column="status" label="Status" view={view} onSort={show} />
              <SortHeader column="due_date" label="Due date" view={view} onSort={show} />
              {canWrite && (
                <th className="py-2">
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
        </table>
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
        orgId={orgId}
        projectId={project.id}
        onOpenChange={setCreating}
      />
      <DeleteTaskDialog task={deleting} onClose={() => setDeleting(null)} />
      <Outlet context={context} />
    </section>
  )
}

interface HeaderProps {
  column: TaskSort
  label: string
  view: TableView
  onSort: (next: TableView) => void
}

/** A column header that sorts by its column and shows which way it is sorted. */
function SortHeader({ column, label, view, onSort }: HeaderProps) {
  const sorted = view.sort === column
  const ariaSort = sorted ? (view.dir === 'asc' ? 'ascending' : 'descending') : 'none'
  return (
    <th aria-sort={ariaSort} className="py-2 font-medium">
      <button
        type="button"
        className="inline-flex items-center gap-1 hover:text-foreground"
        onClick={() => onSort(afterHeaderClick(view, column))}
      >
        {label}
        {sorted && (view.dir === 'asc' ? <ArrowUp size={14} /> : <ArrowDown size={14} />)}
      </button>
    </th>
  )
}

function labelOf(options: { value: string; label: string }[], value: string): string {
  return options.find((o) => o.value === value)?.label ?? value
}

/** Local midnight, so the day doesn't shift with the time zone. */
function formatDueDate(dueDate: string | null): string {
  return dueDate ? new Date(`${dueDate}T00:00:00`).toLocaleDateString() : '—'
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
        <tr key={t.id} className={isDeleted(t) ? 'border-b text-muted-foreground' : 'border-b'}>
          <td className="py-2 font-mono">
            {/* The detail sheet only opens live tasks, so a deleted one's key is plain text. */}
            {isDeleted(t) ? (
              t.key
            ) : (
              <Link to={`${basePath}/${t.key}${search}`} className="hover:underline">
                {t.key}
              </Link>
            )}
          </td>
          <td className="py-2">{t.title}</td>
          <td className="max-w-md whitespace-pre-wrap break-words py-2">{t.description}</td>
          <td className="py-2">
            <Assignee task={t} />
          </td>
          <td className="py-2">{labelOf(PRIORITIES, t.priority)}</td>
          <td className="py-2">{labelOf(STATUSES, t.status)}</td>
          <td className="py-2">{formatDueDate(t.due_date)}</td>
          {onDelete && (
            <td className="py-2 text-right">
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
