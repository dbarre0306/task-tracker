import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'
import { setCurrentOrgSlug } from '@/ui/uiSlice'

const orgs = [
  { id: '00000000-0000-4000-8000-000000000010', name: 'Acme', slug: 'acme', role: 'owner' },
]

describe('Sidebar', () => {
  it("keeps the remembered org's links on a page outside any org", async () => {
    server.use(
      http.get('/api/orgs.list', () =>
        HttpResponse.json({ ok: true, orgs, response_metadata: {} }),
      ),
      http.get('/api/users.list', () =>
        HttpResponse.json({ ok: true, people: [], has_more: false }),
      ),
    )
    const { store, router } = renderApp(['/people'])
    act(() => {
      store.dispatch(setCurrentOrgSlug('acme'))
    })
    const orgNav = await screen.findByRole('navigation', { name: 'Organization' })
    await userEvent.setup().click(within(orgNav).getByRole('link', { name: 'Projects' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/orgs/acme/projects'))
  })
})
