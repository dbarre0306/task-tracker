import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { CURRENT_ORG_KEY } from '@/ui/uiSlice'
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
    const beta = { id: '00000000-0000-4000-8000-000000000011', name: 'Beta', slug: 'beta' }
    const withOrgs = () =>
      server.use(
        http.get('/api/orgs.list', () =>
          HttpResponse.json({
            ok: true,
            orgs: [acme, beta].map((o) => ({ ...o, role: 'owner' })),
            response_metadata: {},
          }),
        ),
      )

    it('redirects to the remembered org', async () => {
      withOrgs()
      localStorage.setItem(CURRENT_ORG_KEY, 'beta')
      const { router } = renderApp(['/'])
      await waitFor(() => expect(router.state.location.pathname).toBe('/orgs/beta'))
    })

    it('falls back to the first org when the remembered one is gone', async () => {
      withOrgs()
      localStorage.setItem(CURRENT_ORG_KEY, 'removed')
      const { router } = renderApp(['/'])
      await waitFor(() => expect(router.state.location.pathname).toBe('/orgs/acme'))
    })

    it('redirects to the first org when none is remembered', async () => {
      withOrgs()
      const { router } = renderApp(['/'])
      await waitFor(() => expect(router.state.location.pathname).toBe('/orgs/acme'))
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
