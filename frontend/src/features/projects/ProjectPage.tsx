import { FolderKanban, ListChecks } from 'lucide-react'
import { useParams } from 'react-router'
import { useOrgsListQuery, useProjectsGetQuery } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import { KeyStamp } from '@/components/KeyStamp'
import { PageHeader } from '@/components/layout/PageHeader'
import { PlaceLink } from '@/components/PlaceLink'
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
    const { key } = data.project
    return (
      <section className="space-y-8">
        <PageHeader
          lead={<KeyStamp projectKey={data.project.key} size="lg" />}
          title={data.project.name}
          description={`Its tasks are numbered ${key}-1, ${key}-2 and so on.`}
        />
        <div className="grid gap-3 sm:grid-cols-2">
          <PlaceLink to="tasks" icon={ListChecks} hint="Browse, filter and create tasks.">
            Tasks
          </PlaceLink>
          <PlaceLink
            to={`/orgs/${orgSlug}/projects`}
            icon={FolderKanban}
            hint="Go back to the organization's project list."
          >
            All projects
          </PlaceLink>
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
