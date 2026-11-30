import { useState } from 'react'
import { Link, useParams } from 'react-router'
import {
  useOrgsChangeMemberRoleMutation,
  useOrgsListMembersQuery,
  useOrgsListQuery,
} from '@/api/enhanced'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { apiError } from '@/api/errors'
import type { Role } from '@/api/generated'
import { AddMemberForm } from './AddMemberForm'
import { ROLES } from './schemas'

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
  const [changeRole] = useOrgsChangeMemberRoleMutation()
  const [roleError, setRoleError] = useState<string | null>(null)

  const onRoleChange = async (userId: string, role: Role) => {
    setRoleError(null)
    try {
      await changeRole({
        orgsChangeMemberRoleRequest: { org_id: orgId, user_id: userId, role },
      }).unwrap()
    } catch (err) {
      setRoleError(roleChangeMessage(apiError(err).code))
    }
  }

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
      {roleError && (
        <p role="alert" className="text-sm text-destructive">
          {roleError}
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
                <td className="py-2">
                  <select
                    aria-label={`Role for ${m.full_name}`}
                    value={m.role}
                    onChange={(e) => void onRoleChange(m.user_id, e.target.value as Role)}
                    className="h-8 rounded-lg border border-input bg-background px-2.5 text-sm"
                  >
                    {ROLES.map((role) => (
                      <option key={role} value={role}>
                        {role}
                      </option>
                    ))}
                  </select>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}

function roleChangeMessage(code: string | undefined): string {
  if (code === 'last_owner') return 'An organization needs at least one owner.'
  return 'Could not change the role. Please try again.'
}
