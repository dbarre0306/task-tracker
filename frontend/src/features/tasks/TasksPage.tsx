import { Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, Outlet, useParams } from 'react-router'
import { useOrgsListQuery, useProjectsGetQuery, useTasksListQuery } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { TaskListItemOut, TaskOut } from '@/api/generated'
import { RowActionButton } from '@/components/RowActionButton'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { CreateTaskDialog } from './CreateTaskDialog'
import { DeleteTaskDialog } from './DeleteTaskDialog'
import { PRIORITIES, STATUSES } from './schemas'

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
}

function ProjectTasks({ orgId, orgSlug, projectKey, canWrite }: ProjectProps) {
  const { data, isLoading, error } = useProjectsGetQuery({ orgId, key: projectKey })

  if (data) {
    return <TasksList orgId={orgId} orgSlug={orgSlug} project={data.project} canWrite={canWrite} />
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
}

function TasksList({ orgId, orgSlug, project, canWrite }: ListProps) {
  const { data, isLoading, isError } = useTasksListQuery({ projectId: project.id })
  const [creating, setCreating] = useState(false)
  const [deleting, setDeleting] = useState<TaskOut | null>(null)
  const listPath = `/orgs/${orgSlug}/projects/${project.key}/tasks`
  const context: TasksOutletContext = { orgId, listPath }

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
      {data && data.tasks.length === 0 && <p className="text-muted-foreground">No tasks yet.</p>}
      {data && data.tasks.length > 0 && (
        <table className="w-full text-left text-sm">
          <thead className="border-b text-muted-foreground">
            <tr>
              <th className="py-2 font-medium">Key</th>
              <th className="py-2 font-medium">Title</th>
              <th className="py-2 font-medium">Description</th>
              <th className="py-2 font-medium">Assignee</th>
              <th className="py-2 font-medium">Priority</th>
              <th className="py-2 font-medium">Status</th>
              <th className="py-2 font-medium">Due date</th>
              {canWrite && (
                <th className="py-2">
                  <span className="sr-only">Actions</span>
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            <TaskRows
              projectId={project.id}
              listPath={listPath}
              onDelete={canWrite ? setDeleting : undefined}
            />
          </tbody>
        </table>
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

/** Key, title, description, assignee, priority, status and due date. */
const COLUMNS = 7

function labelOf(options: { value: string; label: string }[], value: string): string {
  return options.find((o) => o.value === value)?.label ?? value
}

/** Local midnight, so the day doesn't shift with the time zone. */
function formatDueDate(dueDate: string | null): string {
  return dueDate ? new Date(`${dueDate}T00:00:00`).toLocaleDateString() : '—'
}

function Assignee({ task }: { task: TaskListItemOut }) {
  if (task.assignee_name) return <>{task.assignee_name}</>
  const text = task.assignee_id ? 'Unknown user' : 'Unassigned'
  return <span className="text-muted-foreground">{text}</span>
}

interface RowsProps {
  projectId: string
  listPath: string
  /** Opaque cursor of the page to show; the first page has none. */
  cursor?: string
  /** Set only for people who may delete; without it the rows have no actions. */
  onDelete?: (task: TaskOut) => void
}

/**
 * The rows of one page. Once the user asks for more, the next page is rendered as another
 * `TaskRows` below, so every loaded page is its own cache entry and refreshes on its own.
 */
function TaskRows({ projectId, listPath, cursor, onDelete }: RowsProps) {
  const { data, isError } = useTasksListQuery({ projectId, cursor })
  const [showNext, setShowNext] = useState(false)
  const nextCursor = data?.response_metadata.next_cursor
  const columns = onDelete ? COLUMNS + 1 : COLUMNS

  return (
    <>
      {data?.tasks.map((t) => (
        <tr key={t.id} className="border-b">
          <td className="py-2 font-mono">
            <Link to={`${listPath}/${t.key}`} className="hover:underline">
              {t.key}
            </Link>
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
              <RowActionButton
                icon={Trash2}
                tooltip="Delete"
                label={`Delete ${t.key}`}
                onClick={() => onDelete(t)}
              />
            </td>
          )}
        </tr>
      ))}
      {cursor && isError && !data && (
        <tr>
          <td colSpan={columns} role="alert" className="py-2 text-sm text-destructive">
            Could not load more tasks.
          </td>
        </tr>
      )}
      {nextCursor && showNext && (
        <TaskRows
          projectId={projectId}
          listPath={listPath}
          cursor={nextCursor}
          onDelete={onDelete}
        />
      )}
      {nextCursor && !showNext && (
        <tr>
          <td colSpan={columns} className="py-3">
            <Button variant="outline" onClick={() => setShowNext(true)}>
              Load more
            </Button>
          </td>
        </tr>
      )}
    </>
  )
}
