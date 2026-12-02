import { Link, useParams } from 'react-router'
import { useOrgsListQuery, useProjectsGetQuery } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'

export function ProjectPage() {
  const { orgSlug, projectKey } = useParams()
  const { data, isLoading, isFetching, isError } = useOrgsListQuery({})
  const org = data?.orgs.find((o) => o.slug === orgSlug)

  if (org && projectKey) {
    return <ProjectDetails orgId={org.id} orgSlug={org.slug} projectKey={projectKey} />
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

interface DetailsProps {
  orgId: string
  orgSlug: string
  projectKey: string
}

function ProjectDetails({ orgId, orgSlug, projectKey }: DetailsProps) {
  const { data, isLoading, error } = useProjectsGetQuery({ orgId, key: projectKey })

  if (data) {
    return (
      <section className="space-y-2">
        <h1 className="text-2xl font-semibold tracking-tight">{data.project.name}</h1>
        <p className="font-mono text-muted-foreground">{data.project.key}</p>
        <div className="flex gap-2">
          <Button render={<Link to="tasks" />}>Tasks</Button>
          <Button variant="outline" render={<Link to={`/orgs/${orgSlug}/projects`} />}>
            All projects
          </Button>
        </div>
      </section>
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
