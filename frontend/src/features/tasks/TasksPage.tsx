import { ArrowDown, ArrowUp, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, Outlet, useLocation, useParams, useSearchParams } from 'react-router'
import { useOrgsListQuery, useProjectsGetQuery, useTasksListQuery } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { TaskListItemOut, TaskSort } from '@/api/generated'
import { DataTable, EmptyState, TD, TH, TR } from '@/components/DataTable'
import { KeyStamp } from '@/components/KeyStamp'
import { PageHeader } from '@/components/layout/PageHeader'
import { RowActionButton } from '@/components/RowActionButton'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { cn } from '@/lib/utils'
import { CreateTaskDialog } from './CreateTaskDialog'
import { DeleteTaskDialog, type DeletableTask } from './DeleteTaskDialog'
import { PriorityMark, StatusMark } from './TaskMarks'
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
    <section className="space-y-6">
      <PageHeader
        lead={<KeyStamp projectKey={project.key} size="lg" />}
        title={project.name}
        actions={
          canWrite && (
            <Button size="lg" onClick={() => setCreating(true)}>
              <Plus aria-hidden />
              Create task
            </Button>
          )
        }
      />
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
        <EmptyState>{filtered ? 'No tasks match these filters.' : 'No tasks yet.'}</EmptyState>
      )}
      {data && data.tasks.length > 0 && (
        <DataTable>
          <thead>
            <tr>
              <SortHeader column="key" label="Key" view={view} onSort={show} />
              <SortHeader column="title" label="Title" view={view} onSort={show} />
              <th className={cn(TH, 'hidden min-[88rem]:table-cell')}>Description</th>
              <SortHeader column="assignee" label="Assignee" view={view} onSort={show} />
              <SortHeader column="priority" label="Priority" view={view} onSort={show} />
              <SortHeader column="status" label="Status" view={view} onSort={show} />
              <SortHeader column="due_date" label="Due date" view={view} onSort={show} />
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
    <th aria-sort={ariaSort} className={TH}>
      <button
        type="button"
        className={cn(
          '-mx-1.5 inline-flex items-center gap-1 rounded px-1.5 py-0.5 whitespace-nowrap',
          'outline-none hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring',
          sorted && 'text-foreground',
        )}
        onClick={() => onSort(afterHeaderClick(view, column))}
      >
        {label}
        {sorted && (view.dir === 'asc' ? <ArrowUp size={13} /> : <ArrowDown size={13} />)}
      </button>
    </th>
  )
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
          </td>
          <td
            className={cn(
              TD,
              'hidden max-w-sm min-w-56 whitespace-pre-wrap break-words text-muted-foreground',
              // Shown only where the table has room for it beside the rail.
              'min-[88rem]:table-cell',
            )}
          >
            <div className="line-clamp-2">{t.description}</div>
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
          <td className={cn(TD, 'whitespace-nowrap')}>{formatDueDate(t.due_date)}</td>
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
