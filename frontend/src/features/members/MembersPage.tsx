import { Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useParams } from 'react-router'
import {
  useTeamsChangeMemberRoleMutation,
  useTeamsListMembersQuery,
  useTeamsListQuery,
  useTeamsRemoveMemberMutation,
  useTeamsSetMemberWipLimitMutation,
} from '@/api/enhanced'
import { DataTable, TD, TH, TR } from '@/components/DataTable'
import { PageHeader } from '@/components/layout/PageHeader'
import { RowActionButton } from '@/components/RowActionButton'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { cn } from '@/lib/utils'
import { apiError } from '@/api/errors'
import type { Role, TeamMemberOut } from '@/api/generated'
import { AddMemberDialog } from './AddMemberForm'
import { MakeViewerDialog } from './MakeViewerDialog'
import { RemoveMemberDialog } from './RemoveMemberDialog'
import { ROLES } from './schemas'
import { WipLimitField } from './WipLimitField'

export function MembersPage() {
  const { teamSlug } = useParams()
  const { data, isLoading, isFetching, isError } = useTeamsListQuery({})
  const team = data?.teams.find((o) => o.slug === teamSlug)

  if (team) {
    return <MembersTable teamId={team.id} teamName={team.name} canManage={team.role === 'owner'} />
  }
  if (isLoading || isFetching) return <Skeleton className="h-8 w-48" />
  if (isError) {
    return (
      <p role="alert" className="text-destructive">
        Could not load teams.
      </p>
    )
  }
  return <NotFoundPage />
}

