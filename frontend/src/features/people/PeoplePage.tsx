import { UserPlus } from 'lucide-react'
import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { useTeamsListQuery, useUsersListQuery } from '@/api/enhanced'
import type { TeamOut, PersonOut, UsersListResponse } from '@/api/generated'
import { useWorkspace } from '@/auth/useWorkspace'
import { DataTable, EmptyState, TD, TH, TR } from '@/components/DataTable'
import { PageHeader } from '@/components/layout/PageHeader'
import { SearchBox } from '@/components/SearchBox'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'
import { CreatePersonDialog } from './CreatePersonDialog'
import { PEOPLE_SEARCH_MAX } from './schemas'

/** Everyone in the workspace, the teams each is in, and (for team owners) a way to add people. */
export function PeoplePage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const search = searchParams.get('search') ?? ''
  const { data: teams } = useTeamsListQuery({})
  const canCreate = ownsATeam(teams?.teams ?? [])
  // An empty search is left out of the request rather than sent empty.
  const { data, isLoading, isError } = useUsersListQuery({ search: search || undefined })
  const [creating, setCreating] = useState(false)
  const workspace = useWorkspace()
  // Keystrokes replace the address instead of piling up history entries.
  const onSearch = (next: string) =>
    setSearchParams(next ? { search: next } : {}, { replace: true })

  return (
    <section className="space-y-6">
      <PageHeader
        title={workspace ? `People in ${workspace.name}` : 'People'}
        description={
          'Everyone in this workspace, across all its teams. ' +
          'They all sign in with the same password as you.'
        }
        actions={
          canCreate && (
            <Button size="lg" onClick={() => setCreating(true)}>
              <UserPlus aria-hidden />
              Create person
            </Button>
          )
        }
      />
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
        <div role="search">
          <SearchBox
            label="Search people"
            placeholder="Search name or email"
            maxLength={PEOPLE_SEARCH_MAX}
            search={search}
            onSearch={onSearch}
          />
        </div>
        {data && <Capacity page={data} />}
      </div>
      {isLoading && <Skeleton className="h-24 w-full" />}
      {isError && (
        <p role="alert" className="text-destructive">
          Could not load people.
        </p>
      )}
      {data && data.people.length === 0 && (
        <EmptyState>{search ? 'No one matches this search.' : 'No people yet.'}</EmptyState>
      )}
      {data && data.people.length > 0 && (
        <DataTable>
          <thead>
            <tr>
              <th className={TH}>Name</th>
              <th className={TH}>Sign-in email</th>
              <th className={TH}>Teams</th>
            </tr>
          </thead>
          <tbody>
            {data.people.map((person) => (
              <PersonRow key={person.user_id} person={person} myTeams={teams?.teams ?? []} />
            ))}
          </tbody>
        </DataTable>
      )}
      {data?.has_more && (
        <p className="text-sm text-muted-foreground">
          Showing the first {data.people.length} people. Search to narrow the list.
        </p>
      )}
      {canCreate && <CreatePersonDialog open={creating} onOpenChange={setCreating} />}
    </section>
  )
}

interface RowProps {
  person: PersonOut
  /** The viewer's own teams: only those link, as the others would be "not found" for them. */
  myTeams: TeamOut[]
}

function PersonRow({ person, myTeams }: RowProps) {
  return (
    <tr className={TR}>
      <td className={cn(TD, 'font-medium whitespace-nowrap')}>{person.full_name}</td>
      <td className={cn(TD, 'text-muted-foreground')}>{person.email}</td>
      <td className={TD}>
        {person.teams.length === 0 ? (
          <span className="text-muted-foreground">Not in a team yet</span>
        ) : (
          <ul className="flex flex-wrap gap-x-4 gap-y-1">
            {person.teams.map((team) => (
              <li key={team.team_id} className="whitespace-nowrap">
                {isOneOf(team.team_id, myTeams) ? (
                  <Link to={`/teams/${team.slug}`} className="underline-offset-4 hover:underline">
                    {team.name}
                  </Link>
                ) : (
                  team.name
                )}{' '}
                <span className="text-muted-foreground">· {team.role}</span>
              </li>
            ))}
          </ul>
        )}
      </td>
    </tr>
  )
}

/** How full the workspace is: the whole of it, whatever the search. */
function Capacity({ page }: { page: UsersListResponse }) {
  const { people_count: count, people_limit: limit } = page
  return (
    <p className="text-sm text-muted-foreground tabular-nums">
      {count} of {limit} people
      {isWorkspaceFull(count, limit) && '. The workspace is full.'}
    </p>
  )
}

/** `users.create` refuses past the cap, so there is no room for anyone else. */
function isWorkspaceFull(count: number, limit: number): boolean {
  return count >= limit
}

/** Only owners of a team may create people (users.create checks the same rule). */
function ownsATeam(teams: TeamOut[]): boolean {
  return teams.some((team) => team.role === 'owner')
}

function isOneOf(teamId: string, teams: TeamOut[]): boolean {
  return teams.some((team) => team.id === teamId)
}
