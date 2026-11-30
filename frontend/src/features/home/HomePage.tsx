import { CheckCircle2, XCircle } from 'lucide-react'
import { useState } from 'react'
import { Navigate } from 'react-router'
import { useApiTestQuery, useOrgsListQuery } from '@/api/enhanced'
import { useAppSelector } from '@/app/store'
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
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight">Team Task Tracker</h1>
      {isLoading ? (
        <Skeleton className="h-6 w-40" />
      ) : isError || !data?.ok ? (
        <p role="alert" className="flex items-center gap-2 text-destructive">
          <XCircle className="size-5" /> API unreachable
        </p>
      ) : (
        <p role="status" className="flex items-center gap-2 text-green-600 dark:text-green-400">
          <CheckCircle2 className="size-5" /> API connected
        </p>
      )}
      <div className="space-y-2 pt-2">
        <p className="text-muted-foreground">You are not in any organization yet.</p>
        <Button onClick={() => setCreateOpen(true)}>Create organization</Button>
      </div>
      <CreateOrgDialog open={createOpen} onOpenChange={setCreateOpen} />
    </section>
  )
}
