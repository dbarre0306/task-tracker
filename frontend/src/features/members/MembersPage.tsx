import { useParams } from 'react-router'
import { useOrgsListQuery, useOrgsListMembersQuery } from '@/api/enhanced'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'

export function MembersPage() {
  const { orgSlug } = useParams()
  const { data, isLoading, isFetching, isError } = useOrgsListQuery({})
  const org = data?.orgs.find((o) => o.slug === orgSlug)

  if (org) return <MembersTable orgId={org.id} orgName={org.name} />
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

function MembersTable({ orgId, orgName }: { orgId: string; orgName: string }) {
  const { data, isLoading, isError } = useOrgsListMembersQuery({ orgId })

  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight">Members of {orgName}</h1>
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
