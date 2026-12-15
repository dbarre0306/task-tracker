import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'
import { setCurrentTeamSlug } from '@/ui/uiSlice'

const teams = [
  { id: '00000000-0000-4000-8000-000000000010', name: 'Acme', slug: 'acme', role: 'owner' },
]

describe('Sidebar', () => {
  it('heads the rail with the workspace, its People above the team switcher', async () => {
    renderApp(['/people'])
    const workspaceNav = await screen.findByRole('navigation', { name: 'Workspace' })
    // The workspace's name and its pages are one group, at the head of the rail.
    const group = within(workspaceNav.parentElement!)
    expect(await group.findByText('Blue Harbor')).toBeInTheDocument()
    expect(within(workspaceNav).getByRole('link', { name: 'People' })).toBeInTheDocument()
    expect(within(workspaceNav).getByRole('link', { name: 'Dashboard' })).toHaveAttribute(
      'href',
      '/',
    )
  })

  it("lists the team's pages, with no overview of its own", async () => {
    server.use(
      http.get('/api/teams.list', () =>
        HttpResponse.json({ ok: true, teams, response_metadata: {} }),
      ),
    )
    renderApp(['/people'])
    // No team remembered: the rail falls back to the first one.
    const teamNav = await screen.findByRole('navigation', { name: 'Team' })
    expect(within(teamNav).queryByRole('link', { name: 'Overview' })).not.toBeInTheDocument()
    expect(within(teamNav).getByRole('link', { name: 'Projects' })).toBeInTheDocument()
  })

  it("keeps the remembered team's links on a page outside any team", async () => {
    server.use(
      http.get('/api/teams.list', () =>
        HttpResponse.json({ ok: true, teams, response_metadata: {} }),
      ),
      http.get('/api/users.list', () =>
        HttpResponse.json({ ok: true, people: [], has_more: false }),
      ),
    )
    const { store, router } = renderApp(['/people'])
    act(() => {
      store.dispatch(setCurrentTeamSlug('acme'))
    })
    const teamNav = await screen.findByRole('navigation', { name: 'Team' })
    await userEvent.setup().click(within(teamNav).getByRole('link', { name: 'Projects' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/teams/acme/projects'))
  })

  it('marks Projects, and names no project, inside a project', async () => {
    server.use(
      http.get('/api/teams.list', () =>
        HttpResponse.json({ ok: true, teams, response_metadata: {} }),
      ),
    )
    renderApp(['/teams/acme/projects/WEB/tasks'])
    const teamNav = await screen.findByRole('navigation', { name: 'Team' })
    expect(within(teamNav).getByRole('link', { name: 'Projects' })).toHaveAttribute(
      'aria-current',
      'page',
    )
    expect(screen.queryByRole('navigation', { name: 'Project' })).not.toBeInTheDocument()
  })
})
