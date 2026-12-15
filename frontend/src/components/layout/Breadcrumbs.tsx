import { ChevronRight } from 'lucide-react'
import { Link, useLocation } from 'react-router'
import { useWorkspace } from '@/auth/useWorkspace'
import { cn } from '@/lib/utils'
import { useCurrentPlace } from './useCurrentPlace'

interface Crumb {
  label: string
  /** Left out for a crumb that is not a link. */
  to?: string
}

/** The trail from the team down to the current page, built from the address. */
function crumbsFor(pathname: string, place: ReturnType<typeof useCurrentPlace>): Crumb[] {
  const { team, project } = place
  // A task opened from the dashboard is a sheet over it.
  if (pathname === '/' || pathname.startsWith('/tasks/')) return [{ label: 'Dashboard', to: '/' }]
  if (pathname === '/people') return [{ label: 'People', to: '/people' }]
  if (pathname === '/help') return [{ label: 'Help', to: '/help' }]
  if (!team) return []
  const teamPath = `/teams/${team.slug}`
  const rest = pathname.slice(teamPath.length).split('/').filter(Boolean)
  // A team has no page of its own: its crumb opens its projects.
  const crumbs: Crumb[] = [{ label: team.name, to: `${teamPath}/projects` }]
  if (rest[0] === 'tags') crumbs.push({ label: 'Tags', to: `${teamPath}/tags` })
  if (rest[0] === 'members') crumbs.push({ label: 'Members', to: `${teamPath}/members` })
  if (rest[0] === 'webhooks') crumbs.push({ label: 'Webhooks', to: `${teamPath}/webhooks` })
  if (rest[0] === 'audit-log') crumbs.push({ label: 'Audit log', to: `${teamPath}/audit-log` })
  if (rest[0] === 'projects') {
    crumbs.push({ label: 'Projects', to: `${teamPath}/projects` })
    // A project is its task list, so its crumb is the last one (an open task is a sheet).
    if (project)
      crumbs.push({ label: project.name, to: `${teamPath}/projects/${project.key}/tasks` })
  }
  return crumbs
}

export function Breadcrumbs() {
  const { pathname } = useLocation()
  const place = useCurrentPlace()
  const workspace = useWorkspace()
  const pageCrumbs = crumbsFor(pathname, place)
  if (pageCrumbs.length === 0) return null
  // Every trail starts at the workspace, whose page is the dashboard.
  const crumbs = workspace ? [{ label: workspace.name, to: '/' }, ...pageCrumbs] : pageCrumbs

  return (
    <nav aria-label="Breadcrumb" className="min-w-0">
      <ol className="flex min-w-0 items-center gap-1.5 text-sm text-muted-foreground">
        {crumbs.map((c, i) => {
          const last = i === crumbs.length - 1
          return (
            <li
              // By position: crumbs can share an address (a team and its Projects, the
              // workspace and the Dashboard), and duplicate keys leave stale crumbs behind.
              key={i}
              // Phones keep only the parent and the current page.
              className={cn(
                'flex min-w-0 items-center gap-1.5',
                i < crumbs.length - 2 && 'max-sm:hidden',
              )}
            >
              {i > 0 && (
                <ChevronRight
                  aria-hidden
                  className={cn(
                    'size-3.5 shrink-0 opacity-50',
                    i === crumbs.length - 2 && 'max-sm:hidden',
                  )}
                />
              )}
              {last ? (
                <span aria-current="page" className="truncate font-medium text-foreground">
                  {c.label}
                </span>
              ) : c.to ? (
                <Link
                  to={c.to}
                  className="truncate rounded-sm transition-colors hover:text-foreground"
                >
                  {c.label}
                </Link>
              ) : (
                <span className="truncate">{c.label}</span>
              )}
            </li>
          )
        })}
      </ol>
    </nav>
  )
}
