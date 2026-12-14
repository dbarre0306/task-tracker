import { act, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'
import { setCurrentOrgSlug } from '@/ui/uiSlice'

const orgs = [
  { id: '00000000-0000-4000-8000-000000000010', name: 'Acme', slug: 'acme', role: 'owner' },
  { id: '00000000-0000-4000-8000-000000000011', name: 'Beta', slug: 'beta', role: 'contributor' },
]

function withOrgs() {
  server.use(
    http.get('/api/orgs.list', () => HttpResponse.json({ ok: true, orgs, response_metadata: {} })),
  )
}

describe('OrgSwitcher', () => {
  it('shows the remembered org and switches to another', async () => {
    withOrgs()
    const { store, router } = renderApp(['/people'])
    act(() => {
      store.dispatch(setCurrentOrgSlug('acme'))
    })
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: 'Acme' }))
    await u.click(await screen.findByRole('menuitem', { name: 'Beta' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/orgs/beta/projects'))
    expect(store.getState().ui.currentOrgSlug).toBe('beta')
    expect(await screen.findByRole('button', { name: 'Beta' })).toBeInTheDocument()
  })

  it('shows the first org when none is remembered', async () => {
    withOrgs()
    renderApp(['/people'])
    expect(await screen.findByRole('button', { name: 'Acme' })).toBeInTheDocument()
  })

  it('opens the create dialog even with no organizations', async () => {
    renderApp(['/'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: 'Select organization' }))
    await u.click(await screen.findByRole('menuitem', { name: /create organization/i }))
    expect(await screen.findByRole('dialog')).toBeInTheDocument()
    expect(screen.getByLabelText('Slug')).toBeInTheDocument()
  })
})
