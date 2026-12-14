import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const aurora = {
  id: '00000000-0000-4000-8000-000000000010',
  name: 'Aurora Orbital',
  slug: 'aurora-orbital',
  role: 'owner',
}
const fernwood = {
  id: '00000000-0000-4000-8000-000000000011',
  name: 'Fernwood',
  slug: 'fernwood',
  role: 'viewer',
}

const dana = {
  user_id: '00000000-0000-4000-8000-000000000001',
  full_name: 'Dana Barre',
  email: 'dbarre@blueharbor.test',
  orgs: [
    { org_id: aurora.id, name: aurora.name, slug: aurora.slug, role: 'owner' },
    {
      org_id: '00000000-0000-4000-8000-000000000012',
      name: 'Kestrel',
      slug: 'kestrel',
      role: 'contributor',
    },
  ],
}
const jo = {
  user_id: '00000000-0000-4000-8000-000000000002',
  full_name: 'Jo Quinn',
  email: 'jquinn@blueharbor.test',
  orgs: [],
}

const orgs = (list: unknown[]) =>
  http.get('/api/orgs.list', () =>
    HttpResponse.json({ ok: true, orgs: list, response_metadata: {} }),
  )

const people = (list: unknown[], hasMore = false, limit = 50) =>
  http.get('/api/users.list', ({ request }) => {
    const search = new URL(request.url).searchParams.get('search')?.toLowerCase() ?? ''
    const found = (list as (typeof dana)[]).filter((p) =>
      p.full_name.toLowerCase().includes(search),
    )
    return HttpResponse.json({
      ok: true,
      people: found,
      has_more: hasMore,
      // The whole workspace, whatever the search.
      people_count: list.length,
      people_limit: limit,
    })
  })

