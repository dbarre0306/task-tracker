import { CheckIcon, ChevronsUpDownIcon, PlusIcon } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { useTeamsListQuery } from '@/api/enhanced'
import { useAppDispatch } from '@/app/store'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { CreateTeamDialog } from '@/features/teams/CreateTeamDialog'
import { useWorkspace } from '@/auth/useWorkspace'
import { setCurrentTeamSlug } from '@/ui/uiSlice'
import { useRailTeam } from './useCurrentPlace'

/** Sidebar menu to switch between the user's teams or create a new one. */
export function TeamSwitcher() {
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const { data } = useTeamsListQuery({})
  const [createOpen, setCreateOpen] = useState(false)

  const teams = data?.teams ?? []
  const current = useRailTeam()
  const workspace = useWorkspace()

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger
          className={
            'flex h-11 w-full items-center gap-2.5 rounded-lg border border-sidebar-border ' +
            'bg-sidebar-accent/40 px-2 text-left text-sm font-medium text-white outline-none ' +
            'transition-colors hover:bg-sidebar-accent focus-visible:ring-2 ' +
            'focus-visible:ring-sidebar-ring'
          }
        >
          <TeamMonogram name={current?.name} />
          <span className="min-w-0 flex-1 truncate">{current?.name ?? 'Select team'}</span>
          <ChevronsUpDownIcon aria-hidden className="size-4 shrink-0 opacity-60" />
        </DropdownMenuTrigger>
        <DropdownMenuContent align="start" className="min-w-56">
          {teams.length > 0 && (
            <>
              <DropdownMenuGroup>
                <DropdownMenuLabel>
                  {workspace ? `Teams in ${workspace.name}` : 'Teams'}
                </DropdownMenuLabel>
                {teams.map((team) => (
                  <DropdownMenuItem
                    key={team.id}
                    onClick={() => {
                      dispatch(setCurrentTeamSlug(team.slug))
                      void navigate(`/teams/${team.slug}/projects`)
                    }}
                  >
                    {team.name}
                    {team.slug === current?.slug && (
                      <CheckIcon aria-hidden className="ml-auto size-4" />
                    )}
                  </DropdownMenuItem>
                ))}
              </DropdownMenuGroup>
              <DropdownMenuSeparator />
            </>
          )}
          <DropdownMenuItem onClick={() => setCreateOpen(true)}>
            <PlusIcon aria-hidden className="size-4" />
            Create team…
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <CreateTeamDialog open={createOpen} onOpenChange={setCreateOpen} />
    </>
  )
}

/** The team's first letter on a marigold tile; a dashed tile while none is chosen. */
function TeamMonogram({ name }: { name?: string }) {
  if (!name) {
    return (
      <span
        aria-hidden
        className="size-7 shrink-0 rounded-md border border-dashed border-white/30"
      />
    )
  }
  return (
    <span
      aria-hidden
      className={
        'grid size-7 shrink-0 place-items-center rounded-md bg-signal font-heading text-sm ' +
        'font-bold text-signal-foreground'
      }
    >
      {name.charAt(0).toUpperCase()}
    </span>
  )
}
