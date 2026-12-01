import { screen, within } from '@testing-library/react'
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
const web = { ...api, id: '00000000-0000-4000-8000-000000000102', key: 'WEB', name: 'Website' }

const orgs = (list: unknown[]) =>
  http.get('/api/orgs.list', () =>
    HttpResponse.json({ ok: true, orgs: list, response_metadata: {} }),
  )

describe('ProjectsPage', () => {
  it('lists the projects of the org with their key and name', async () => {
    server.use(
      orgs([acme]),
      http.get('/api/projects.list', ({ request }) => {
        expect(new URL(request.url).searchParams.get('org_id')).toBe(acme.id)
        return HttpResponse.json({ ok: true, projects: [api, web], response_metadata: {} })
      }),
    )
    renderApp(['/orgs/acme/projects'])

    expect(await screen.findByRole('heading', { name: /projects/i })).toBeInTheDocument()
    const table = await screen.findByRole('table')
    expect(
      within(table)
        .getAllByRole('columnheader')
        .map((h) => h.textContent),
    ).toEqual(['Key', 'Name'])
    const row = within(await within(table).findByRole('row', { name: /WEB/ }))
    expect(row.getByText('Website')).toBeInTheDocument()
    expect(within(table).getAllByRole('row')).toHaveLength(3)
  })

  it('says so when the org has no projects', async () => {
    server.use(
      orgs([acme]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [], response_metadata: {} }),
      ),
    )
    renderApp(['/orgs/acme/projects'])
    expect(await screen.findByText(/no projects yet/i)).toBeInTheDocument()
  })

  it('shows not-found for an org the user does not belong to', async () => {
    server.use(orgs([acme]))
    renderApp(['/orgs/nope/projects'])
    expect(await screen.findByText(/page not found/i)).toBeInTheDocument()
  })

  it('shows an error when the projects cannot be loaded', async () => {
    server.use(
      orgs([acme]),
      http.get('/api/projects.list', () =>
        HttpResponse.json(
          { ok: false, error: 'internal_error', message: 'boom', details: {} },
          { status: 500 },
        ),
      ),
    )
    renderApp(['/orgs/acme/projects'])
    expect(await screen.findByRole('alert')).toHaveTextContent(/could not load projects/i)
  })
})
