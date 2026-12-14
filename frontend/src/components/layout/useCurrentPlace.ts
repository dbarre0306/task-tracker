import { skipToken } from '@reduxjs/toolkit/query'
import { useParams } from 'react-router'
import { useOrgsListQuery, useProjectsGetQuery } from '@/api/enhanced'
import type { OrgOut, ProjectOut } from '@/api/generated'
import { useAppSelector } from '@/app/store'
import { selectCurrentOrgSlug } from '@/ui/uiSlice'

export interface CurrentPlace {
  /** The org in the address, once it is known to be one of the user's. */
  org?: OrgOut
  /** The project in the address, once loaded (shares the page's own cache entry). */
  project?: ProjectOut
  /** The project key in the address, known before the project loads. */
  projectKey?: string
}

/** Where the user is, read from the address, for the sidebar and the breadcrumbs. */
export function useCurrentPlace(): CurrentPlace {
  const { orgSlug, projectKey } = useParams()
  const { data: orgs } = useOrgsListQuery({})
  const org = orgSlug ? orgs?.orgs.find((o) => o.slug === orgSlug) : undefined
  const { data } = useProjectsGetQuery(
    org && projectKey ? { orgId: org.id, key: projectKey } : skipToken,
  )
  return { org, project: org && projectKey ? data?.project : undefined, projectKey }
}

/**
 * The org the sidebar works in: the one in the address, else the one last visited, else the
 * user's first, so pages outside any org (Dashboard, People) keep the switcher and the org's
 * links.
 */
export function useRailOrg(): OrgOut | undefined {
  const { org } = useCurrentPlace()
  const rememberedSlug = useAppSelector(selectCurrentOrgSlug)
  const { data: orgs } = useOrgsListQuery({})
  return org ?? orgs?.orgs.find((o) => o.slug === rememberedSlug) ?? orgs?.orgs[0]
}
