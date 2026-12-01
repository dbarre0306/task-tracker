import { useState } from 'react'
import { useParams } from 'react-router'
import { useOrgsListQuery, useProjectsListQuery } from '@/api/enhanced'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { CreateProjectDialog } from './CreateProjectDialog'

export function ProjectsPage() {
  const { orgSlug } = useParams()
  const { data, isLoading, isFetching, isError } = useOrgsListQuery({})
  const org = data?.orgs.find((o) => o.slug === orgSlug)

  if (org)
    return <ProjectsList orgId={org.id} orgName={org.name} canCreate={org.role !== 'viewer'} />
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
}

function ProjectsList({ orgId, orgName, canCreate }: ListProps) {
  const { data, isLoading, isError } = useProjectsListQuery({ orgId })
  const [creating, setCreating] = useState(false)

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold tracking-tight">Projects of {orgName}</h1>
        {canCreate && <Button onClick={() => setCreating(true)}>Create project</Button>}
      </div>
      {isLoading && <Skeleton className="h-24 w-full" />}
      {isError && (
        <p role="alert" className="text-destructive">
          Could not load projects.
        </p>
      )}
      {data && data.projects.length === 0 && (
        <p className="text-muted-foreground">No projects yet.</p>
      )}
      {data && data.projects.length > 0 && (
        <table className="w-full text-left text-sm">
          <thead className="border-b text-muted-foreground">
            <tr>
              <th className="py-2 font-medium">Key</th>
              <th className="py-2 font-medium">Name</th>
            </tr>
          </thead>
          <tbody>
            <ProjectRows orgId={orgId} />
          </tbody>
        </table>
      )}
      <CreateProjectDialog open={creating} orgId={orgId} onOpenChange={setCreating} />
    </section>
  )
}

interface RowsProps {
  orgId: string
  /** Opaque cursor of the page to show; the first page has none. */
  cursor?: string
}

/**
 * The rows of one page. Once the user asks for more, the next page is rendered as another
 * `ProjectRows` below, so every loaded page is its own cache entry and refreshes on its own.
 */
function ProjectRows({ orgId, cursor }: RowsProps) {
  const { data, isError } = useProjectsListQuery({ orgId, cursor })
  const [showNext, setShowNext] = useState(false)
  const nextCursor = data?.response_metadata.next_cursor

  return (
    <>
      {data?.projects.map((p) => (
        <tr key={p.id} className="border-b">
          <td className="py-2 font-mono">{p.key}</td>
          <td className="py-2">{p.name}</td>
        </tr>
      ))}
      {cursor && isError && !data && (
        <tr>
          <td colSpan={2} role="alert" className="py-2 text-sm text-destructive">
            Could not load more projects.
          </td>
        </tr>
      )}
      {nextCursor && showNext && <ProjectRows orgId={orgId} cursor={nextCursor} />}
      {nextCursor && !showNext && (
        <tr>
          <td colSpan={2} className="py-3">
            <Button variant="outline" onClick={() => setShowNext(true)}>
              Load more
            </Button>
          </td>
        </tr>
      )}
    </>
  )
}
