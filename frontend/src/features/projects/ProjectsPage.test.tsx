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
  team_id: acme.id,
}
const web = { ...api, id: '00000000-0000-4000-8000-000000000102', key: 'WEB', name: 'Website' }

/**
 * Serves `all` as if a page of 25 were `perPage` projects, so a few fixtures fill several pages;
 * `limits` records each `limit` asked for.
 */
const sized = (all: unknown[], perPage: number, limits: string[] = []) =>
  http.get('/api/projects.list', ({ request }) => {
    const limit = new URL(request.url).searchParams.get('limit') ?? '25'
    limits.push(limit)
    const rows = (Number(limit) / 25) * perPage
    return HttpResponse.json({
      ok: true,
      projects: all.slice(0, rows),
      has_more: rows < all.length,
    })
  })

const teams = (list: unknown[]) =>
  http.get('/api/teams.list', () =>
    HttpResponse.json({ ok: true, teams: list, response_metadata: {} }),
  )

describe('ProjectsPage', () => {
  it('lists the projects of the team with their key and name', async () => {
    server.use(
      teams([acme]),
      http.get('/api/projects.list', ({ request }) => {
        expect(new URL(request.url).searchParams.get('team_id')).toBe(acme.id)
        return HttpResponse.json({ ok: true, projects: [api, web], has_more: false })
      }),
    )
    renderApp(['/teams/acme/projects'])

    expect(await screen.findByRole('heading', { name: /projects/i })).toBeInTheDocument()
    const table = await screen.findByRole('table')
    expect(
      within(table)
        .getAllByRole('columnheader')
        .map((h) => h.textContent),
    ).toEqual(['ID', 'Name'])
    const row = within(await within(table).findByRole('row', { name: /WEB/ }))
    expect(row.getByText('Website')).toBeInTheDocument()
    expect(within(table).getAllByRole('row')).toHaveLength(3)
  })

  it("opens a project's task list from its key", async () => {
    server.use(
      teams([acme]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [api], has_more: false }),
      ),
      http.get('/api/projects.get', () => HttpResponse.json({ ok: true, project: api })),
      http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [] })),
      http.get('/api/tasks.list', () =>
        HttpResponse.json({ ok: true, tasks: [], has_more: false }),
      ),
    )
    const { router } = renderApp(['/teams/acme/projects'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('link', { name: 'API' }))
    await waitFor(() =>
      expect(router.state.location.pathname).toBe('/teams/acme/projects/API/tasks'),
    )
    expect(await screen.findByRole('heading', { name: 'Public API' })).toBeInTheDocument()
  })

  it('says so when the team has no projects', async () => {
    server.use(
      teams([acme]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [], has_more: false }),
      ),
    )
    renderApp(['/teams/acme/projects'])
    expect(await screen.findByText(/no projects yet/i)).toBeInTheDocument()
  })

  it('shows not-found for a team the user does not belong to', async () => {
    server.use(teams([acme]))
    renderApp(['/teams/nope/projects'])
    expect(await screen.findByText(/page not found/i)).toBeInTheDocument()
  })

  it('shows an error when the projects cannot be loaded', async () => {
    server.use(
      teams([acme]),
      http.get('/api/projects.list', () =>
        HttpResponse.json(
          { ok: false, error: 'internal_error', message: 'boom', details: {} },
          { status: 500 },
        ),
      ),
    )
    renderApp(['/teams/acme/projects'])
    expect(await screen.findByRole('alert')).toHaveTextContent(/could not load projects/i)
  })

  it('adds a newly created project to the list', async () => {
    let projects = [api]
    server.use(
      teams([{ ...acme, role: 'contributor' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects, has_more: false }),
      ),
      http.post('/api/projects.create', () => {
        projects = [...projects, web]
        return HttpResponse.json({ ok: true, project: web })
      }),
    )
    const u = userEvent.setup()
    renderApp(['/teams/acme/projects'])

    await u.click(await screen.findByRole('button', { name: /create project/i }))
    await u.type(await screen.findByLabelText('Name'), 'Website')
    await u.type(screen.getByLabelText('ID'), 'WEB')
    await u.click(screen.getByRole('button', { name: /^create$/i }))

    expect(await screen.findByRole('row', { name: /WEB/ })).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })

  it.each(['contributor', 'owner'])('offers %ss the create button', async (role) => {
    server.use(
      teams([{ ...acme, role }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [], has_more: false }),
      ),
    )
    renderApp(['/teams/acme/projects'])
    expect(await screen.findByRole('button', { name: /create project/i })).toBeInTheDocument()
  })

  it('renames a project from the list and shows the new name', async () => {
    let projects = [api, web]
    let body: unknown
    server.use(
      teams([{ ...acme, role: 'contributor' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects, has_more: false }),
      ),
      http.post('/api/projects.rename', async ({ request }) => {
        body = await request.json()
        const renamed = { ...web, name: 'Marketing site' }
        projects = [api, renamed]
        return HttpResponse.json({ ok: true, project: renamed })
      }),
    )
    const u = userEvent.setup()
    renderApp(['/teams/acme/projects'])

    await u.click(await screen.findByRole('button', { name: 'Rename Website' }))
    const field = await screen.findByLabelText('Name')
    expect(field).toHaveValue('Website')
    await u.clear(field)
    await u.type(field, 'Marketing site')
    await u.click(screen.getByRole('button', { name: /^rename$/i }))

    const row = await screen.findByRole('row', { name: /Marketing site/ })
    expect(within(row).getByText('WEB')).toBeInTheDocument()
    expect(screen.queryByText('Website')).not.toBeInTheDocument()
    expect(body).toEqual({ team_id: acme.id, key: 'WEB', name: 'Marketing site' })
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })

  it('explains the rename and delete icons with tooltips', async () => {
    server.use(
      teams([{ ...acme, role: 'owner' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [api], has_more: false }),
      ),
    )
    const u = userEvent.setup()
    renderApp(['/teams/acme/projects'])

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
      teams([{ ...acme, role: 'owner' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [api], has_more: false }),
      ),
    )
    const u = userEvent.setup()
    renderApp(['/teams/acme/projects'])
    await u.click(await screen.findByRole('button', { name: 'Rename Public API' }))
    await u.click(await screen.findByRole('button', { name: 'Cancel' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(screen.getByRole('row', { name: /Public API/ })).toBeInTheDocument()
  })

  it('asks an owner to confirm, then removes the deleted project from the list', async () => {
    let projects = [api, web]
    let body: unknown
    server.use(
      teams([{ ...acme, role: 'owner' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects, has_more: false }),
      ),
      http.post('/api/projects.delete', async ({ request }) => {
        body = await request.json()
        projects = [api]
        return HttpResponse.json({ ok: true })
      }),
    )
    const u = userEvent.setup()
    renderApp(['/teams/acme/projects'])

    await u.click(await screen.findByRole('button', { name: 'Delete Website' }))
    // The page sits behind the modal, so it is hidden from the accessibility tree.
    expect(body).toBeUndefined()
    expect(screen.getByRole('row', { name: /WEB/, hidden: true })).toBeInTheDocument()
    await u.click(
      within(await screen.findByRole('dialog')).getByRole('button', { name: /^delete$/i }),
    )

    await waitFor(() => expect(screen.queryByRole('row', { name: /WEB/ })).not.toBeInTheDocument())
    expect(screen.getByRole('row', { name: /API/ })).toBeInTheDocument()
    expect(body).toEqual({ team_id: acme.id, key: 'WEB' })
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })

  it('leaves the project in the list when the delete is cancelled', async () => {
    server.use(
      teams([{ ...acme, role: 'owner' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [api], has_more: false }),
      ),
    )
    const u = userEvent.setup()
    renderApp(['/teams/acme/projects'])
    await u.click(await screen.findByRole('button', { name: 'Delete Public API' }))
    await u.click(await screen.findByRole('button', { name: 'Cancel' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(screen.getByRole('row', { name: /Public API/ })).toBeInTheDocument()
  })

  it('does not show contributors the delete action, though they can rename', async () => {
    server.use(
      teams([{ ...acme, role: 'contributor' }]),
      http.get('/api/projects.list', () =>
        HttpResponse.json({ ok: true, projects: [api], has_more: false }),
      ),
    )
    renderApp(['/teams/acme/projects'])
    expect(await screen.findByRole('button', { name: 'Rename Public API' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /delete/i })).not.toBeInTheDocument()
  })

  it('offers renaming on projects loaded with "Load more" too', async () => {
    server.use(teams([{ ...acme, role: 'owner' }]), sized([api, web], 1))
    const u = userEvent.setup()
    renderApp(['/teams/acme/projects'])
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
      server.use(teams([acme]), sized([api, web], 1))
      const u = userEvent.setup()
      renderApp(['/teams/acme/projects'])

      expect(await screen.findByRole('row', { name: /API/ })).toBeInTheDocument()
      noControls()
      await u.click(screen.getByRole('button', { name: /load more/i }))
      expect(await screen.findByRole('row', { name: /WEB/ })).toBeInTheDocument()
      noControls()
    })

    it('has no create button even when there are no projects', async () => {
      server.use(
        teams([acme]),
        http.get('/api/projects.list', () =>
          HttpResponse.json({ ok: true, projects: [], has_more: false }),
        ),
      )
      renderApp(['/teams/acme/projects'])
      expect(await screen.findByText(/no projects yet/i)).toBeInTheDocument()
      noControls()
    })
  })

  describe('paging', () => {
    const docs = { ...api, id: '00000000-0000-4000-8000-000000000103', key: 'DOCS', name: 'Docs' }

    it('asks for 25 more rows on "Load more" and keeps the size in the address', async () => {
      const limits: string[] = []
      server.use(teams([acme]), sized([api, web, docs], 2, limits))
      const u = userEvent.setup()
      const { router } = renderApp(['/teams/acme/projects'])

      expect(await screen.findByRole('row', { name: /WEB/ })).toBeInTheDocument()
      await u.click(screen.getByRole('button', { name: /load more/i }))

      expect(await screen.findByRole('row', { name: /DOCS/ })).toBeInTheDocument()
      expect(limits).toEqual(['25', '50'])
      expect(router.state.location.search).toBe('?rows=50')
      expect(screen.queryByRole('button', { name: /load more/i })).not.toBeInTheDocument()
    })

    it('does not offer "Load more" when everything fits', async () => {
      server.use(teams([acme]), sized([api], 25))
      renderApp(['/teams/acme/projects'])
      await screen.findByRole('table')
      expect(screen.queryByRole('button', { name: /load more/i })).not.toBeInTheDocument()
    })

    it('stops at 100 rows and suggests searching instead', async () => {
      server.use(
        teams([acme]),
        http.get('/api/projects.list', () =>
          HttpResponse.json({ ok: true, projects: [api], has_more: true }),
        ),
      )
      renderApp(['/teams/acme/projects?rows=100'])
      expect(await screen.findByText(/showing the first 100 projects/i)).toBeInTheDocument()
      expect(screen.queryByRole('button', { name: /load more/i })).not.toBeInTheDocument()
    })
  })

  describe('sorting', () => {
    const sortOf = (name: string) =>
      screen.getByRole('columnheader', { name }).getAttribute('aria-sort')

    it('sorts by ID from A to Z at first, then by a clicked column', async () => {
      const asked: string[] = []
      server.use(
        teams([acme]),
        http.get('/api/projects.list', ({ request }) => {
          const params = new URL(request.url).searchParams
          asked.push(`${params.get('sort')} ${params.get('dir')}`)
          return HttpResponse.json({ ok: true, projects: [api], has_more: false })
        }),
      )
      const u = userEvent.setup()
      const { router } = renderApp(['/teams/acme/projects'])

      await screen.findByRole('table')
      expect(sortOf('ID')).toBe('ascending')
      expect(sortOf('Name')).toBe('none')

      await u.click(screen.getByRole('button', { name: 'Name' }))
      await waitFor(() => expect(sortOf('Name')).toBe('ascending'))
      await u.click(screen.getByRole('button', { name: 'Name' }))
      await waitFor(() => expect(sortOf('Name')).toBe('descending'))
      expect(router.state.location.search).toBe('?sort=name&dir=desc')
      await u.click(screen.getByRole('button', { name: 'Name' }))
      await waitFor(() => expect(sortOf('ID')).toBe('ascending'))
      expect(router.state.location.search).toBe('')
      await u.click(screen.getByRole('button', { name: 'ID' }))
      await waitFor(() => expect(sortOf('ID')).toBe('descending'))

      expect(asked).toEqual(['key asc', 'name asc', 'name desc', 'key desc'])
    })
  })

  describe('search', () => {
    it('searches the ID and name once typing pauses, and says when nothing matches', async () => {
      const searches: (string | null)[] = []
      server.use(
        teams([acme]),
        http.get('/api/projects.list', ({ request }) => {
          const search = new URL(request.url).searchParams.get('search')
          searches.push(search)
          const projects = search ? [] : [api, web]
          return HttpResponse.json({ ok: true, projects, has_more: false })
        }),
      )
      const u = userEvent.setup()
      const { router } = renderApp(['/teams/acme/projects?rows=50'])

      await screen.findByRole('table')
      await u.type(screen.getByRole('searchbox', { name: 'Search projects' }), ' zzz ')

      expect(await screen.findByText(/no projects match this search/i)).toBeInTheDocument()
      expect(router.state.location.search).toBe('?search=zzz')
      expect(searches).toEqual([null, 'zzz'])
    })

    it('reads the search from the address', async () => {
      server.use(
        teams([acme]),
        http.get('/api/projects.list', ({ request }) => {
          expect(new URL(request.url).searchParams.get('search')).toBe('web')
          return HttpResponse.json({ ok: true, projects: [web], has_more: false })
        }),
      )
      renderApp(['/teams/acme/projects?search=web'])
      expect(await screen.findByRole('row', { name: /WEB/ })).toBeInTheDocument()
      expect(screen.getByRole('searchbox', { name: 'Search projects' })).toHaveValue('web')
    })
  })
})
