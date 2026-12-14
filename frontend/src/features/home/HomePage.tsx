import { CheckCircle2, Plus, XCircle } from 'lucide-react'
import { useState } from 'react'
import { useApiTestQuery, useOrgsListQuery } from '@/api/enhanced'
import { EmptyState } from '@/components/DataTable'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { DashboardPage } from '@/features/dashboard/DashboardPage'
import { CreateOrgDialog } from '@/features/orgs/CreateOrgDialog'

/** The workspace's front page: the dashboard, or a welcome until the user is in an org. */
export function HomePage() {
  const orgsQuery = useOrgsListQuery({})
  if (orgsQuery.isLoading) return <Skeleton className="h-8 w-48" />
  const orgs = orgsQuery.data?.orgs ?? []
  return orgs.length > 0 ? <DashboardPage orgs={orgs} /> : <Welcome />
}

function Welcome() {
  const { data, isLoading, isError } = useApiTestQuery({ apiTestRequest: { ping: 'pong' } })
  const [createOpen, setCreateOpen] = useState(false)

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
