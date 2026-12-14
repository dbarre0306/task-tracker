import type { ReactNode } from 'react'
import { useParams } from 'react-router'
import { useTeamsListQuery, useProjectsGetQuery } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'

/** The project in the address and what the user may do in it. */
export interface ProjectPageProps {
  teamId: string
  teamSlug: string
  project: { id: string; key: string; name: string }
  /** Whether the user may change tasks (viewers may not). */
  canWrite: boolean
  /** Only owners may see the deleted tasks. */
  isOwner: boolean
}

/**
 * Loads the team and project named in the address, then renders the page with them; until then a
 * skeleton, and the not-found page for a team or project the user can't see.
 */
export function ProjectGate({ render }: { render: (props: ProjectPageProps) => ReactNode }) {
  const { teamSlug, projectKey } = useParams()
  const { data, isLoading, isFetching, isError } = useTeamsListQuery({})
  const team = data?.teams.find((o) => o.slug === teamSlug)

  if (team && projectKey) {
    return (
      <LoadProject
        teamId={team.id}
        teamSlug={team.slug}
        projectKey={projectKey}
        canWrite={team.role !== 'viewer'}
        isOwner={team.role === 'owner'}
        render={render}
      />
    )
  }
  if (isLoading || isFetching) return <Skeleton className="h-8 w-48" />
  if (isError) {
    return (
      <p role="alert" className="text-destructive">
        Could not load teams.
      </p>
    )
  }
  return <NotFoundPage />
}

interface LoadProps extends Omit<ProjectPageProps, 'project'> {
  projectKey: string
  render: (props: ProjectPageProps) => ReactNode
}

function LoadProject({ projectKey, render, ...access }: LoadProps) {
  const { data, isLoading, error } = useProjectsGetQuery({ teamId: access.teamId, key: projectKey })

  if (data) return <>{render({ ...access, project: data.project })}</>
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
