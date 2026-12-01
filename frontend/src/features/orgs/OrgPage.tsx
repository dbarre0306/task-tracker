import { useEffect } from 'react'
import { Link, useParams } from 'react-router'
import { useOrgsListQuery } from '@/api/enhanced'
import { useAppDispatch } from '@/app/store'
import { Button } from '@/components/ui/button'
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
      <section className="space-y-2">
        <h1 className="text-2xl font-semibold tracking-tight">{org.name}</h1>
        <p className="text-muted-foreground">
          {org.slug} · your role: {org.role}
        </p>
        <div className="flex gap-2">
          <Button variant="outline" render={<Link to={`/orgs/${org.slug}/projects`} />}>
            Projects
          </Button>
          {org.role === 'owner' && (
            <Button variant="outline" render={<Link to={`/orgs/${org.slug}/members`} />}>
              Members
            </Button>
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
