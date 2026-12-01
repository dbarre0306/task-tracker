import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { delay, http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const acme = {
  id: '00000000-0000-4000-8000-000000000010',
  name: 'Acme',
  slug: 'acme',
  role: 'owner',
}

const list = (orgs: unknown[]) =>
  http.get('/api/orgs.list', () => HttpResponse.json({ ok: true, orgs, response_metadata: {} }))

describe('OrgPage', () => {
  it('shows the org resolved from the slug and remembers it', async () => {
    server.use(list([acme]))
    const { store } = renderApp(['/orgs/acme'])
    expect(await screen.findByRole('heading', { name: 'Acme' })).toBeInTheDocument()
    expect(screen.getByText(/owner/i)).toBeInTheDocument()
    await waitFor(() => expect(store.getState().ui.currentOrgSlug).toBe('acme'))
  })

  it('shows not-found for an unknown slug and does not remember it', async () => {
    server.use(list([acme]))
    const { store } = renderApp(['/orgs/nope'])
    expect(await screen.findByText(/page not found/i)).toBeInTheDocument()
    expect(store.getState().ui.currentOrgSlug).toBeNull()
  })

  it('does not flash not-found while the list loads', async () => {
    server.use(
      http.get('/api/orgs.list', async () => {
        await delay(50)
        return HttpResponse.json({ ok: true, orgs: [acme], response_metadata: {} })
      }),
    )
    renderApp(['/orgs/acme'])
    expect(screen.queryByText(/page not found/i)).not.toBeInTheDocument()
    expect(await screen.findByRole('heading', { name: 'Acme' })).toBeInTheDocument()
    expect(screen.queryByText(/page not found/i)).not.toBeInTheDocument()
  })

  it('does not flash not-found while the list refetches after create', async () => {
    let created = false
    server.use(
      http.get('/api/orgs.list', async () => {
        if (created) await delay(100)
        return HttpResponse.json({
          ok: true,
          orgs: created ? [acme] : [],
          response_metadata: {},
        })
      }),
      http.post('/api/orgs.create', () => {
        created = true
        return HttpResponse.json({ ok: true, org: acme })
      }),
    )
    const { router } = renderApp(['/'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: 'Select organization' }))
    await u.click(await screen.findByRole('menuitem', { name: /create organization/i }))
    await u.type(await screen.findByLabelText('Name'), 'Acme')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/orgs/acme'))
    expect(screen.queryByText(/page not found/i)).not.toBeInTheDocument()
    expect(await screen.findByRole('heading', { name: 'Acme' })).toBeInTheDocument()
  })

  it('links owners to the members page', async () => {
    server.use(list([acme]))
    renderApp(['/orgs/acme'])
    const link = await screen.findByRole('link', { name: 'Members' })
    expect(link).toHaveAttribute('href', '/orgs/acme/members')
  })

  it.each(['contributor', 'viewer'])('hides the members link from a %s', async (role) => {
    server.use(list([{ ...acme, role }]))
    renderApp(['/orgs/acme'])
    await screen.findByRole('heading', { name: 'Acme' })
    expect(screen.queryByRole('link', { name: 'Members' })).not.toBeInTheDocument()
  })
})
