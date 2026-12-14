import { CheckCircle2, Plus, XCircle } from 'lucide-react'
import { useState } from 'react'
import { useApiTestQuery, useTeamsListQuery } from '@/api/enhanced'
import { EmptyState } from '@/components/DataTable'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { DashboardPage } from '@/features/dashboard/DashboardPage'
import { CreateTeamDialog } from '@/features/teams/CreateTeamDialog'

/** The workspace's front page: the dashboard, or a welcome until the user is in a team. */
export function HomePage() {
  const teamsQuery = useTeamsListQuery({})
  if (teamsQuery.isLoading) return <Skeleton className="h-8 w-48" />
  const teams = teamsQuery.data?.teams ?? []
  return teams.length > 0 ? <DashboardPage teams={teams} /> : <Welcome />
}

function Welcome() {
  const { data, isLoading, isError } = useApiTestQuery({ apiTestRequest: { ping: 'pong' } })
  const [createOpen, setCreateOpen] = useState(false)

  return (
    <section className="space-y-8">
      <PageHeader
        title="Welcome to Task Tracker"
        description="Work happens inside a team. Create one, then add projects and people."
      />
      <EmptyState
        action={
          <Button size="lg" onClick={() => setCreateOpen(true)}>
            <Plus aria-hidden />
            Create team
          </Button>
        }
      >
        You are not in any team yet.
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
      <CreateTeamDialog open={createOpen} onOpenChange={setCreateOpen} />
    </section>
  )
}
