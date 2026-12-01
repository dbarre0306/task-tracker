import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const acme = {
  id: '00000000-0000-4000-8000-000000000010',
  name: 'Acme',
  slug: 'acme',
  role: 'viewer',
}
const api = {
  id: '00000000-0000-4000-8000-000000000101',
  key: 'API',
  name: 'Public API',
  org_id: acme.id,
}

const orgs = (list: unknown[]) =>
  http.get('/api/orgs.list', () =>
    HttpResponse.json({ ok: true, orgs: list, response_metadata: {} }),
  )

const failure = (status: number, error: string) =>
  http.get('/api/projects.get', () =>
    HttpResponse.json({ ok: false, error, message: 'x', details: null }, { status }),
  )

describe('ProjectPage', () => {
  it('shows the project found by the key in the address', async () => {
    server.use(
      orgs([acme]),
      http.get('/api/projects.get', ({ request }) => {
        const params = new URL(request.url).searchParams
        expect(params.get('org_id')).toBe(acme.id)
        expect(params.get('key')).toBe('API')
        return HttpResponse.json({ ok: true, project: api })
      }),
    )
    renderApp(['/orgs/acme/projects/API'])
    expect(await screen.findByRole('heading', { name: 'Public API' })).toBeInTheDocument()
    expect(screen.getByText('API')).toBeInTheDocument()
  })

  it.each([
    [404, 'not_found'],
    [422, 'invalid_arguments'],
  ])('shows "not found" for a missing or deleted project (%i %s)', async (status, code) => {
    server.use(orgs([acme]), failure(status, code))
    renderApp(['/orgs/acme/projects/GONE'])
    expect(await screen.findByRole('heading', { name: /not found/i })).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('shows "not found" for an org the user does not belong to, without asking for the project', async () => {
    server.use(orgs([acme]))
    renderApp(['/orgs/nope/projects/API'])
    expect(await screen.findByRole('heading', { name: /not found/i })).toBeInTheDocument()
  })

  it('shows an error, not "not found", when the project cannot be loaded', async () => {
    server.use(orgs([acme]), failure(500, 'internal_error'))
    renderApp(['/orgs/acme/projects/API'])
    expect(await screen.findByRole('alert')).toHaveTextContent(/could not load the project/i)
    expect(screen.queryByRole('heading', { name: /not found/i })).not.toBeInTheDocument()
  })

  it('is reached from the projects list and links back to it', async () => {
    server.use(
      orgs([acme]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [api], response_metadata: {} }),
      ),
      http.get('/api/projects.get', () => HttpResponse.json({ ok: true, project: api })),
    )
    const u = userEvent.setup()
    renderApp(['/orgs/acme/projects'])
    await u.click(await screen.findByRole('link', { name: 'API' }))
    expect(await screen.findByRole('heading', { name: 'Public API' })).toBeInTheDocument()
    await u.click(screen.getByRole('link', { name: /all projects/i }))
    expect(await screen.findByRole('table')).toBeInTheDocument()
  })
})
