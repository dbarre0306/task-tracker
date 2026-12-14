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
import { NavLink } from 'react-router'
import { tintFor } from '@/components/keyTint'
import { cn } from '@/lib/utils'
import { OrgSwitcher } from './OrgSwitcher'
import { ThemeToggle } from './ThemeToggle'
import { UserMenu } from './UserMenu'
import { useCurrentPlace, useRailOrg } from './useCurrentPlace'

/** The navigation rail: brand, org switcher, the org's pages, the open project, and the user. */
export function Sidebar() {
  const { project } = useCurrentPlace()
  const org = useRailOrg()
  const orgPath = org ? `/orgs/${org.slug}` : ''

  return (
    <div className="flex h-full flex-col gap-6 bg-sidebar px-3 py-4 text-sidebar-foreground">
      <Brand />
      {/* Above the org switcher: the workspace holds every org. */}
      <nav aria-label="Workspace" className="-mb-3">
        <ul>
          <RailLink to="/people" icon={UserRound}>
            People
          </RailLink>
        </ul>
      </nav>
      <OrgSwitcher />
      {org && (
        <nav aria-label="Organization" className="-mt-2">
          <ul className="space-y-0.5">
            <RailLink to={orgPath} icon={LayoutDashboard}>
              Overview
            </RailLink>
            <RailLink to={`${orgPath}/projects`} icon={FolderKanban}>
              Projects
            </RailLink>
            <RailLink to={`${orgPath}/tags`} icon={Tags}>
              Tags
            </RailLink>
            {org.role === 'owner' && (
              <>
                <RailLink to={`${orgPath}/members`} icon={Users}>
                  Members
                </RailLink>
                <RailLink to={`${orgPath}/webhooks`} icon={Webhook}>
                  Webhooks
                </RailLink>
                <RailLink to={`${orgPath}/audit-log`} icon={ScrollText}>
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
            <RailLink to={`${orgPath}/projects/${project.key}/tasks`} partial>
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
      <span
        aria-hidden
        className="grid size-6 grid-cols-2 gap-0.5 rounded-md bg-sidebar-accent p-1"
      >
        <span className="rounded-[2px] bg-signal" />
        <span className="rounded-[2px] bg-sidebar-foreground/40" />
        <span className="rounded-[2px] bg-sidebar-foreground/40" />
        <span className="rounded-[2px] bg-sidebar-foreground/40" />
      </span>
      <span className="font-heading text-lg font-bold tracking-tight text-white [font-stretch:85%]">
        Task Tracker
      </span>
    </div>
  )
}

interface RailLinkProps {
  to: string
  /** Left out when the children bring their own mark (the project's color). */
  icon?: LucideIcon
  children: ReactNode
  /** Stay highlighted on pages below this one (e.g. an open task under Tasks). */
  partial?: boolean
}

function RailLink({ to, icon: Icon, children, partial }: RailLinkProps) {
  return (
    <li>
      <NavLink
        to={to}
        end={!partial}
        className={({ isActive }) =>
          cn(
            'relative flex h-9 items-center gap-3 rounded-md px-2.5 text-sm transition-colors',
            'outline-none focus-visible:ring-2 focus-visible:ring-sidebar-ring',
            isActive
              ? 'bg-sidebar-accent font-medium text-white'
              : 'hover:bg-sidebar-accent/60 hover:text-white',
          )
        }
      >
        {({ isActive }) => (
          <>
            {/* The signal bar on the rail's edge marks where the user is. */}
            {isActive && (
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