/** The team's members; owners also change roles and WIP limits, add and remove people. */
function MembersTable({
  teamId,
  teamName,
  canManage,
}: {
  teamId: string
  teamName: string
  canManage: boolean
}) {
  const { data, isLoading, isError } = useTeamsListMembersQuery({ teamId })
  const [changeRole] = useTeamsChangeMemberRoleMutation()
  const [removeMember] = useTeamsRemoveMemberMutation()
  const [setWipLimit] = useTeamsSetMemberWipLimitMutation()
  const [actionError, setActionError] = useState<string | null>(null)
  const [pendingRemoval, setPendingRemoval] = useState<TeamMemberOut | null>(null)
  const [pendingViewer, setPendingViewer] = useState<TeamMemberOut | null>(null)

  const changeRoleNow = async (userId: string, role: Role) => {
    setActionError(null)
    try {
      await changeRole({
        teamsChangeMemberRoleRequest: { team_id: teamId, user_id: userId, role },
      }).unwrap()
    } catch (err) {
      setActionError(memberActionMessage(apiError(err).code))
    }
  }

  const onRoleChange = (member: TeamMemberOut, role: Role) => {
    if (losesTasks(member, role)) setPendingViewer(member)
    else void changeRoleNow(member.user_id, role)
  }

  const confirmViewer = () => {
    if (!pendingViewer) return
    const { user_id: userId } = pendingViewer
    setPendingViewer(null)
    void changeRoleNow(userId, 'viewer')
  }

  const onWipLimitChange = async (userId: string, wipLimit: number | null) => {
    setActionError(null)
    try {
      await setWipLimit({
        teamsSetMemberWipLimitRequest: { team_id: teamId, user_id: userId, wip_limit: wipLimit },
      }).unwrap()
      return true
    } catch (err) {
      setActionError(memberActionMessage(apiError(err).code))
      return false
    }
  }

  const confirmRemoval = async () => {
    if (!pendingRemoval) return
    const { user_id: userId } = pendingRemoval
    setPendingRemoval(null)
    setActionError(null)
    try {
      await removeMember({
        teamsRemoveMemberRequest: { team_id: teamId, user_id: userId },
      }).unwrap()
    } catch (err) {
      setActionError(memberActionMessage(apiError(err).code))
    }
  }

  const soleOwnerId = findSoleOwnerId(data?.members ?? [])

  return (
    <section className="space-y-6">
      <PageHeader
        title="Members"
        description={`People in ${teamName}, their roles and their WIP limits.`}
        actions={canManage && <AddMemberDialog teamId={teamId} teamName={teamName} />}
      />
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
        <DataTable>
          <thead>
            <tr>
              <th className={TH}>Name</th>
              <th className={TH}>Email</th>
              <th className={TH}>Role</th>
              <th className={TH}>
                <abbr title="Work in progress" className="no-underline">
                  WIP
                </abbr>{' '}
                limit
              </th>
              {canManage && (
                <th className={TH}>
                  <span className="sr-only">Actions</span>
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            {data.members.map((m) => (
              <tr key={m.user_id} className={TR}>
                <td className={cn(TD, 'align-middle font-medium whitespace-nowrap')}>
                  {m.full_name}
                </td>
                <td className={cn(TD, 'align-middle text-muted-foreground')}>{m.email}</td>
                {canManage ? (
                  <>
                    <td className={cn(TD, 'py-2 align-middle')}>
                      <select
                        aria-label={`Role for ${m.full_name}`}
                        disabled={m.user_id === soleOwnerId}
                        aria-describedby={
                          m.user_id === soleOwnerId ? SOLE_OWNER_NOTE_ID : undefined
                        }
                        value={m.role}
                        onChange={(e) => onRoleChange(m, e.target.value as Role)}
                        className={
                          'h-8 rounded-lg border border-input bg-surface px-2 text-sm outline-none ' +
                          'focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 ' +
                          'disabled:opacity-60'
                        }
                      >
                        {ROLES.map((role) => (
                          <option key={role} value={role}>
                            {role}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className={cn(TD, 'py-2 align-middle')}>
                      <WipLimitField
                        memberName={m.full_name}
                        wipLimit={m.wip_limit}
                        onSave={(limit) => onWipLimitChange(m.user_id, limit)}
                      />
                    </td>
                    <td className={cn(TD, 'py-1 text-right align-middle')}>
                      <RowActionButton
                        icon={Trash2}
                        tooltip="Remove"
                        label={`Remove ${m.full_name}`}
                        disabled={m.user_id === soleOwnerId}
                        describedBy={m.user_id === soleOwnerId ? SOLE_OWNER_NOTE_ID : undefined}
                        onClick={() => setPendingRemoval(m)}
                      />
                    </td>
                  </>
                ) : (
                  <>
                    <td className={cn(TD, 'align-middle')}>{m.role}</td>
                    <td className={cn(TD, 'align-middle tabular-nums')}>
                      {m.wip_limit ?? <span className="text-muted-foreground">No limit</span>}
                    </td>
                  </>
                )}
              </tr>
            ))}
          </tbody>
        </DataTable>
      )}
      {canManage && soleOwnerId && (
        <p id={SOLE_OWNER_NOTE_ID} className="text-sm text-muted-foreground">
          The only owner can&apos;t be demoted or removed. Make someone else an owner first.
        </p>
      )}
      <MakeViewerDialog
        member={pendingViewer}
        onConfirm={confirmViewer}
        onCancel={() => setPendingViewer(null)}
      />
      <RemoveMemberDialog
        member={pendingRemoval}
        teamName={teamName}
        onConfirm={() => void confirmRemoval()}
        onCancel={() => setPendingRemoval(null)}
      />
    </section>
  )
}

const SOLE_OWNER_NOTE_ID = 'sole-owner-note'

/** The user id of the team's only owner, or null when there are several (or none). */
function findSoleOwnerId(members: TeamMemberOut[]): string | null {
  const owners = members.filter((m) => m.role === 'owner')
  return owners.length === 1 ? owners[0].user_id : null
}

/** Whether giving the member this role takes them off open tasks (a viewer can't have any). */
function losesTasks(member: TeamMemberOut, role: Role): boolean {
  return role === 'viewer' && member.open_tasks > 0
}

function memberActionMessage(code: string | undefined): string {
  if (code === 'last_owner') return 'A team needs at least one owner.'
  return 'Could not update the member. Please try again.'
}
