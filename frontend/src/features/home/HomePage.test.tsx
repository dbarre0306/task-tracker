import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { server } from '@/test/server'
import { renderApp } from '@/test/render'

describe('HomePage', () => {
  it('shows "API connected" when api.test succeeds', async () => {
    renderApp()
    expect(await screen.findByText('API connected')).toBeInTheDocument()
  })

  it('shows an error when the API is unreachable', async () => {
    server.use(http.post('/api/api.test', () => HttpResponse.error()))
    renderApp()
    expect(await screen.findByText('API unreachable')).toBeInTheDocument()
  })

  it('renders the 404 page for unknown routes', async () => {
    renderApp(['/nope'])
    expect(await screen.findByText('Page not found')).toBeInTheDocument()
  })

  describe('with organizations', () => {
    const acme = { id: '00000000-0000-4000-8000-000000000010', name: 'Acme', slug: 'acme' }
    const withOrgs = () =>
      server.use(
        http.get('/api/orgs.list', () =>
          HttpResponse.json({
            ok: true,
            orgs: [{ ...acme, role: 'owner' }],
            response_metadata: {},
          }),
        ),
        http.get('/api/dashboard.get', () => HttpResponse.json({ ok: false }, { status: 500 })),
      )

    it('is the dashboard', async () => {
      withOrgs()
      const { router } = renderApp(['/'])
      expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeInTheDocument()
      expect(router.state.location.pathname).toBe('/')
    })

    it("sends an org's own address to its projects", async () => {
      withOrgs()
      const { router } = renderApp(['/orgs/acme'])
      await waitFor(() => expect(router.state.location.pathname).toBe('/orgs/acme/projects'))
    })
  })

  it('offers to create an organization when there are none', async () => {
    const { router } = renderApp(['/'])
    expect(await screen.findByText('API connected')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/')
    await userEvent.setup().click(screen.getByRole('button', { name: /create organization/i }))
    expect(await screen.findByRole('dialog')).toBeInTheDocument()
  })
})
