import { Link, useParams } from 'react-router'
import { useOrgsListQuery, useOrgsListMembersQuery } from '@/api/enhanced'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { AddMemberForm } from './AddMemberForm'

export function MembersPage() {
  const { orgSlug } = useParams()
  const { data, isLoading, isFetching, isError } = useOrgsListQuery({})
  const org = data?.orgs.find((o) => o.slug === orgSlug)

  if (org) {
    return org.role === 'owner' ? (
      <MembersTable orgId={org.id} orgName={org.name} />
    ) : (
      <NotAvailable orgSlug={org.slug} />
    )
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

function NotAvailable({ orgSlug }: { orgSlug: string }) {
  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight">Members not available</h1>
      <p className="text-muted-foreground">Only organization owners can manage members.</p>
      <Button render={<Link to={`/orgs/${orgSlug}`} />}>Back to organization</Button>
    </section>
  )
}

function MembersTable({ orgId, orgName }: { orgId: string; orgName: string }) {
  const { data, isLoading, isError } = useOrgsListMembersQuery({ orgId })

  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight">Members of {orgName}</h1>
      <AddMemberForm orgId={orgId} />
      {isLoading && <Skeleton className="h-24 w-full" />}
      {isError && (
        <p role="alert" className="text-destructive">
          Could not load members.
        </p>
      )}
      {data && (
        <table className="w-full text-left text-sm">
          <thead className="border-b text-muted-foreground">
            <tr>
              <th className="py-2 font-medium">Name</th>
              <th className="py-2 font-medium">Email</th>
              <th className="py-2 font-medium">Role</th>
            </tr>
          </thead>
          <tbody>
            {data.members.map((m) => (
              <tr key={m.user_id} className="border-b">
                <td className="py-2">{m.full_name}</td>
                <td className="py-2">{m.email}</td>
                <td className="py-2">{m.role}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}
