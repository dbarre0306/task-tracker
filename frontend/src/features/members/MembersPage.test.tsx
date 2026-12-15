import { screen, within, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const acme = {
  id: '00000000-0000-4000-8000-000000000010',
  name: 'Acme',
  slug: 'acme',
  role: 'owner',
}

const ada = {
  user_id: '00000000-0000-4000-8000-000000000001',
  full_name: 'Ada Lovelace',
  email: 'a@b.co',
  role: 'owner',
  wip_limit: 3 as number | null,
  open_tasks: 0,
}
const grace = {
  user_id: '00000000-0000-4000-8000-000000000002',
  full_name: 'Grace Hopper',
  email: 'grace@navy.mil',
  role: 'viewer',
  wip_limit: null as number | null,
  open_tasks: 0,
}

const coOwner = { ...grace, role: 'owner' }

const teams = (list: unknown[]) =>
  http.get('/api/teams.list', () =>
    HttpResponse.json({ ok: true, teams: list, response_metadata: {} }),
  )

describe('MembersPage', () => {
  it('lists the members of the team with name, email and role', async () => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', ({ request }) => {
        expect(new URL(request.url).searchParams.get('team_id')).toBe(acme.id)
        return HttpResponse.json({ ok: true, members: [ada, grace] })
      }),
    )
    renderApp(['/teams/acme/members'])

    const table = await screen.findByRole('table')
    expect(
      within(table)
        .getAllByRole('columnheader')
        .map((h) => h.textContent),
    ).toEqual(['Name', 'Email', 'Role', 'WIP limit', 'Actions'])
    const row = within(await within(table).findByRole('row', { name: /Grace Hopper/ }))
    expect(row.getByText('grace@navy.mil')).toBeInTheDocument()
    expect(row.getByRole('combobox', { name: /role for grace hopper/i })).toHaveValue('viewer')
    expect(row.getByRole('textbox', { name: 'WIP limit for Grace Hopper' })).toHaveValue('')
    expect(screen.getByRole('textbox', { name: 'WIP limit for Ada Lovelace' })).toHaveValue('3')
    expect(within(table).getAllByRole('row')).toHaveLength(3)
  })

  it('shows not-found for a team the user does not belong to', async () => {
    server.use(teams([acme]))
    renderApp(['/teams/nope/members'])
    expect(await screen.findByText(/page not found/i)).toBeInTheDocument()
  })

  it('shows an error when the members cannot be loaded', async () => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json(
          { ok: false, error: 'internal_error', message: 'boom', details: {} },
          { status: 500 },
        ),
      ),
    )
    renderApp(['/teams/acme/members'])
    expect(await screen.findByRole('alert')).toHaveTextContent(/could not load members/i)
  })

  it.each(['contributor', 'viewer'])(
    'shows a %s the members read-only, linked from the rail',
    async (role) => {
      server.use(
        teams([{ ...acme, role }]),
        http.get('/api/teams.listMembers', () =>
          HttpResponse.json({ ok: true, members: [ada, grace] }),
        ),
      )
      renderApp(['/teams/acme/members'])

      const table = await screen.findByRole('table')
      expect(
        within(table)
          .getAllByRole('columnheader')
          .map((h) => h.textContent),
      ).toEqual(['Name', 'Email', 'Role', 'WIP limit'])
      const adaRow = within(within(table).getByRole('row', { name: /Ada Lovelace/ }))
      expect(adaRow.getByText('owner')).toBeInTheDocument()
      expect(adaRow.getByText('3')).toBeInTheDocument()
      const graceRow = within(within(table).getByRole('row', { name: /Grace Hopper/ }))
      expect(graceRow.getByText('viewer')).toBeInTheDocument()
      expect(graceRow.getByText('No limit')).toBeInTheDocument()
      expect(screen.queryByRole('combobox')).not.toBeInTheDocument()
      expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
      expect(screen.queryByRole('button', { name: /add member|remove/i })).not.toBeInTheDocument()
      expect(screen.getByRole('link', { name: 'Members' })).toHaveAttribute(
        'href',
        '/teams/acme/members',
      )
    },
  )

  const candidates = (list: { user_id: string; full_name: string; email: string }[]) =>
    http.get('/api/teams.listCandidates', ({ request }) => {
      const search = new URL(request.url).searchParams.get('search') ?? ''
      const found = list.filter((c) => c.full_name.toLowerCase().includes(search.toLowerCase()))
      return HttpResponse.json({ ok: true, candidates: found, has_more: false })
    })
  const linus = {
    user_id: '00000000-0000-4000-8000-000000000003',
    full_name: 'Linus T',
    email: 'l@k.team',
  }

  it('adds someone picked from the workspace with the chosen role', async () => {
    const members = [ada]
    let body: unknown
    let asked: string | null = null
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members })),
      http.get('/api/teams.listCandidates', ({ request }) => {
        asked = new URL(request.url).searchParams.get('team_id')
        return HttpResponse.json({ ok: true, candidates: [grace, linus], has_more: false })
      }),
      http.post('/api/teams.addMember', async ({ request }) => {
        body = await request.json()
        members.push(grace)
        return HttpResponse.json({ ok: true, member: grace })
      }),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: /add member/i }))
    await u.click(await screen.findByRole('radio', { name: /Grace Hopper/ }))
    await u.selectOptions(screen.getByLabelText('Role'), 'viewer')
    await u.click(screen.getByRole('button', { name: 'Add' }))

    expect(await screen.findByRole('row', { name: /Grace Hopper/ })).toBeInTheDocument()
    expect(asked).toBe(acme.id)
    expect(body).toEqual({ team_id: acme.id, user_id: grace.user_id, role: 'viewer' })
    await waitFor(() => expect(screen.queryByRole('radio')).not.toBeInTheDocument())
  })

  it('narrows the people to pick from by search', async () => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
      candidates([grace, linus]),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: /add member/i }))
    expect(await screen.findAllByRole('radio')).toHaveLength(2)

    await u.type(screen.getByRole('searchbox', { name: 'Search people' }), 'lin')

    await waitFor(() => expect(screen.getAllByRole('radio')).toHaveLength(1))
    expect(screen.getByRole('radio', { name: /Linus T/ })).toBeInTheDocument()
    await u.type(screen.getByRole('searchbox', { name: 'Search people' }), 'zzz')
    expect(await screen.findByText(/no one outside this team matches/i)).toBeVisible()
  })

  it('says when everyone in the workspace is already a member', async () => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
      candidates([]),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: /add member/i }))
    expect(await screen.findByText(/everyone in your workspace is already a member/i)).toBeVisible()
  })

  it('closes the add-member dialog on cancel without calling the API', async () => {
    let called = false
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
      candidates([grace]),
      http.post('/api/teams.addMember', () => {
        called = true
        return HttpResponse.json({ ok: true, member: grace })
      }),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: /add member/i }))
    await u.click(await screen.findByRole('radio', { name: /Grace Hopper/ }))
    await u.click(screen.getByRole('button', { name: 'Cancel' }))
    await waitFor(() => expect(screen.queryByRole('radio')).not.toBeInTheDocument())
    expect(called).toBe(false)
  })

  it('does not call the API when nobody is picked', async () => {
    let called = false
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
      candidates([grace]),
      http.post('/api/teams.addMember', () => {
        called = true
        return HttpResponse.json({ ok: true, member: grace })
      }),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: /add member/i }))
    await screen.findByRole('radio', { name: /Grace Hopper/ })
    await u.click(screen.getByRole('button', { name: 'Add' }))
    expect(await screen.findByText(/pick someone to add/i)).toBeInTheDocument()
    expect(called).toBe(false)
  })

  it.each([
    ['user_not_found', /can no longer be added/i],
    ['already_member', /already a member/i],
  ])('shows %s in the dialog and keeps the pick', async (code, message) => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
      candidates([grace]),
      http.post('/api/teams.addMember', () =>
        HttpResponse.json({ ok: false, error: code, message: 'x', details: null }, { status: 409 }),
      ),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: /add member/i }))
    const pick = await screen.findByRole('radio', { name: /Grace Hopper/ })
    await u.click(pick)
    await u.click(screen.getByRole('button', { name: 'Add' }))

    expect(await screen.findByText(message)).toBeInTheDocument()
    expect(pick).toBeChecked()
    expect(screen.getAllByRole('row', { hidden: true })).toHaveLength(2)
  })

  it("changes a member's role from the table and shows the new role", async () => {
    let role = 'viewer'
    let body: unknown
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, { ...grace, role }] }),
      ),
      http.post('/api/teams.changeMemberRole', async ({ request }) => {
        body = await request.json()
        role = 'contributor'
        return HttpResponse.json({ ok: true, member: { ...grace, role } })
      }),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    const select = await screen.findByRole('combobox', { name: /role for grace hopper/i })
    await u.selectOptions(select, 'contributor')

    await waitFor(() => expect(select).toHaveValue('contributor'))
    expect(body).toEqual({ team_id: acme.id, user_id: grace.user_id, role: 'contributor' })
  })

  it('asks before making someone with open tasks a viewer, and cancelling changes nothing', async () => {
    let called = false
    const busy = { ...grace, role: 'contributor', open_tasks: 2 }
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, busy] }),
      ),
      http.post('/api/teams.changeMemberRole', () => {
        called = true
        return HttpResponse.json({ ok: true, member: busy, unassigned_tasks: 0 })
      }),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    const select = await screen.findByRole('combobox', { name: /role for grace hopper/i })
    await u.selectOptions(select, 'viewer')
    const dialog = await screen.findByRole('dialog')
    expect(dialog).toHaveTextContent(/make grace hopper a viewer/i)
    expect(dialog).toHaveTextContent('Their 2 open tasks will become unassigned.')
    await u.click(within(dialog).getByRole('button', { name: /cancel/i }))

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(called).toBe(false)
    expect(select).toHaveValue('contributor')
  })

  it('makes someone with open tasks a viewer once confirmed', async () => {
    let role = 'contributor'
    let body: unknown
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, { ...grace, role, open_tasks: 1 }] }),
      ),
      http.post('/api/teams.changeMemberRole', async ({ request }) => {
        body = await request.json()
        role = 'viewer'
        return HttpResponse.json({ ok: true, member: { ...grace, role }, unassigned_tasks: 1 })
      }),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    const select = await screen.findByRole('combobox', { name: /role for grace hopper/i })
    await u.selectOptions(select, 'viewer')
    const dialog = await screen.findByRole('dialog')
    expect(dialog).toHaveTextContent('Their open task will become unassigned.')
    await u.click(within(dialog).getByRole('button', { name: /make viewer/i }))

    await waitFor(() => expect(select).toHaveValue('viewer'))
    expect(body).toEqual({ team_id: acme.id, user_id: grace.user_id, role: 'viewer' })
  })

  it('makes someone with no open tasks a viewer without asking', async () => {
    let body: unknown
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, { ...grace, role: 'contributor' }] }),
      ),
      http.post('/api/teams.changeMemberRole', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json({ ok: true, member: grace, unassigned_tasks: 0 })
      }),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    const select = await screen.findByRole('combobox', { name: /role for grace hopper/i })
    await u.selectOptions(select, 'viewer')

    await waitFor(() =>
      expect(body).toEqual({ team_id: acme.id, user_id: grace.user_id, role: 'viewer' }),
    )
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('explains a refused role change and leaves the table unchanged', async () => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, coOwner] }),
      ),
      http.post('/api/teams.changeMemberRole', () =>
        HttpResponse.json(
          { ok: false, error: 'last_owner', message: 'x', details: null },
          { status: 409 },
        ),
      ),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    const select = await screen.findByRole('combobox', { name: /role for ada lovelace/i })
    await u.selectOptions(select, 'contributor')

    expect(await screen.findByRole('alert')).toHaveTextContent(/at least one owner/i)
    expect(select).toHaveValue('owner')
  })

  it.each([
    ['5', 5],
    ['', null],
  ])("saves a member's WIP limit of '%s' on Enter", async (typed, sent) => {
    let limit: number | null = 3
    let body: unknown
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json({ ok: true, members: [{ ...ada, wip_limit: limit }] }),
      ),
      http.post('/api/teams.setMemberWipLimit', async ({ request }) => {
        body = await request.json()
        limit = sent
        return HttpResponse.json({ ok: true, member: { ...ada, wip_limit: limit } })
      }),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    const field = await screen.findByRole('textbox', { name: 'WIP limit for Ada Lovelace' })
    await u.clear(field)
    await u.type(field, `${typed}{Enter}`)

    await waitFor(() =>
      expect(body).toEqual({ team_id: acme.id, user_id: ada.user_id, wip_limit: sent }),
    )
    await waitFor(() => expect(field).toHaveValue(typed))
  })

  it('saves the WIP limit when the field loses focus, and not when it is unchanged', async () => {
    const calls: unknown[] = []
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
      http.post('/api/teams.setMemberWipLimit', async ({ request }) => {
        calls.push(await request.json())
        return HttpResponse.json({ ok: true, member: { ...ada, wip_limit: 4 } })
      }),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    const field = await screen.findByRole('textbox', { name: 'WIP limit for Ada Lovelace' })
    await u.click(field)
    await u.tab()
    expect(calls).toEqual([])
    await u.clear(field)
    await u.type(field, '4')
    await u.tab()

    await waitFor(() =>
      expect(calls).toEqual([{ team_id: acme.id, user_id: ada.user_id, wip_limit: 4 }]),
    )
  })

  it.each(['0', '100', '2.5', 'two'])(
    'rejects a WIP limit of %s without calling the API',
    async (typed) => {
      let called = false
      server.use(
        teams([acme]),
        http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
        http.post('/api/teams.setMemberWipLimit', () => {
          called = true
          return HttpResponse.json({ ok: true, member: ada })
        }),
      )
      renderApp(['/teams/acme/members'])
      const u = userEvent.setup()

      const field = await screen.findByRole('textbox', { name: 'WIP limit for Ada Lovelace' })
      await u.clear(field)
      await u.type(field, `${typed}{Enter}`)

      expect(await screen.findByText(/enter 1–99, or leave empty/i)).toBeInTheDocument()
      expect(field).toHaveAttribute('aria-invalid', 'true')
      expect(called).toBe(false)
    },
  )

  it('Escape puts the WIP limit back without saving', async () => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    const field = await screen.findByRole('textbox', { name: 'WIP limit for Ada Lovelace' })
    await u.clear(field)
    await u.type(field, '9{Escape}')

    expect(field).toHaveValue('3')
  })

  it('explains a refused WIP limit change and puts the old limit back', async () => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
      http.post('/api/teams.setMemberWipLimit', () =>
        HttpResponse.json(
          { ok: false, error: 'not_found', message: 'x', details: null },
          { status: 404 },
        ),
      ),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    const field = await screen.findByRole('textbox', { name: 'WIP limit for Ada Lovelace' })
    await u.clear(field)
    await u.type(field, '6{Enter}')

    expect(await screen.findByRole('alert')).toHaveTextContent(/could not update the member/i)
    expect(field).toHaveValue('3')
  })

  it('uses a trash icon with a "Remove" tooltip for removing a member', async () => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, coOwner] }),
      ),
    )
    const u = userEvent.setup()
    renderApp(['/teams/acme/members'])

    const remove = await screen.findByRole('button', { name: /remove grace hopper/i })
    expect(remove).not.toHaveTextContent(/\S/)
    await u.hover(remove)
    expect(await screen.findByText('Remove', {}, { timeout: 3000 })).toBeVisible()
  })

  it('asks for confirmation before removing, and cancelling changes nothing', async () => {
    let removed = false
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, grace] }),
      ),
      http.post('/api/teams.removeMember', () => {
        removed = true
        return HttpResponse.json({ ok: true })
      }),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: /remove grace hopper/i }))
    const dialog = await screen.findByRole('dialog')
    expect(dialog).toHaveTextContent(/remove grace hopper from acme/i)
    expect(dialog).not.toHaveTextContent(/unassigned/i)
    await u.click(within(dialog).getByRole('button', { name: /cancel/i }))

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(removed).toBe(false)
    expect(screen.getByRole('row', { name: /Grace Hopper/ })).toBeInTheDocument()
  })

  it('says how many open tasks the removal will leave unassigned', async () => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, { ...grace, open_tasks: 3 }] }),
      ),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: /remove grace hopper/i }))

    expect(await screen.findByRole('dialog')).toHaveTextContent(
      'They will lose access to the team. Their 3 open tasks will become unassigned.',
    )
  })

  it('removes the member from the table once confirmed', async () => {
    const members = [ada, grace]
    let body: unknown
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members })),
      http.post('/api/teams.removeMember', async ({ request }) => {
        body = await request.json()
        members.pop()
        return HttpResponse.json({ ok: true })
      }),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: /remove grace hopper/i }))
    await u.click(
      within(await screen.findByRole('dialog')).getByRole('button', { name: /^remove$/i }),
    )

    await waitFor(() =>
      expect(screen.queryByRole('row', { name: /Grace Hopper/ })).not.toBeInTheDocument(),
    )
    expect(body).toEqual({ team_id: acme.id, user_id: grace.user_id })
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('explains a refused removal and keeps the member', async () => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, coOwner] }),
      ),
      http.post('/api/teams.removeMember', () =>
        HttpResponse.json(
          { ok: false, error: 'last_owner', message: 'x', details: null },
          { status: 409 },
        ),
      ),
    )
    renderApp(['/teams/acme/members'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: /remove ada lovelace/i }))
    await u.click(
      within(await screen.findByRole('dialog')).getByRole('button', { name: /^remove$/i }),
    )

    expect(await screen.findByText(/at least one owner/i)).toBeInTheDocument()
    expect(screen.getByRole('row', { name: /Ada Lovelace/ })).toBeInTheDocument()
  })

  it('disables demoting and removing the only owner, and says why', async () => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, grace] }),
      ),
    )
    renderApp(['/teams/acme/members'])

    const select = await screen.findByRole('combobox', { name: /role for ada lovelace/i })
    const remove = screen.getByRole('button', { name: /remove ada lovelace/i })
    expect(select).toBeDisabled()
    expect(remove).toBeDisabled()
    expect(select).toHaveAccessibleDescription(/only owner/i)
    expect(remove).toHaveAccessibleDescription(/only owner/i)
    // Other members stay editable.
    expect(screen.getByRole('combobox', { name: /role for grace hopper/i })).toBeEnabled()
    expect(screen.getByRole('button', { name: /remove grace hopper/i })).toBeEnabled()
  })

  it('enables the owner controls when there is more than one owner', async () => {
    server.use(
      teams([acme]),
      http.get('/api/teams.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, coOwner] }),
      ),
    )
    renderApp(['/teams/acme/members'])

    expect(await screen.findByRole('combobox', { name: /role for ada lovelace/i })).toBeEnabled()
    expect(screen.getByRole('button', { name: /remove ada lovelace/i })).toBeEnabled()
    expect(screen.queryByText(/only owner/i)).not.toBeInTheDocument()
  })
})
