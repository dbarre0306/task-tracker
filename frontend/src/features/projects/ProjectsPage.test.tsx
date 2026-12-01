import { screen, waitFor, within } from '@testing-library/react'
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

  it('adds a newly created project to the list', async () => {
    let projects = [api]
    server.use(
      orgs([{ ...acme, role: 'contributor' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects, response_metadata: {} }),
      ),
      http.post('/api/projects.create', () => {
        projects = [...projects, web]
        return HttpResponse.json({ ok: true, project: web })
      }),
    )
    const u = userEvent.setup()
    renderApp(['/orgs/acme/projects'])

    await u.click(await screen.findByRole('button', { name: /create project/i }))
    await u.type(await screen.findByLabelText('Name'), 'Website')
    await u.type(screen.getByLabelText('Key'), 'WEB')
    await u.click(screen.getByRole('button', { name: /^create$/i }))

    expect(await screen.findByRole('row', { name: /WEB/ })).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })

  it.each(['contributor', 'owner'])('offers %ss the create button', async (role) => {
    server.use(
      orgs([{ ...acme, role }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [], response_metadata: {} }),
      ),
    )
    renderApp(['/orgs/acme/projects'])
    expect(await screen.findByRole('button', { name: /create project/i })).toBeInTheDocument()
  })

  it('does not offer viewers the create button', async () => {
    server.use(
      orgs([acme]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [api], response_metadata: {} }),
      ),
    )
    renderApp(['/orgs/acme/projects'])
    await screen.findByRole('table')
    expect(screen.queryByRole('button', { name: /create project/i })).not.toBeInTheDocument()
  })
})
