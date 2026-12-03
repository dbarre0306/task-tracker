import { Pencil, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams } from 'react-router'
import type { ProjectOut } from '@/api/generated'
import { useOrgsListQuery, useProjectsListQuery } from '@/api/enhanced'
import { DataTable, EmptyState, TD, TH, TR } from '@/components/DataTable'
import { KeyStamp } from '@/components/KeyStamp'
import { PageHeader } from '@/components/layout/PageHeader'
import { RowActionButton } from '@/components/RowActionButton'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { cn } from '@/lib/utils'
import { CreateProjectDialog } from './CreateProjectDialog'
import { DeleteProjectDialog } from './DeleteProjectDialog'
import { RenameProjectDialog } from './RenameProjectDialog'

export function ProjectsPage() {
  const { orgSlug } = useParams()
  const { data, isLoading, isFetching, isError } = useOrgsListQuery({})
  const org = data?.orgs.find((o) => o.slug === orgSlug)

  if (org)
    return (
      <ProjectsList
        orgId={org.id}
        orgName={org.name}
        canCreate={org.role !== 'viewer'}
        canDelete={org.role === 'owner'}
      />
    )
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

interface ListProps {
  orgId: string
  orgName: string
  canCreate: boolean
  canDelete: boolean
}

function ProjectsList({ orgId, orgName, canCreate, canDelete }: ListProps) {
  const { data, isLoading, isError } = useProjectsListQuery({ orgId })
  const [creating, setCreating] = useState(false)
  const [renaming, setRenaming] = useState<ProjectOut | null>(null)
  const [deleting, setDeleting] = useState<ProjectOut | null>(null)
  const onRename = canCreate ? setRenaming : undefined
  const onDelete = canDelete ? setDeleting : undefined

  return (
    <section className="space-y-6">
      <PageHeader
        title="Projects"
        description={`Every project in ${orgName}.`}
        actions={
          canCreate && (
            <Button size="lg" onClick={() => setCreating(true)}>
              <Plus aria-hidden />
              Create project
            </Button>
          )
        }
      />
      {isLoading && <Skeleton className="h-24 w-full" />}
      {isError && (
        <p role="alert" className="text-destructive">
          Could not load projects.
        </p>
      )}
      {data && data.projects.length === 0 && <EmptyState>No projects yet.</EmptyState>}
      {data && data.projects.length > 0 && (
        <DataTable>
          <thead>
            <tr>
              <th className={cn(TH, 'w-28')}>Key</th>
              <th className={TH}>Name</th>
              {onRename && (
                <th className={TH}>
                  <span className="sr-only">Actions</span>
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            <ProjectRows orgId={orgId} onRename={onRename} onDelete={onDelete} />
          </tbody>
        </DataTable>
      )}
      <CreateProjectDialog open={creating} orgId={orgId} onOpenChange={setCreating} />
      <RenameProjectDialog project={renaming} onClose={() => setRenaming(null)} />
      <DeleteProjectDialog project={deleting} onClose={() => setDeleting(null)} />
    </section>
  )
}

interface RowsProps {
  orgId: string
  /** Opaque cursor of the page to show; the first page has none. */
  cursor?: string
  /** Set only for people who may rename; without it the rows have no actions. */
  onRename?: (project: ProjectOut) => void
  /** Set only for owners. */
  onDelete?: (project: ProjectOut) => void
}

/**
 * The rows of one page. Once the user asks for more, the next page is rendered as another
 * `ProjectRows` below, so every loaded page is its own cache entry and refreshes on its own.
 */
function ProjectRows({ orgId, cursor, onRename, onDelete }: RowsProps) {
  const { data, isError } = useProjectsListQuery({ orgId, cursor })
  const [showNext, setShowNext] = useState(false)
  const nextCursor = data?.response_metadata.next_cursor

  return (
    <>
      {data?.projects.map((p) => (
        <tr key={p.id} className={TR}>
          <td className={cn(TD, 'py-2.5 align-middle')}>
            <Link
              to={`${p.key}/tasks`}
              className={
                'inline-flex rounded-md outline-none focus-visible:ring-2 focus-visible:ring-ring'
              }
            >
              <KeyStamp projectKey={p.key} className="transition-transform hover:-translate-y-px" />
            </Link>
          </td>
          <td className={cn(TD, 'align-middle font-medium')}>{p.name}</td>
          {onRename && (
            <td className={cn(TD, 'py-1 text-right align-middle whitespace-nowrap')}>
              <RowActionButton
                icon={Pencil}
                tooltip="Rename"
                label={`Rename ${p.name}`}
                onClick={() => onRename(p)}
              />
              {onDelete && (
                <RowActionButton
                  icon={Trash2}
                  tooltip="Delete"
                  label={`Delete ${p.name}`}
                  onClick={() => onDelete(p)}
                />
              )}
            </td>
          )}
        </tr>
      ))}
      {cursor && isError && !data && (
        <tr>
          <td colSpan={onRename ? 3 : 2} role="alert" className={cn(TD, 'text-destructive')}>
            Could not load more projects.
          </td>
        </tr>
      )}
      {nextCursor && showNext && (
        <ProjectRows orgId={orgId} cursor={nextCursor} onRename={onRename} onDelete={onDelete} />
      )}
      {nextCursor && !showNext && (
        <tr>
          <td colSpan={onRename ? 3 : 2} className={cn(TD, 'border-t')}>
            <Button variant="outline" onClick={() => setShowNext(true)}>
              Load more
            </Button>
          </td>
        </tr>
      )}
    </>
  )
}
