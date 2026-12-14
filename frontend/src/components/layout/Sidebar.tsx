import {
  FolderKanban,
  LayoutDashboard,
  type LucideIcon,
  ScrollText,
  Tags,
  UserRound,
  Users,
  Webhook,
} from 'lucide-react'
import type { ReactNode } from 'react'
import { NavLink, useLocation } from 'react-router'
import { useWorkspace } from '@/auth/useWorkspace'
import { tintFor } from '@/components/keyTint'
import { cn } from '@/lib/utils'
import { TeamSwitcher } from './TeamSwitcher'
import { ThemeToggle } from './ThemeToggle'
import { UserMenu } from './UserMenu'
import { useCurrentPlace, useRailTeam } from './useCurrentPlace'

/**
 * The navigation rail, widest scope first: the workspace (its name and its people), then the team
 * switcher and the team's pages, the open project, and the user.
 */
export function Sidebar() {
  const { project } = useCurrentPlace()
  const team = useRailTeam()
  const teamPath = team ? `/teams/${team.slug}` : ''

  return (
    <div className="flex h-full flex-col gap-6 bg-sidebar px-3 py-4 text-sidebar-foreground">
      {/* The workspace holds every team, so it heads the rail and its pages come first. */}
      <div className="space-y-3">
        <WorkspaceHeader />
        <nav aria-label="Workspace">
          <ul className="space-y-0.5">
            <RailLink to="/" icon={LayoutDashboard} alsoUnder="/tasks/">
              Dashboard
            </RailLink>
            <RailLink to="/people" icon={UserRound}>
              People
            </RailLink>
          </ul>
        </nav>
      </div>
      <div className="-mt-1 border-t border-sidebar-border pt-5">
        <TeamSwitcher />
      </div>
      {team && (
        <nav aria-label="Team" className="-mt-2">
          <ul className="space-y-0.5">
            <RailLink to={`${teamPath}/projects`} icon={FolderKanban}>
              Projects
            </RailLink>
            <RailLink to={`${teamPath}/tags`} icon={Tags}>
              Tags
            </RailLink>
            {team.role === 'owner' && (
              <>
                <RailLink to={`${teamPath}/members`} icon={Users}>
                  Members
                </RailLink>
                <RailLink to={`${teamPath}/webhooks`} icon={Webhook}>
                  Webhooks
                </RailLink>
                <RailLink to={`${teamPath}/audit-log`} icon={ScrollText}>
                  Audit log
                </RailLink>
              </>
            )}
          </ul>
        </nav>
      )}
      {project && (
        <nav aria-label="Project" className="border-t border-sidebar-border pt-5">
          <ul>
            <RailLink to={`${teamPath}/projects/${project.key}/tasks`} partial>
              <span
                aria-hidden
                className={cn('size-2.5 shrink-0 rounded-[3px]', tintFor(project.key))}
              />
              <span className="truncate">{project.name}</span>
            </RailLink>
          </ul>
        </nav>
      )}
      <div className="mt-auto flex items-center gap-1 border-t border-sidebar-border pt-3">
        <UserMenu />
        <ThemeToggle />
      </div>
    </div>
  )
}

/** The product mark and name; light text, for dark backgrounds. */
export function Brand() {
  return (
    <div className="flex items-center gap-2.5 px-2.5 pt-1">
      <BrandMark />
      <span className="font-heading text-lg font-bold tracking-tight text-white [font-stretch:85%]">
        Task Tracker
      </span>
    </div>
  )
}

/** The rail's head: the workspace's name, where the product name would be. */
function WorkspaceHeader() {
  const workspace = useWorkspace()
  return (
    <div className="flex items-center gap-2.5 px-2.5 pt-1">
      <BrandMark />
      {workspace ? (
        <p
          className={
            'min-w-0 truncate font-heading text-lg font-bold tracking-tight text-white ' +
            '[font-stretch:85%]'
          }
        >
          {workspace.name}
        </p>
      ) : (
        // Holds the line while `users.me` loads, so the rail doesn't jump.
        <span aria-hidden className="my-1.5 block h-4 w-28 rounded bg-sidebar-accent" />
      )}
    </div>
  )
}

function BrandMark() {
  return (
    <span
      aria-hidden
      className="grid size-6 shrink-0 grid-cols-2 gap-0.5 rounded-md bg-sidebar-accent p-1"
    >
      <span className="rounded-[2px] bg-signal" />
      <span className="rounded-[2px] bg-sidebar-foreground/40" />
      <span className="rounded-[2px] bg-sidebar-foreground/40" />
      <span className="rounded-[2px] bg-sidebar-foreground/40" />
    </span>
  )
}

interface RailLinkProps {
  to: string
  /** Left out when the children bring their own mark (the project's color). */
  icon?: LucideIcon
  children: ReactNode
  /** Stay highlighted on pages below this one (e.g. an open task under Tasks). */
  partial?: boolean
  /** Also highlighted on pages under this path (a task opened over the dashboard). */
  alsoUnder?: string
}

function RailLink({ to, icon: Icon, children, partial, alsoUnder }: RailLinkProps) {
  const { pathname } = useLocation()
  const isUnder = alsoUnder !== undefined && pathname.startsWith(alsoUnder)
  return (
    <li>
      <NavLink
        to={to}
        end={!partial}
        className={({ isActive: isHere }) => {
          const isActive = isHere || isUnder
          return cn(
            'relative flex h-9 items-center gap-3 rounded-md px-2.5 text-sm transition-colors',
            'outline-none focus-visible:ring-2 focus-visible:ring-sidebar-ring',
            isActive
              ? 'bg-sidebar-accent font-medium text-white'
              : 'hover:bg-sidebar-accent/60 hover:text-white',
          )
        }}
      >
        {({ isActive }) => (
          <>
            {/* The signal bar on the rail's edge marks where the user is. */}
            {(isActive || isUnder) && (
              <span
                aria-hidden
                className="absolute inset-y-2 -left-3 w-1 rounded-r-full bg-signal"
              />
            )}
            {Icon && <Icon aria-hidden className="size-4 opacity-80" />}
            {children}
          </>
        )}
      </NavLink>
    </li>
  )
}
