import { Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams } from 'react-router'
import {
  useOrgsChangeMemberRoleMutation,
  useOrgsListMembersQuery,
  useOrgsListQuery,
  useOrgsRemoveMemberMutation,
} from '@/api/enhanced'
import { RowActionButton } from '@/components/RowActionButton'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { apiError } from '@/api/errors'
import type { MemberOut, Role } from '@/api/generated'
import { AddMemberDialog } from './AddMemberForm'
import { RemoveMemberDialog } from './RemoveMemberDialog'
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
  const [removeMember] = useOrgsRemoveMemberMutation()
  const [actionError, setActionError] = useState<string | null>(null)
  const [pendingRemoval, setPendingRemoval] = useState<MemberOut | null>(null)

  const onRoleChange = async (userId: string, role: Role) => {
    setActionError(null)
    try {
      await changeRole({
        orgsChangeMemberRoleRequest: { org_id: orgId, user_id: userId, role },
      }).unwrap()
    } catch (err) {
      setActionError(memberActionMessage(apiError(err).code))
    }
  }

  const confirmRemoval = async () => {
    if (!pendingRemoval) return
    const { user_id: userId } = pendingRemoval
    setPendingRemoval(null)
    setActionError(null)
    try {
      await removeMember({ orgsRemoveMemberRequest: { org_id: orgId, user_id: userId } }).unwrap()
    } catch (err) {
      setActionError(memberActionMessage(apiError(err).code))
    }
  }

  const soleOwnerId = findSoleOwnerId(data?.members ?? [])

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold tracking-tight">Members of {orgName}</h1>
        <AddMemberDialog orgId={orgId} orgName={orgName} />
      </div>
      {isLoading && <Skeleton className="h-24 w-full" />}
      {isError && (
        <p role="alert" className="text-destructive">
          Could not load members.
        </p>
      )}
      {actionError && (
        <p role="alert" className="text-sm text-destructive">
          {actionError}
        </p>
      )}
      {data && (
        <table className="w-full text-left text-sm">
          <thead className="border-b text-muted-foreground">
            <tr>
              <th className="py-2 font-medium">Name</th>
              <th className="py-2 font-medium">Email</th>
              <th className="py-2 font-medium">Role</th>
              <th className="py-2">
                <span className="sr-only">Actions</span>
              </th>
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
                    disabled={m.user_id === soleOwnerId}
                    aria-describedby={m.user_id === soleOwnerId ? SOLE_OWNER_NOTE_ID : undefined}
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
                <td className="py-2 text-right">
                  <RowActionButton
                    icon={Trash2}
                    tooltip="Remove"
                    label={`Remove ${m.full_name}`}
                    disabled={m.user_id === soleOwnerId}
                    describedBy={m.user_id === soleOwnerId ? SOLE_OWNER_NOTE_ID : undefined}
                    onClick={() => setPendingRemoval(m)}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {soleOwnerId && (
        <p id={SOLE_OWNER_NOTE_ID} className="text-sm text-muted-foreground">
          The only owner can&apos;t be demoted or removed. Make someone else an owner first.
        </p>
      )}
      <RemoveMemberDialog
        memberName={pendingRemoval?.full_name ?? null}
        orgName={orgName}
        onConfirm={() => void confirmRemoval()}
        onCancel={() => setPendingRemoval(null)}
      />
    </section>
  )
}

const SOLE_OWNER_NOTE_ID = 'sole-owner-note'

/** The user id of the org's only owner, or null when there are several (or none). */
function findSoleOwnerId(members: MemberOut[]): string | null {
  const owners = members.filter((m) => m.role === 'owner')
  return owners.length === 1 ? owners[0].user_id : null
}

function memberActionMessage(code: string | undefined): string {
  if (code === 'last_owner') return 'An organization needs at least one owner.'
  return 'Could not update the member. Please try again.'
}
