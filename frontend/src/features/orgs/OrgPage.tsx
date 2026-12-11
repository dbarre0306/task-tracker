import { useEffect } from 'react'
import { FolderKanban, Tags, Users } from 'lucide-react'
import { useParams } from 'react-router'
import { useOrgsListQuery } from '@/api/enhanced'
import { useAppDispatch } from '@/app/store'
import { PageHeader } from '@/components/layout/PageHeader'
import { PlaceLink } from '@/components/PlaceLink'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { setCurrentOrgSlug } from '@/ui/uiSlice'

export function OrgPage() {
  const { orgSlug } = useParams()
  const dispatch = useAppDispatch()
  const { data, isLoading, isFetching, isError } = useOrgsListQuery({})
  const org = data?.orgs.find((o) => o.slug === orgSlug)

  // Remember the org the user is looking at (only once it is known to be theirs).
  useEffect(() => {
    if (org) dispatch(setCurrentOrgSlug(org.slug))
  }, [org, dispatch])

  if (org) {
    return (
      <section className="space-y-8">
        <PageHeader title={org.name} description={`Your role here is ${org.role}.`} />
        <div className="grid gap-3 sm:grid-cols-2">
          <PlaceLink
            to={`/orgs/${org.slug}/projects`}
            icon={FolderKanban}
            hint={
              org.role === 'viewer'
                ? 'Browse the projects and their tasks.'
                : 'Browse projects or start a new one.'
            }
          >
            Projects
          </PlaceLink>
          <PlaceLink
            to={`/orgs/${org.slug}/tags`}
            icon={Tags}
            hint="Label tasks across every project."
          >
            Tags
          </PlaceLink>
          {org.role === 'owner' && (
            <PlaceLink
              to={`/orgs/${org.slug}/members`}
              icon={Users}
              hint="Add people and change what they can do."
            >
              Members
            </PlaceLink>
          )}
        </div>
      </section>
    )
  }
  // The list may be stale (e.g. just after creating an org): wait for it before giving up.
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
