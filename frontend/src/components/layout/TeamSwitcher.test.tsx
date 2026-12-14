import { act, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'
import { setCurrentTeamSlug } from '@/ui/uiSlice'

const teams = [
  { id: '00000000-0000-4000-8000-000000000010', name: 'Acme', slug: 'acme', role: 'owner' },
  { id: '00000000-0000-4000-8000-000000000011', name: 'Beta', slug: 'beta', role: 'contributor' },
]

function withTeams() {
  server.use(
    http.get('/api/teams.list', () =>
      HttpResponse.json({ ok: true, teams, response_metadata: {} }),
    ),
  )
}

describe('TeamSwitcher', () => {
  it('shows the remembered team and switches to another', async () => {
    withTeams()
    const { store, router } = renderApp(['/people'])
    act(() => {
      store.dispatch(setCurrentTeamSlug('acme'))
    })
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: 'Acme' }))
    await u.click(await screen.findByRole('menuitem', { name: 'Beta' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/teams/beta/projects'))
    expect(store.getState().ui.currentTeamSlug).toBe('beta')
    expect(await screen.findByRole('button', { name: 'Beta' })).toBeInTheDocument()
  })

  it('shows the first team when none is remembered', async () => {
    withTeams()
    renderApp(['/people'])
    expect(await screen.findByRole('button', { name: 'Acme' })).toBeInTheDocument()
  })

  it('opens the create dialog even with no teams', async () => {
    renderApp(['/'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: 'Select team' }))
    await u.click(await screen.findByRole('menuitem', { name: /create team/i }))
    expect(await screen.findByRole('dialog')).toBeInTheDocument()
    expect(screen.getByLabelText('Slug')).toBeInTheDocument()
  })
})
