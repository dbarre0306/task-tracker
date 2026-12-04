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
}
const grace = {
  user_id: '00000000-0000-4000-8000-000000000002',
  full_name: 'Grace Hopper',
  email: 'grace@navy.mil',
  role: 'viewer',
  wip_limit: null as number | null,
}

const coOwner = { ...grace, role: 'owner' }

const orgs = (list: unknown[]) =>
  http.get('/api/orgs.list', () =>
    HttpResponse.json({ ok: true, orgs: list, response_metadata: {} }),
  )

describe('MembersPage', () => {
  it('lists the members of the org with name, email and role', async () => {
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', ({ request }) => {
        expect(new URL(request.url).searchParams.get('org_id')).toBe(acme.id)
        return HttpResponse.json({ ok: true, members: [ada, grace] })
      }),
    )
    renderApp(['/orgs/acme/members'])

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

  it('shows not-found for an org the user does not belong to', async () => {
    server.use(orgs([acme]))
    renderApp(['/orgs/nope/members'])
    expect(await screen.findByText(/page not found/i)).toBeInTheDocument()
  })

  it('shows an error when the members cannot be loaded', async () => {
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () =>
        HttpResponse.json(
          { ok: false, error: 'internal_error', message: 'boom', details: {} },
          { status: 500 },
        ),
      ),
    )
    renderApp(['/orgs/acme/members'])
    expect(await screen.findByRole('alert')).toHaveTextContent(/could not load members/i)
  })

  it.each(['contributor', 'viewer'])(
    'tells a %s the page is not available, without loading',
    async (role) => {
      let loaded = false
      server.use(
        orgs([{ ...acme, role }]),
        http.get('/api/orgs.listMembers', () => {
          loaded = true
          return HttpResponse.json({ ok: true, members: [] })
        }),
      )
      renderApp(['/orgs/acme/members'])
      expect(await screen.findByText(/not available/i)).toBeInTheDocument()
      expect(screen.queryByRole('table')).not.toBeInTheDocument()
      expect(loaded).toBe(false)
    },
  )

  it('adds a member by email with the chosen role and shows them in the table', async () => {
    const members = [ada]
    let body: unknown
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members })),
      http.post('/api/orgs.addMember', async ({ request }) => {
        body = await request.json()
        members.push(grace)
        return HttpResponse.json({ ok: true, member: grace })
      }),
    )
    renderApp(['/orgs/acme/members'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: /add member/i }))
    await u.type(await screen.findByLabelText('Email'), 'grace@navy.mil')
    await u.selectOptions(screen.getByLabelText('Role'), 'viewer')
    await u.click(screen.getByRole('button', { name: 'Add' }))

    expect(await screen.findByRole('row', { name: /Grace Hopper/ })).toBeInTheDocument()
    expect(body).toEqual({ org_id: acme.id, email: 'grace@navy.mil', role: 'viewer' })
    await waitFor(() => expect(screen.queryByLabelText('Email')).not.toBeInTheDocument())
  })

  it('closes the add-member dialog on cancel without calling the API', async () => {
    let called = false
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
      http.post('/api/orgs.addMember', () => {
        called = true
        return HttpResponse.json({ ok: true, member: grace })
      }),
    )
    renderApp(['/orgs/acme/members'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: /add member/i }))
    await u.click(await screen.findByRole('button', { name: 'Cancel' }))
    await waitFor(() => expect(screen.queryByLabelText('Email')).not.toBeInTheDocument())
    expect(called).toBe(false)
  })

  it('does not call the API when the email is empty', async () => {
    let called = false
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
      http.post('/api/orgs.addMember', () => {
        called = true
        return HttpResponse.json({ ok: true, member: grace })
      }),
    )
    renderApp(['/orgs/acme/members'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: /add member/i }))
    await u.click(await screen.findByRole('button', { name: 'Add' }))
    expect(await screen.findByText(/email is required/i)).toBeInTheDocument()
    expect(called).toBe(false)
  })

  it.each([
    ['user_not_found', /no account.*email/i],
    ['already_member', /already a member/i],
  ])('shows %s next to the email field and keeps the input', async (code, message) => {
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
      http.post('/api/orgs.addMember', () =>
        HttpResponse.json({ ok: false, error: code, message: 'x', details: null }, { status: 409 }),
      ),
    )
    renderApp(['/orgs/acme/members'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: /add member/i }))
    const email = await screen.findByLabelText('Email')
    await u.type(email, 'grace@navy.mil')
    await u.click(screen.getByRole('button', { name: 'Add' }))

    const error = await screen.findByText(message)
    expect(email).toHaveAccessibleDescription(error.textContent ?? '')
    expect(email).toHaveValue('grace@navy.mil')
    expect(screen.getAllByRole('row', { hidden: true })).toHaveLength(2)
  })

  it("changes a member's role from the table and shows the new role", async () => {
    let role = 'viewer'
    let body: unknown
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, { ...grace, role }] }),
      ),
      http.post('/api/orgs.changeMemberRole', async ({ request }) => {
        body = await request.json()
        role = 'contributor'
        return HttpResponse.json({ ok: true, member: { ...grace, role } })
      }),
    )
    renderApp(['/orgs/acme/members'])
    const u = userEvent.setup()

    const select = await screen.findByRole('combobox', { name: /role for grace hopper/i })
    await u.selectOptions(select, 'contributor')

    await waitFor(() => expect(select).toHaveValue('contributor'))
    expect(body).toEqual({ org_id: acme.id, user_id: grace.user_id, role: 'contributor' })
  })

  it('explains a refused role change and leaves the table unchanged', async () => {
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, coOwner] }),
      ),
      http.post('/api/orgs.changeMemberRole', () =>
        HttpResponse.json(
          { ok: false, error: 'last_owner', message: 'x', details: null },
          { status: 409 },
        ),
      ),
    )
    renderApp(['/orgs/acme/members'])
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
      orgs([acme]),
      http.get('/api/orgs.listMembers', () =>
        HttpResponse.json({ ok: true, members: [{ ...ada, wip_limit: limit }] }),
      ),
      http.post('/api/orgs.setMemberWipLimit', async ({ request }) => {
        body = await request.json()
        limit = sent
        return HttpResponse.json({ ok: true, member: { ...ada, wip_limit: limit } })
      }),
    )
    renderApp(['/orgs/acme/members'])
    const u = userEvent.setup()

    const field = await screen.findByRole('textbox', { name: 'WIP limit for Ada Lovelace' })
    await u.clear(field)
    await u.type(field, `${typed}{Enter}`)

    await waitFor(() =>
      expect(body).toEqual({ org_id: acme.id, user_id: ada.user_id, wip_limit: sent }),
    )
    await waitFor(() => expect(field).toHaveValue(typed))
  })

  it('saves the WIP limit when the field loses focus, and not when it is unchanged', async () => {
    const calls: unknown[] = []
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
      http.post('/api/orgs.setMemberWipLimit', async ({ request }) => {
        calls.push(await request.json())
        return HttpResponse.json({ ok: true, member: { ...ada, wip_limit: 4 } })
      }),
    )
    renderApp(['/orgs/acme/members'])
    const u = userEvent.setup()

    const field = await screen.findByRole('textbox', { name: 'WIP limit for Ada Lovelace' })
    await u.click(field)
    await u.tab()
    expect(calls).toEqual([])
    await u.clear(field)
    await u.type(field, '4')
    await u.tab()

    await waitFor(() =>
      expect(calls).toEqual([{ org_id: acme.id, user_id: ada.user_id, wip_limit: 4 }]),
    )
  })

  it.each(['0', '100', '2.5', 'two'])(
    'rejects a WIP limit of %s without calling the API',
    async (typed) => {
      let called = false
      server.use(
        orgs([acme]),
        http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
        http.post('/api/orgs.setMemberWipLimit', () => {
          called = true
          return HttpResponse.json({ ok: true, member: ada })
        }),
      )
      renderApp(['/orgs/acme/members'])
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
      orgs([acme]),
      http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
    )
    renderApp(['/orgs/acme/members'])
    const u = userEvent.setup()

    const field = await screen.findByRole('textbox', { name: 'WIP limit for Ada Lovelace' })
    await u.clear(field)
    await u.type(field, '9{Escape}')

    expect(field).toHaveValue('3')
  })

  it('explains a refused WIP limit change and puts the old limit back', async () => {
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
      http.post('/api/orgs.setMemberWipLimit', () =>
        HttpResponse.json(
          { ok: false, error: 'not_found', message: 'x', details: null },
          { status: 404 },
        ),
      ),
    )
    renderApp(['/orgs/acme/members'])
    const u = userEvent.setup()

    const field = await screen.findByRole('textbox', { name: 'WIP limit for Ada Lovelace' })
    await u.clear(field)
    await u.type(field, '6{Enter}')

    expect(await screen.findByRole('alert')).toHaveTextContent(/could not update the member/i)
    expect(field).toHaveValue('3')
  })

  it('uses a trash icon with a "Remove" tooltip for removing a member', async () => {
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, coOwner] }),
      ),
    )
    const u = userEvent.setup()
    renderApp(['/orgs/acme/members'])

    const remove = await screen.findByRole('button', { name: /remove grace hopper/i })
    expect(remove).not.toHaveTextContent(/\S/)
    await u.hover(remove)
    expect(await screen.findByText('Remove', {}, { timeout: 3000 })).toBeVisible()
  })

  it('asks for confirmation before removing, and cancelling changes nothing', async () => {
    let removed = false
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, grace] }),
      ),
      http.post('/api/orgs.removeMember', () => {
        removed = true
        return HttpResponse.json({ ok: true })
      }),
    )
    renderApp(['/orgs/acme/members'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: /remove grace hopper/i }))
    const dialog = await screen.findByRole('dialog')
    expect(dialog).toHaveTextContent(/remove grace hopper from acme/i)
    await u.click(within(dialog).getByRole('button', { name: /cancel/i }))

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(removed).toBe(false)
    expect(screen.getByRole('row', { name: /Grace Hopper/ })).toBeInTheDocument()
  })

  it('removes the member from the table once confirmed', async () => {
    const members = [ada, grace]
    let body: unknown
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members })),
      http.post('/api/orgs.removeMember', async ({ request }) => {
        body = await request.json()
        members.pop()
        return HttpResponse.json({ ok: true })
      }),
    )
    renderApp(['/orgs/acme/members'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: /remove grace hopper/i }))
    await u.click(
      within(await screen.findByRole('dialog')).getByRole('button', { name: /^remove$/i }),
    )

    await waitFor(() =>
      expect(screen.queryByRole('row', { name: /Grace Hopper/ })).not.toBeInTheDocument(),
    )
    expect(body).toEqual({ org_id: acme.id, user_id: grace.user_id })
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('explains a refused removal and keeps the member', async () => {
    server.use(
      orgs([acme]),
      http.get('/api/orgs.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, coOwner] }),
      ),
      http.post('/api/orgs.removeMember', () =>
        HttpResponse.json(
          { ok: false, error: 'last_owner', message: 'x', details: null },
          { status: 409 },
        ),
      ),
    )
    renderApp(['/orgs/acme/members'])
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
      orgs([acme]),
      http.get('/api/orgs.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, grace] }),
      ),
    )
    renderApp(['/orgs/acme/members'])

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
      orgs([acme]),
      http.get('/api/orgs.listMembers', () =>
        HttpResponse.json({ ok: true, members: [ada, coOwner] }),
      ),
    )
    renderApp(['/orgs/acme/members'])

    expect(await screen.findByRole('combobox', { name: /role for ada lovelace/i })).toBeEnabled()
    expect(screen.getByRole('button', { name: /remove ada lovelace/i })).toBeEnabled()
    expect(screen.queryByText(/only owner/i)).not.toBeInTheDocument()
  })
})
