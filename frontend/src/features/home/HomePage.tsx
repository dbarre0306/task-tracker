import { CheckCircle2, Plus, XCircle } from 'lucide-react'
import { useState } from 'react'
import { Navigate } from 'react-router'
import { useApiTestQuery, useOrgsListQuery } from '@/api/enhanced'
import { useAppSelector } from '@/app/store'
import { EmptyState } from '@/components/DataTable'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { CreateOrgDialog } from '@/features/orgs/CreateOrgDialog'
import { selectCurrentOrgSlug } from '@/ui/uiSlice'

export function HomePage() {
  const { data, isLoading, isError } = useApiTestQuery({ apiTestRequest: { ping: 'pong' } })
  const orgsQuery = useOrgsListQuery({})
  const currentSlug = useAppSelector(selectCurrentOrgSlug)
  const [createOpen, setCreateOpen] = useState(false)

  if (orgsQuery.isLoading) return <Skeleton className="h-8 w-48" />

  // Go to the remembered org if it is still the user's, else their first one.
  const orgs = orgsQuery.data?.orgs ?? []
  const target = orgs.find((o) => o.slug === currentSlug) ?? orgs[0]
  if (target) return <Navigate to={`/orgs/${target.slug}`} replace />

  return (
    <section className="space-y-8">
      <PageHeader
        title="Welcome to Task Tracker"
        description="Work happens inside an organization. Create one, then add projects and people."
      />
      <EmptyState
        action={
          <Button size="lg" onClick={() => setCreateOpen(true)}>
            <Plus aria-hidden />
            Create organization
          </Button>
        }
      >
        You are not in any organization yet.
      </EmptyState>
      {isLoading ? (
        <Skeleton className="h-5 w-32" />
      ) : isError || !data?.ok ? (
        <p role="alert" className="flex items-center gap-2 text-sm text-destructive">
          <XCircle aria-hidden className="size-4" /> API unreachable
        </p>
      ) : (
        <p role="status" className="flex items-center gap-2 text-sm text-muted-foreground">
          <CheckCircle2 aria-hidden className="size-4 text-[#2e9461]" /> API connected
        </p>
      )}
      <CreateOrgDialog open={createOpen} onOpenChange={setCreateOpen} />
    </section>
  )
}
