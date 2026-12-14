import { skipToken } from '@reduxjs/toolkit/query'
import { useParams } from 'react-router'
import { useTeamsListQuery, useProjectsGetQuery } from '@/api/enhanced'
import type { TeamOut, ProjectOut } from '@/api/generated'
import { useAppSelector } from '@/app/store'
import { selectCurrentTeamSlug } from '@/ui/uiSlice'

export interface CurrentPlace {
  /** The team in the address, once it is known to be one of the user's. */
  team?: TeamOut
  /** The project in the address, once loaded (shares the page's own cache entry). */
  project?: ProjectOut
  /** The project key in the address, known before the project loads. */
  projectKey?: string
}

/** Where the user is, read from the address, for the sidebar and the breadcrumbs. */
export function useCurrentPlace(): CurrentPlace {
  const { teamSlug, projectKey } = useParams()
  const { data: teams } = useTeamsListQuery({})
  const team = teamSlug ? teams?.teams.find((o) => o.slug === teamSlug) : undefined
  const { data } = useProjectsGetQuery(
    team && projectKey ? { teamId: team.id, key: projectKey } : skipToken,
  )
  return { team, project: team && projectKey ? data?.project : undefined, projectKey }
}

/**
 * The team the sidebar works in: the one in the address, else the one last visited, else the
 * user's first, so pages outside any team (Dashboard, People) keep the switcher and the team's
 * links.
 */
export function useRailTeam(): TeamOut | undefined {
  const { team } = useCurrentPlace()
  const rememberedSlug = useAppSelector(selectCurrentTeamSlug)
  const { data: teams } = useTeamsListQuery({})
  return team ?? teams?.teams.find((o) => o.slug === rememberedSlug) ?? teams?.teams[0]
}