describe('PeoplePage', () => {
  it('lists everyone with their sign-in email and orgs, linking only my own orgs', async () => {
    server.use(orgs([aurora]), people([dana, jo]))
    renderApp(['/people'])

    const table = await screen.findByRole('table')
    expect(
      within(table)
        .getAllByRole('columnheader')
        .map((h) => h.textContent),
    ).toEqual(['Name', 'Sign-in email', 'Organizations'])
    const danaRow = within(within(table).getByRole('row', { name: /Dana Barre/ }))
    expect(danaRow.getByText('dbarre@blueharbor.test')).toBeInTheDocument()
    expect(danaRow.getByRole('link', { name: 'Aurora Orbital' })).toHaveAttribute(
      'href',
      '/orgs/aurora-orbital',
    )
    expect(danaRow.queryByRole('link', { name: 'Kestrel' })).not.toBeInTheDocument()
    expect(danaRow.getByText('Kestrel')).toBeInTheDocument()
    const joRow = within(within(table).getByRole('row', { name: /Jo Quinn/ }))
    expect(joRow.getByText('Not in an organization yet')).toBeInTheDocument()
    expect(screen.getByText(/sign in with the same password/i)).toBeInTheDocument()
  })

  it("names the workspace: it is everyone's, across its organizations", async () => {
    server.use(orgs([aurora]), people([dana, jo]))
    renderApp(['/people'])

    expect(
      await screen.findByRole('heading', { level: 1, name: 'People in Blue Harbor' }),
    ).toBeInTheDocument()
    expect(screen.getByText(/across all its organizations/i)).toBeInTheDocument()
    const trail = screen.getByRole('navigation', { name: 'Breadcrumb' })
    expect(
      within(trail)
        .getAllByRole('listitem')
        .map((li) => li.textContent),
    ).toEqual(['Blue Harbor', 'People'])
  })

  it('says how full the workspace is, whatever the search', async () => {
    server.use(orgs([aurora]), people([dana, jo]))
    renderApp(['/people?search=jo'])
    expect(await screen.findByText('2 of 50 people')).toBeInTheDocument()
  })

  it('says when the workspace is full', async () => {
    server.use(orgs([aurora]), people([dana, jo], false, 2))
    renderApp(['/people'])
    expect(await screen.findByText('2 of 2 people. The workspace is full.')).toBeInTheDocument()
  })

  it('narrows the list by search, kept in the address', async () => {
    server.use(orgs([aurora]), people([dana, jo]))
    renderApp(['/people'])
    const u = userEvent.setup()
    await screen.findByRole('row', { name: /Jo Quinn/ })

    await u.type(screen.getByRole('searchbox', { name: 'Search people' }), 'jo')

    await waitFor(() =>
      expect(screen.queryByRole('row', { name: /Dana Barre/ })).not.toBeInTheDocument(),
    )
    expect(screen.getByRole('row', { name: /Jo Quinn/ })).toBeInTheDocument()
  })

  it('says when no one matches', async () => {
    server.use(orgs([aurora]), people([dana]))
    renderApp(['/people?search=zzz'])
    expect(await screen.findByText('No one matches this search.')).toBeInTheDocument()
  })

  it('says when there are more people than shown', async () => {
    server.use(orgs([aurora]), people([dana], true))
    renderApp(['/people'])
    expect(await screen.findByText(/search to narrow the list/i)).toBeInTheDocument()
  })

  it('offers Create person only to someone who owns an org', async () => {
    server.use(orgs([fernwood]), people([dana]))
    renderApp(['/people'])
    await screen.findByRole('table')
    expect(screen.queryByRole('button', { name: /create person/i })).not.toBeInTheDocument()
  })

  it('creates a person by name and shows them in the list', async () => {
    const list = [dana]
    let body: unknown
    server.use(
      orgs([aurora]),
      people(list),
      http.post('/api/users.create', async ({ request }) => {
        body = await request.json()
        list.push(jo)
        return HttpResponse.json({
          ok: true,
          user: { id: jo.user_id, full_name: jo.full_name, email: jo.email },
        })
      }),
    )
    renderApp(['/people'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: /create person/i }))
    await u.type(await screen.findByLabelText('Full name'), '  Jo Quinn ')
    await u.click(screen.getByRole('button', { name: 'Create' }))

    expect(await screen.findByRole('row', { name: /Jo Quinn/ })).toBeInTheDocument()
    expect(body).toEqual({ full_name: 'Jo Quinn' })
    expect(await screen.findByText(/sign in as jquinn@blueharbor.test/i)).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByLabelText('Full name')).not.toBeInTheDocument())
  })

  it('needs a name and calls nothing without one', async () => {
    let called = false
    server.use(
      orgs([aurora]),
      people([dana]),
      http.post('/api/users.create', () => {
        called = true
        return HttpResponse.json({ ok: true, user: {} })
      }),
    )
    renderApp(['/people'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: /create person/i }))
    await u.click(await screen.findByRole('button', { name: 'Create' }))
    expect(await screen.findByText('Name is required')).toBeInTheDocument()
    expect(called).toBe(false)
  })

  it('closes on Cancel without calling the API', async () => {
    let called = false
    server.use(
      orgs([aurora]),
      people([dana]),
      http.post('/api/users.create', () => {
        called = true
        return HttpResponse.json({ ok: true, user: {} })
      }),
    )
    renderApp(['/people'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: /create person/i }))
    await u.type(await screen.findByLabelText('Full name'), 'Jo Quinn')
    await u.click(screen.getByRole('button', { name: 'Cancel' }))
    await waitFor(() => expect(screen.queryByLabelText('Full name')).not.toBeInTheDocument())
    expect(called).toBe(false)
  })

  it('explains a full workspace and keeps the name', async () => {
    server.use(
      orgs([aurora]),
      people([dana]),
      http.post('/api/users.create', () =>
        HttpResponse.json(
          { ok: false, error: 'people_limit_reached', message: 'x', details: null },
          { status: 409 },
        ),
      ),
    )
    renderApp(['/people'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: /create person/i }))
    const name = await screen.findByLabelText('Full name')
    await u.type(name, 'Jo Quinn')
    await u.click(screen.getByRole('button', { name: 'Create' }))
    expect(await screen.findByText(/at most 50 people/i)).toBeInTheDocument()
    expect(name).toHaveValue('Jo Quinn')
  })

  it('is linked from the sidebar and shows a People breadcrumb', async () => {
    server.use(orgs([aurora]), people([dana]))
    renderApp(['/people'])
    const nav = await screen.findByRole('navigation', { name: 'Workspace' })
    expect(within(nav).getByRole('link', { name: 'People' })).toHaveAttribute(
      'aria-current',
      'page',
    )
    const crumbs = screen.getByRole('navigation', { name: 'Breadcrumb' })
    expect(within(crumbs).getByText('People')).toHaveAttribute('aria-current', 'page')
  })
})
