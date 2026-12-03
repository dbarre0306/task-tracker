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

  it("opens a project's task list from its key", async () => {
    server.use(
      orgs([acme]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [api], response_metadata: {} }),
      ),
      http.get('/api/projects.get', () => HttpResponse.json({ ok: true, project: api })),
      http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members: [] })),
      http.get('/api/tasks.list', () =>
        HttpResponse.json({ ok: true, tasks: [], has_more: false }),
      ),
    )
    const { router } = renderApp(['/orgs/acme/projects'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('link', { name: 'API' }))
    await waitFor(() =>
      expect(router.state.location.pathname).toBe('/orgs/acme/projects/API/tasks'),
    )
    expect(await screen.findByRole('heading', { name: 'Public API' })).toBeInTheDocument()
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

  it('renames a project from the list and shows the new name', async () => {
    let projects = [api, web]
    let body: unknown
    server.use(
      orgs([{ ...acme, role: 'contributor' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects, response_metadata: {} }),
      ),
      http.post('/api/projects.rename', async ({ request }) => {
        body = await request.json()
        const renamed = { ...web, name: 'Marketing site' }
        projects = [api, renamed]
        return HttpResponse.json({ ok: true, project: renamed })
      }),
    )
    const u = userEvent.setup()
    renderApp(['/orgs/acme/projects'])

    await u.click(await screen.findByRole('button', { name: 'Rename Website' }))
    const field = await screen.findByLabelText('Name')
    expect(field).toHaveValue('Website')
    await u.clear(field)
    await u.type(field, 'Marketing site')
    await u.click(screen.getByRole('button', { name: /^rename$/i }))

    const row = await screen.findByRole('row', { name: /Marketing site/ })
    expect(within(row).getByText('WEB')).toBeInTheDocument()
    expect(screen.queryByText('Website')).not.toBeInTheDocument()
    expect(body).toEqual({ org_id: acme.id, key: 'WEB', name: 'Marketing site' })
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })

  it('explains the rename and delete icons with tooltips', async () => {
    server.use(
      orgs([{ ...acme, role: 'owner' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [api], response_metadata: {} }),
      ),
    )
    const u = userEvent.setup()
    renderApp(['/orgs/acme/projects'])

    const rename = await screen.findByRole('button', { name: 'Rename Public API' })
    expect(rename).not.toHaveTextContent(/\S/)
    await u.hover(rename)
    expect(await screen.findByText('Rename', {}, { timeout: 3000 })).toBeVisible()

    await u.unhover(rename)
    await u.hover(screen.getByRole('button', { name: 'Delete Public API' }))
    expect(await screen.findByText('Delete', {}, { timeout: 3000 })).toBeVisible()
  })

  it('keeps the list as it was when the rename is cancelled', async () => {
    server.use(
      orgs([{ ...acme, role: 'owner' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [api], response_metadata: {} }),
      ),
    )
    const u = userEvent.setup()
    renderApp(['/orgs/acme/projects'])
    await u.click(await screen.findByRole('button', { name: 'Rename Public API' }))
    await u.click(await screen.findByRole('button', { name: 'Cancel' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(screen.getByRole('row', { name: /Public API/ })).toBeInTheDocument()
  })

  it('asks an owner to confirm, then removes the deleted project from the list', async () => {
    let projects = [api, web]
    let body: unknown
    server.use(
      orgs([{ ...acme, role: 'owner' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects, response_metadata: {} }),
      ),
      http.post('/api/projects.delete', async ({ request }) => {
        body = await request.json()
        projects = [api]
        return HttpResponse.json({ ok: true })
      }),
    )
    const u = userEvent.setup()
    renderApp(['/orgs/acme/projects'])

    await u.click(await screen.findByRole('button', { name: 'Delete Website' }))
    // The page sits behind the modal, so it is hidden from the accessibility tree.
    expect(body).toBeUndefined()
    expect(screen.getByRole('row', { name: /WEB/, hidden: true })).toBeInTheDocument()
    await u.click(
      within(await screen.findByRole('dialog')).getByRole('button', { name: /^delete$/i }),
    )

    await waitFor(() => expect(screen.queryByRole('row', { name: /WEB/ })).not.toBeInTheDocument())
    expect(screen.getByRole('row', { name: /API/ })).toBeInTheDocument()
    expect(body).toEqual({ org_id: acme.id, key: 'WEB' })
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })

  it('leaves the project in the list when the delete is cancelled', async () => {
    server.use(
      orgs([{ ...acme, role: 'owner' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [api], response_metadata: {} }),
      ),
    )
    const u = userEvent.setup()
    renderApp(['/orgs/acme/projects'])
    await u.click(await screen.findByRole('button', { name: 'Delete Public API' }))
    await u.click(await screen.findByRole('button', { name: 'Cancel' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(screen.getByRole('row', { name: /Public API/ })).toBeInTheDocument()
  })

  it('does not show contributors the delete action, though they can rename', async () => {
    server.use(
      orgs([{ ...acme, role: 'contributor' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [api], response_metadata: {} }),
      ),
    )
    renderApp(['/orgs/acme/projects'])
    expect(await screen.findByRole('button', { name: 'Rename Public API' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /delete/i })).not.toBeInTheDocument()
  })

  it('offers renaming on projects loaded with "Load more" too', async () => {
    server.use(
      orgs([{ ...acme, role: 'owner' }]),
      http.get('/api/projects.list', ({ request }) =>
        new URL(request.url).searchParams.get('cursor')
          ? HttpResponse.json({ ok: true, projects: [web], response_metadata: {} })
          : HttpResponse.json({
              ok: true,
              projects: [api],
              response_metadata: { next_cursor: 'next-1' },
            }),
      ),
    )
    const u = userEvent.setup()
    renderApp(['/orgs/acme/projects'])
    await u.click(await screen.findByRole('button', { name: /load more/i }))
    expect(await screen.findByRole('button', { name: 'Rename Website' })).toBeInTheDocument()
  })

  describe('for a viewer', () => {
    const noControls = () => {
      expect(
        screen.queryByRole('button', { name: /create|rename|delete/i }),
      ).not.toBeInTheDocument()
      expect(screen.queryByRole('columnheader', { name: /actions/i })).not.toBeInTheDocument()
    }

    it('shows the projects, including later pages, without create, rename or delete', async () => {
      server.use(
        orgs([acme]),
        http.get('/api/projects.list', ({ request }) =>
          new URL(request.url).searchParams.get('cursor')
            ? HttpResponse.json({ ok: true, projects: [web], response_metadata: {} })
            : HttpResponse.json({
                ok: true,
                projects: [api],
                response_metadata: { next_cursor: 'next-1' },
              }),
        ),
      )
      const u = userEvent.setup()
      renderApp(['/orgs/acme/projects'])

      expect(await screen.findByRole('row', { name: /API/ })).toBeInTheDocument()
      noControls()
      await u.click(screen.getByRole('button', { name: /load more/i }))
      expect(await screen.findByRole('row', { name: /WEB/ })).toBeInTheDocument()
      noControls()
    })

    it('has no create button even when there are no projects', async () => {
      server.use(
        orgs([acme]),
        http.get('/api/projects.list', () =>
          HttpResponse.json({ ok: true, projects: [], response_metadata: {} }),
        ),
      )
      renderApp(['/orgs/acme/projects'])
      expect(await screen.findByText(/no projects yet/i)).toBeInTheDocument()
      noControls()
    })
  })

  describe('paging', () => {
    const docs = { ...api, id: '00000000-0000-4000-8000-000000000103', key: 'DOCS', name: 'Docs' }
    const pages = (secondPage: () => Response) =>
      http.get('/api/projects.list', ({ request }) => {
        const cursor = new URL(request.url).searchParams.get('cursor')
        if (cursor === 'next-1') return secondPage()
        return HttpResponse.json({
          ok: true,
          projects: [api, web],
          response_metadata: { next_cursor: 'next-1' },
        })
      })

    it('appends the next page when "Load more" is clicked, until there are no more', async () => {
      server.use(
        orgs([acme]),
        pages(() => HttpResponse.json({ ok: true, projects: [docs], response_metadata: {} })),
      )
      const u = userEvent.setup()
      renderApp(['/orgs/acme/projects'])

      expect(await screen.findByRole('row', { name: /WEB/ })).toBeInTheDocument()
      expect(screen.queryByRole('row', { name: /DOCS/ })).not.toBeInTheDocument()
      await u.click(screen.getByRole('button', { name: /load more/i }))

      expect(await screen.findByRole('row', { name: /DOCS/ })).toBeInTheDocument()
      expect(screen.getByRole('row', { name: /API/ })).toBeInTheDocument()
      expect(screen.queryByRole('button', { name: /load more/i })).not.toBeInTheDocument()
    })

    it('does not offer "Load more" when everything fits on one page', async () => {
      server.use(
        orgs([acme]),
        http.get('/api/projects.list', () =>
          HttpResponse.json({ ok: true, projects: [api], response_metadata: {} }),
        ),
      )
      renderApp(['/orgs/acme/projects'])
      await screen.findByRole('table')
      expect(screen.queryByRole('button', { name: /load more/i })).not.toBeInTheDocument()
    })

    it('keeps the loaded projects and says so when the next page fails', async () => {
      server.use(
        orgs([acme]),
        pages(() =>
          HttpResponse.json(
            { ok: false, error: 'internal_error', message: 'boom', details: {} },
            { status: 500 },
          ),
        ),
      )
      const u = userEvent.setup()
      renderApp(['/orgs/acme/projects'])

      await u.click(await screen.findByRole('button', { name: /load more/i }))
      expect(await screen.findByRole('alert')).toHaveTextContent(/could not load more projects/i)
      expect(screen.getByRole('row', { name: /WEB/ })).toBeInTheDocument()
    })
  })
})
