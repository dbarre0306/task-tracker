import { Plus } from 'lucide-react'
import { useState } from 'react'
import { useParams } from 'react-router'
import { useOrgsListQuery } from '@/api/enhanced'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { CreateTagDialog } from './CreateTagDialog'

export function TagsPage() {
  const { orgSlug } = useParams()
  const { data, isLoading, isFetching, isError } = useOrgsListQuery({})
  const org = data?.orgs.find((o) => o.slug === orgSlug)

  if (org) return <Tags orgId={org.id} orgName={org.name} canCreate={org.role !== 'viewer'} />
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

interface TagsProps {
  orgId: string
  orgName: string
  canCreate: boolean
}

function Tags({ orgId, orgName, canCreate }: TagsProps) {
  const [creating, setCreating] = useState(false)
  return (
    <section className="space-y-8">
      <PageHeader
        title="Tags"
        description={`Shared by every project in ${orgName}.`}
        actions={
          canCreate && (
            <Button onClick={() => setCreating(true)}>
              <Plus aria-hidden />
              New tag
            </Button>
          )
        }
      />
      {/* Replaced by the list of the org's tags once tags.list exists. */}
      <p className="text-sm text-muted-foreground">The organization's tags will be listed here.</p>
      {canCreate && <CreateTagDialog open={creating} orgId={orgId} onOpenChange={setCreating} />}
    </section>
  )
}
