import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it, vi } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const acme = {
  id: '00000000-0000-4000-8000-000000000010',
  name: 'Acme',
  slug: 'acme',
  role: 'owner',
}
const api = {
  id: '00000000-0000-4000-8000-000000000101',
  key: 'API',
  name: 'Public API',
  team_id: acme.id,
}
const ada = {
  user_id: '00000000-0000-4000-8000-000000000001',
  email: 'a@b.co',
  full_name: 'Ada Lovelace',
  role: 'owner',
}
const vic = {
  ...ada,
  user_id: '00000000-0000-4000-8000-000000000002',
  full_name: 'Vic',
  role: 'viewer',
}

const task = (n: number, over: object = {}) => ({
  id: `00000000-0000-4000-8000-0000000002${String(n).padStart(2, '0')}`,
  project_id: api.id,
  number: n,
  key: `API-${n}`,
  title: `Task ${n}`,
  description: '',
  status: 'todo',
  priority: 'medium',
  reporter_id: ada.user_id,
  assignee: null,
  due_date: null,
  deleted_at: null,
  version: 1,
  tags: [],
  ...over,
})

const page = (tasks: unknown[], hasMore = false) => ({ ok: true, tasks, has_more: hasMore })

const base = (role = 'owner') => [
  http.get('/api/teams.list', () =>
    HttpResponse.json({ ok: true, teams: [{ ...acme, role }], response_metadata: {} }),
  ),
  http.get('/api/projects.get', () => HttpResponse.json({ ok: true, project: api })),
  http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [ada, vic] })),
]

const reject = (status: number, error: string, details: unknown = null) =>
  HttpResponse.json({ ok: false, error, message: 'x', details }, { status })

const url = '/teams/acme/projects/API/tasks'

describe('TasksPage', () => {
  it("shows each task's tags under its title", async () => {
    const bug = { id: 't-bug', name: 'Bug', color: 'red', is_active: true }
    const old = { id: 't-old', name: 'Old', color: 'gray', is_active: false }
    server.use(
      ...base(),
      http.get('/api/tasks.list', () =>
        HttpResponse.json(page([task(2, { tags: [bug, old] }), task(1)])),
      ),
    )
    renderApp([url])
    const row = await screen.findByRole('row', { name: /API-2/ })
    const tags = within(row).getByRole('list', { name: 'Tags' })
    expect(
      within(tags)
        .getAllByRole('listitem')
        .map((li) => li.textContent),
    ).toEqual(['Bug', 'Old (inactive)'])
    const untagged = screen.getByRole('row', { name: /API-1/ })
    expect(within(untagged).queryByRole('list', { name: 'Tags' })).not.toBeInTheDocument()
  })

  it('lists the tasks with their key and title', async () => {
    server.use(
      ...base(),
      http.get('/api/tasks.list', ({ request }) => {
        expect(new URL(request.url).searchParams.get('project_id')).toBe(api.id)
        return HttpResponse.json(page([task(2), task(1)]))
      }),
    )
    renderApp([url])
    const table = await screen.findByRole('table')
    expect(
      within(table)
        .getAllByRole('columnheader')
        .map((h) => h.textContent),
    ).toEqual(['ID', 'Title', 'Assignee', 'Priority', 'Status', 'Due date', 'Actions'])
    expect(await within(table).findByRole('row', { name: /API-2 Task 2/ })).toBeInTheDocument()
    expect(within(table).getAllByRole('row')).toHaveLength(3)
  })

  it('shows assignee name, priority, status and due date for each task, not the description', async () => {
    server.use(
      ...base(),
      http.get('/api/tasks.list', () =>
        HttpResponse.json(
          page([
            task(1, {
              description: 'Fix the login',
              assignee: { id: ada.user_id, name: 'Ada Lovelace' },
              priority: 'high',
              status: 'in_progress',
              due_date: '2026-12-24',
            }),
          ]),
        ),
      ),
    )
    renderApp([url])
    const row = await screen.findByRole('row', { name: /API-1/ })
    expect(within(row).queryByText('Fix the login')).not.toBeInTheDocument()
    expect(within(row).getByText('Ada Lovelace')).toBeInTheDocument()
    expect(within(row).getByText('High')).toBeInTheDocument()
    expect(within(row).getByText('In progress')).toBeInTheDocument()
    expect(
      within(row).getByText(new Date('2026-12-24T00:00:00').toLocaleDateString()),
    ).toBeInTheDocument()
  })

  it('flags overdue and due-soon dates of open tasks, not of finished ones', async () => {
    const today = new Date()
    const iso = (d: Date) =>
      `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-` +
      String(d.getDate()).padStart(2, '0')
    server.use(
      ...base(),
      http.get('/api/tasks.list', () =>
        HttpResponse.json(
          page([
            task(3, { due_date: '2020-01-01', status: 'done' }),
            task(2, { due_date: iso(today) }),
            task(1, { due_date: '2020-01-01' }),
          ]),
        ),
      ),
    )
    renderApp([url])
    const row = async (name: RegExp) => within(await screen.findByRole('row', { name }))
    expect((await row(/API-1 /)).getByText('(overdue)')).toBeInTheDocument()
    expect((await row(/API-2 /)).getByText('(due soon)')).toBeInTheDocument()
    expect((await row(/API-3 /)).queryByText(/overdue|due soon/)).not.toBeInTheDocument()
  })

  it('shows Unassigned and a dash for a task with no assignee or due date', async () => {
    server.use(
      ...base(),
      http.get('/api/tasks.list', () => HttpResponse.json(page([task(1)]))),
    )
    renderApp([url])
    const row = await screen.findByRole('row', { name: /API-1/ })
    expect(within(row).getByText('Unassigned')).toBeInTheDocument()
    expect(within(row).getByText('—')).toBeInTheDocument()
  })

  it('shows a former member by name', async () => {
    server.use(
      ...base(),
      http.get('/api/tasks.list', () =>
        HttpResponse.json(page([task(1, { assignee: { id: vic.user_id, name: 'Vic' } })])),
      ),
    )
    renderApp([url])
    const row = await screen.findByRole('row', { name: /API-1/ })
    expect(within(row).getByText('Vic')).toBeInTheDocument()
  })

  it('a viewer sees the same columns without the Actions column', async () => {
    server.use(
      ...base('viewer'),
      http.get('/api/tasks.list', () => HttpResponse.json(page([task(1)]))),
    )
    renderApp([url])
    const table = await screen.findByRole('table')
    expect(
      within(table)
        .getAllByRole('columnheader')
        .map((h) => h.textContent),
    ).toEqual(['ID', 'Title', 'Assignee', 'Priority', 'Status', 'Due date'])
  })

  it("goes to the task list from the project's own address", async () => {
    server.use(
      ...base(),
      http.get('/api/tasks.list', () => HttpResponse.json(page([task(1)]))),
    )
    const { router } = renderApp(['/teams/acme/projects/API'])
    expect(await screen.findByRole('link', { name: 'API-1' })).toBeInTheDocument()
    expect(router.state.location.pathname).toBe(url)
  })

  it('shows not-found at the project address for a project that does not exist', async () => {
    server.use(
      http.get('/api/projects.get', () => reject(404, 'not_found')),
      ...base(),
    )
    renderApp(['/teams/acme/projects/GONE'])
    expect(await screen.findByText(/page not found/i)).toBeInTheDocument()
  })

  it('shows not-found for a project that does not exist', async () => {
    server.use(
      http.get('/api/projects.get', () => reject(404, 'not_found')),
      ...base(),
    )
    renderApp([url])
    expect(await screen.findByText(/page not found/i)).toBeInTheDocument()
  })

  it('loads more tasks by asking for 25 more rows in the address', async () => {
    const limits: (string | null)[] = []
    server.use(
      ...base(),
      http.get('/api/tasks.list', ({ request }) => {
        const limit = new URL(request.url).searchParams.get('limit')
        limits.push(limit)
        return HttpResponse.json(limit === '25' ? page([task(2)], true) : page([task(2), task(1)]))
      }),
    )
    const { router } = renderApp([url])
    const u = userEvent.setup()
    await screen.findByText('Task 2')
    expect(screen.queryByText('Task 1')).not.toBeInTheDocument()
    await u.click(screen.getByRole('button', { name: /load more/i }))
    expect(await screen.findByText('Task 1')).toBeInTheDocument()
    expect(limits).toEqual(['25', '50'])
    expect(router.state.location.search).toBe('?rows=50')
    expect(screen.queryByRole('button', { name: /load more/i })).not.toBeInTheDocument()
  })

  it('stops offering more at 100 rows and says to filter', async () => {
    server.use(
      ...base(),
      http.get('/api/tasks.list', () => HttpResponse.json(page([task(1)], true))),
    )
    renderApp([`${url}?rows=100`])
    expect(await screen.findByText(/first 100 tasks.*filter/i)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /load more/i })).not.toBeInTheDocument()
  })

  describe('sorting', () => {
    const asked = () => {
      const calls: URLSearchParams[] = []
      server.use(
        ...base(),
        http.get('/api/tasks.list', ({ request }) => {
          calls.push(new URL(request.url).searchParams)
          return HttpResponse.json(page([task(2), task(1)]))
        }),
      )
      return calls
    }

    it('shows the key sorted newest first when the address has no sort', async () => {
      const calls = asked()
      renderApp([url])
      await screen.findByText('Task 2')
      expect(Object.fromEntries(calls[0])).toMatchObject({ sort: 'key', dir: 'desc' })
      expect(screen.getAllByRole('columnheader').map((h) => h.getAttribute('aria-sort'))).toEqual([
        'descending',
        'none',
        'none',
        'none',
        'none',
        'none',
        null,
      ])
    })

    it('opens a copied address in the same sort and size', async () => {
      const calls = asked()
      renderApp([`${url}?sort=title&dir=desc&rows=50`])
      await screen.findByText('Task 2')
      expect(Object.fromEntries(calls[0])).toMatchObject({
        sort: 'title',
        dir: 'desc',
        limit: '50',
      })
      expect(screen.getByRole('columnheader', { name: 'Title' })).toHaveAttribute(
        'aria-sort',
        'descending',
      )
    })

    it('falls back to the default view for nonsense in the address', async () => {
      const calls = asked()
      renderApp([`${url}?sort=description&dir=up&rows=abc`])
      await screen.findByText('Task 2')
      expect(Object.fromEntries(calls[0])).toMatchObject({ sort: 'key', dir: 'desc', limit: '25' })
    })

    it('sorts ascending, then descending, then back to the default on header clicks', async () => {
      const calls = asked()
      const { router } = renderApp([`${url}?rows=50`])
      const u = userEvent.setup()
      await screen.findByText('Task 2')
      const header = () => screen.getByRole('button', { name: 'Due date' })

      await u.click(header())
      await waitFor(() => expect(router.state.location.search).toBe('?sort=due_date&dir=asc'))
      await u.click(header())
      await waitFor(() => expect(router.state.location.search).toBe('?sort=due_date&dir=desc'))
      expect(calls.at(-1)?.get('sort')).toBe('due_date')
      await u.click(header())
      await waitFor(() => expect(router.state.location.search).toBe(''))
      await waitFor(() => expect(calls.at(-1)?.get('sort')).toBe('key'))
      expect(calls.at(-1)?.get('limit')).toBe('25')
    })

    it('flips the key between newest first and oldest first', async () => {
      asked()
      const { router } = renderApp([url])
      const u = userEvent.setup()
      await screen.findByText('Task 2')
      const header = () => screen.getByRole('button', { name: 'ID' })

      await u.click(header())
      await waitFor(() => expect(router.state.location.search).toBe('?sort=key&dir=asc'))
      await u.click(header())
      await waitFor(() => expect(router.state.location.search).toBe(''))
    })

    it('keeps the sort when a task is opened and closed', async () => {
      asked()
      const { router } = renderApp([`${url}?sort=title&dir=asc`])
      const u = userEvent.setup()
      await u.click(await screen.findByRole('link', { name: 'API-2' }))
      expect(router.state.location.pathname).toBe(`${url}/API-2`)
      expect(router.state.location.search).toBe('?sort=title&dir=asc')
    })
  })

  describe('filtering', () => {
    const asked = (respond = () => page([task(2), task(1)])) => {
      const calls: URLSearchParams[] = []
      server.use(
        ...base(),
        http.get('/api/tasks.list', ({ request }) => {
          calls.push(new URL(request.url).searchParams)
          return HttpResponse.json(respond())
        }),
      )
      return calls
    }
    const filterArgs = (params?: URLSearchParams) =>
      Object.fromEntries(
        ['search', 'status', 'priority', 'assignee'].map((k) => [k, params?.get(k) ?? null]),
      )

    it('sends no filters when the address has none', async () => {
      const calls = asked()
      renderApp([url])
      await screen.findByText('Task 2')
      expect(filterArgs(calls[0])).toEqual({
        search: null,
        status: null,
        priority: null,
        assignee: null,
      })
      expect(screen.queryByRole('button', { name: /clear filters/i })).not.toBeInTheDocument()
    })

    it('offers every status and priority', async () => {
      asked()
      renderApp([url])
      const options = (label: string) =>
        within(screen.getByLabelText(label))
          .getAllByRole('option')
          .map((o) => o.textContent)
      await screen.findByText('Task 2')
      expect(options('Filter by status')).toEqual([
        'All statuses',
        'To do',
        'In progress',
        'Done',
        'Cancelled',
      ])
      expect(options('Filter by priority')).toEqual([
        'All priorities',
        'Low',
        'Medium',
        'High',
        'Urgent',
      ])
    })

    it('offers every member of the team as an assignee, viewers too', async () => {
      asked()
      renderApp([url])
      const select = await screen.findByLabelText('Filter by assignee')
      await waitFor(() => expect(within(select).getByText('Vic')).toBeInTheDocument())
      expect(
        within(select)
          .getAllByRole('option')
          .map((o) => o.textContent),
      ).toEqual(['All assignees', 'Unassigned', 'Ada Lovelace', 'Vic'])
    })

    it('puts a chosen filter in the address and asks for it from the first page', async () => {
      const calls = asked()
      const { router } = renderApp([`${url}?sort=title&dir=asc&rows=50`])
      const u = userEvent.setup()
      await screen.findByText('Task 2')

      await u.selectOptions(screen.getByLabelText('Filter by status'), 'in_progress')
      await waitFor(() =>
        expect(router.state.location.search).toBe('?status=in_progress&sort=title&dir=asc'),
      )
      await u.selectOptions(screen.getByLabelText('Filter by priority'), 'urgent')
      const assignee = screen.getByLabelText('Filter by assignee')
      await waitFor(() => expect(within(assignee).getByText('Vic')).toBeInTheDocument())
      await u.selectOptions(assignee, vic.user_id)
      await waitFor(() => expect(calls.at(-1)?.get('assignee')).toBe(vic.user_id))
      expect(filterArgs(calls.at(-1))).toEqual({
        search: null,
        status: 'in_progress',
        priority: 'urgent',
        assignee: vic.user_id,
      })
      expect(calls.at(-1)?.get('limit')).toBe('25')
      expect(calls.at(-1)?.get('sort')).toBe('title')
    })

    it('filters for unassigned tasks', async () => {
      const calls = asked()
      const { router } = renderApp([url])
      const u = userEvent.setup()
      await screen.findByText('Task 2')
      await u.selectOptions(screen.getByLabelText('Filter by assignee'), 'unassigned')
      await waitFor(() => expect(router.state.location.search).toBe('?assignee=unassigned'))
      await waitFor(() => expect(calls.at(-1)?.get('assignee')).toBe('unassigned'))
    })

    it('searches once typing pauses, trimmed, with one address entry', async () => {
      const calls = asked()
      const { router } = renderApp([url])
      const u = userEvent.setup()
      await screen.findByText('Task 2')
      const box = screen.getByRole('searchbox', { name: 'Search tasks' })

      await u.type(box, '  login ')
      await waitFor(() => expect(router.state.location.search).toBe('?search=login'))
      await waitFor(() => expect(calls.at(-1)?.get('search')).toBe('login'))
      // Only the finished search was asked for, not each keystroke.
      expect(calls.map((c) => c.get('search'))).toEqual([null, 'login'])
      expect(box).toHaveValue('  login ')
      expect(router.state.historyAction).toBe('REPLACE')
    })

    it('opens a copied address with its filters set', async () => {
      const calls = asked()
      renderApp([`${url}?search=fix&status=done&priority=high&assignee=${ada.user_id}`])
      await screen.findByText('Task 2')
      expect(filterArgs(calls[0])).toEqual({
        search: 'fix',
        status: 'done',
        priority: 'high',
        assignee: ada.user_id,
      })
      expect(screen.getByRole('searchbox', { name: 'Search tasks' })).toHaveValue('fix')
      expect(screen.getByLabelText('Filter by status')).toHaveValue('done')
      expect(screen.getByLabelText('Filter by priority')).toHaveValue('high')
      await waitFor(() =>
        expect(screen.getByLabelText('Filter by assignee')).toHaveValue(ada.user_id),
      )
    })

    it('ignores filters in the address the server would reject', async () => {
      const calls = asked()
      renderApp([`${url}?status=open&priority=critical&assignee=nobody&search=%20%20`])
      await screen.findByText('Task 2')
      expect(filterArgs(calls[0])).toEqual({
        search: null,
        status: null,
        priority: null,
        assignee: null,
      })
    })

    it('says when nothing matches and clears every filter at once', async () => {
      const calls = asked()
      server.use(
        http.get('/api/tasks.list', ({ request }) => {
          const params = new URL(request.url).searchParams
          calls.push(params)
          return HttpResponse.json(page(params.get('status') ? [] : [task(1)]))
        }),
      )
      const { router } = renderApp([`${url}?search=zzz&status=done`])
      const u = userEvent.setup()
      expect(await screen.findByText('No tasks match these filters.')).toBeInTheDocument()

      await u.click(screen.getByRole('button', { name: /clear filters/i }))
      await waitFor(() => expect(router.state.location.search).toBe(''))
      expect(await screen.findByText('Task 1')).toBeInTheDocument()
      expect(screen.getByRole('searchbox', { name: 'Search tasks' })).toHaveValue('')
      expect(screen.getByLabelText('Filter by status')).toHaveValue('')
    })

    it('keeps the filters when a task is opened and closed', async () => {
      asked()
      const { router } = renderApp([`${url}?status=todo`])
      const u = userEvent.setup()
      await u.click(await screen.findByRole('link', { name: 'API-2' }))
      expect(router.state.location.pathname).toBe(`${url}/API-2`)
      expect(router.state.location.search).toBe('?status=todo')
    })

    it('keeps the filters when the sort changes', async () => {
      asked()
      const { router } = renderApp([`${url}?priority=low`])
      const u = userEvent.setup()
      await screen.findByText('Task 2')
      await u.click(screen.getByRole('button', { name: 'Title' }))
      await waitFor(() =>
        expect(router.state.location.search).toBe('?priority=low&sort=title&dir=asc'),
      )
    })
  })

  describe('filtering by tag', () => {
    const BUG = '00000000-0000-4000-8000-0000000003b1'
    const UI = '00000000-0000-4000-8000-0000000003c1'
    const OLD = '00000000-0000-4000-8000-0000000003d1'
    const teamTags = [
      { id: BUG, team_id: acme.id, name: 'Bug', color: 'red', is_active: true },
      { id: OLD, team_id: acme.id, name: 'Old', color: 'gray', is_active: false },
      { id: UI, team_id: acme.id, name: 'UI', color: 'blue', is_active: true },
    ]
    const asked = () => {
      const calls: URLSearchParams[] = []
      server.use(
        http.get('/api/tags.list', () =>
          HttpResponse.json({ ok: true, tags: teamTags, has_more: false }),
        ),
        http.get('/api/tasks.list', ({ request }) => {
          calls.push(new URL(request.url).searchParams)
          return HttpResponse.json(page([task(2), task(1)]))
        }),
        ...base(),
      )
      return calls
    }
    const tagMenuButton = () => screen.getByRole('button', { name: /^filter by tag/i })

    it("lists the team's tags, inactive ones too, and sends each picked tag", async () => {
      const calls = asked()
      const { router } = renderApp([url])
      const u = userEvent.setup()
      await screen.findByText('Task 2')
      expect(tagMenuButton()).toHaveTextContent('All tags')

      await u.click(tagMenuButton())
      const items = await screen.findAllByRole('menuitemcheckbox')
      expect(items.map((i) => i.textContent)).toEqual(['Bug', 'Old (inactive)', 'UI'])
      await u.click(screen.getByRole('menuitemcheckbox', { name: /Bug/ }))
      await u.click(screen.getByRole('menuitemcheckbox', { name: /UI/ }))

      await waitFor(() => expect(calls.at(-1)?.getAll('tags')).toEqual([BUG, UI]))
      expect(router.state.location.search).toBe(`?tag=${BUG}&tag=${UI}`)
      expect(tagMenuButton()).toHaveTextContent('2 tags')
    })

    it('opens a copied address with its tags picked, and Any tag drops them', async () => {
      const calls = asked()
      const { router } = renderApp([`${url}?tag=${BUG}&tag=not-an-id`])
      const u = userEvent.setup()
      await screen.findByText('Task 2')
      expect(calls[0].getAll('tags')).toEqual([BUG])
      await waitFor(() => expect(tagMenuButton()).toHaveTextContent('Bug'))

      await u.click(tagMenuButton())
      expect(await screen.findByRole('menuitemcheckbox', { name: /Bug/ })).toHaveAttribute(
        'aria-checked',
        'true',
      )
      await u.click(screen.getByRole('menuitem', { name: 'Any tag' }))

      await waitFor(() => expect(router.state.location.search).toBe(''))
      expect(calls.at(-1)?.getAll('tags')).toEqual([])
    })

    it('is cleared with the other filters', async () => {
      asked()
      const { router } = renderApp([`${url}?tag=${UI}&status=todo`])
      const u = userEvent.setup()
      await screen.findByText('Task 2')

      await u.click(screen.getByRole('button', { name: /clear filters/i }))

      await waitFor(() => expect(router.state.location.search).toBe(''))
      expect(tagMenuButton()).toHaveTextContent('All tags')
    })
  })

  describe('deleted tasks', () => {
    const gone = task(2, { title: 'Gone', deleted_at: '2026-12-01T10:00:00Z' })
    const asked = (role = 'owner') => {
      const calls: URLSearchParams[] = []
      server.use(
        ...base(role),
        http.get('/api/tasks.list', ({ request }) => {
          const params = new URL(request.url).searchParams
          calls.push(params)
          const deleted = params.get('deleted') === 'true'
          return HttpResponse.json(page(deleted ? [gone] : [task(3), task(1)]))
        }),
      )
      return calls
    }

    it('an owner switches to only the deleted tasks, with the toggle in the address', async () => {
      const calls = asked()
      const { router } = renderApp([url])
      const u = userEvent.setup()
      await screen.findByText('Task 3')
      expect(calls[0].get('deleted')).toBeNull()
      expect(screen.queryByText('Gone')).not.toBeInTheDocument()

      await u.click(screen.getByRole('checkbox', { name: 'Deleted only' }))
      await waitFor(() => expect(router.state.location.search).toBe('?deleted=true'))
      expect(await screen.findByRole('row', { name: /API-2 Gone/ })).toBeInTheDocument()
      expect(calls.at(-1)?.get('deleted')).toBe('true')
      expect(screen.queryByText('Task 3')).not.toBeInTheDocument()
      expect(screen.queryByText('Task 1')).not.toBeInTheDocument()
    })

    it('a deleted task has no delete button and does not open the detail sheet', async () => {
      asked()
      renderApp([`${url}?deleted=true`])
      const row = await screen.findByRole('row', { name: /API-2 Gone/ })
      expect(within(row).queryByRole('button', { name: /delete/i })).not.toBeInTheDocument()
      expect(within(row).queryByRole('link')).not.toBeInTheDocument()
    })

    it('opens a copied address with the toggle on, and clears it with the rest', async () => {
      asked()
      const { router } = renderApp([`${url}?deleted=true`])
      const u = userEvent.setup()
      const toggle = await screen.findByRole('checkbox', { name: 'Deleted only' })
      expect(toggle).toBeChecked()
      await u.click(screen.getByRole('button', { name: /clear filters/i }))
      await waitFor(() => expect(router.state.location.search).toBe(''))
      expect(await screen.findByText('Task 3')).toBeInTheDocument()
      expect(screen.getByRole('checkbox', { name: 'Deleted only' })).not.toBeChecked()
    })

    it.each(['contributor', 'viewer'])(
      'a %s has no toggle and never asks for them, even from the address',
      async (role) => {
        const calls = asked(role)
        renderApp([`${url}?deleted=true`])
        await screen.findByText('Task 3')
        expect(calls[0].get('deleted')).toBeNull()
        expect(screen.queryByRole('checkbox', { name: 'Deleted only' })).not.toBeInTheDocument()
        expect(screen.queryByRole('button', { name: /clear filters/i })).not.toBeInTheDocument()
      },
    )
  })

  describe('creating', () => {
    it('Cancel closes the dialog without calling the API', async () => {
      const spy = vi.fn()
      server.use(
        ...base(),
        http.get('/api/tasks.list', () => HttpResponse.json(page([]))),
        http.post('/api/tasks.create', () => {
          spy()
          return HttpResponse.json({ ok: true, task: task(1) })
        }),
      )
      renderApp([url])
      const u = userEvent.setup()
      await u.click(await screen.findByRole('button', { name: /create task/i }))
      await u.type(await screen.findByLabelText('Title'), 'Nope')
      await u.click(screen.getByRole('button', { name: /^cancel$/i }))
      await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
      expect(spy).not.toHaveBeenCalled()
    })

    it('creates with the defaults and shows the new task with its key', async () => {
      let created = false
      let body: unknown
      server.use(
        ...base(),
        http.get('/api/tasks.list', () => HttpResponse.json(page(created ? [task(1)] : []))),
        http.post('/api/tasks.create', async ({ request }) => {
          body = await request.json()
          created = true
          return HttpResponse.json({ ok: true, task: task(1) })
        }),
      )
      renderApp([url])
      const u = userEvent.setup()
      await u.click(await screen.findByRole('button', { name: /create task/i }))
      await u.type(await screen.findByLabelText('Title'), '  Task 1 ')
      await u.click(screen.getByRole('button', { name: /^create$/i }))
      expect(await screen.findByRole('row', { name: /API-1 Task 1/ })).toBeInTheDocument()
      expect(body).toEqual({
        project_id: api.id,
        title: 'Task 1',
        description: '',
        priority: 'medium',
        assignee_id: null,
        due_date: null,
      })
    })

    it('shows an empty title next to the field and keeps what was typed', async () => {
      server.use(
        ...base(),
        http.get('/api/tasks.list', () => HttpResponse.json(page([]))),
      )
      renderApp([url])
      const u = userEvent.setup()
      await u.click(await screen.findByRole('button', { name: /create task/i }))
      await u.type(await screen.findByLabelText('Description'), 'keep me')
      await u.click(screen.getByRole('button', { name: /^create$/i }))
      expect(await screen.findByText('Title is required')).toBeInTheDocument()
      expect(screen.getByLabelText('Description')).toHaveValue('keep me')
    })

    it('offers the optional details and sends them', async () => {
      let body: unknown
      server.use(
        ...base(),
        http.get('/api/tasks.list', () => HttpResponse.json(page([]))),
        http.post('/api/tasks.create', async ({ request }) => {
          body = await request.json()
          return HttpResponse.json({ ok: true, task: task(1) })
        }),
      )
      renderApp([url])
      const u = userEvent.setup()
      await u.click(await screen.findByRole('button', { name: /create task/i }))
      await u.type(await screen.findByLabelText('Title'), 'Full')
      await u.type(screen.getByLabelText('Description'), 'Details')
      await u.selectOptions(screen.getByLabelText('Priority'), 'urgent')
      const assignee = screen.getByLabelText('Assignee')
      // Viewers cannot be assigned, so only contributors and owners are offered.
      await waitFor(() => expect(within(assignee).getByText('Ada Lovelace')).toBeInTheDocument())
      expect(within(assignee).queryByText('Vic')).not.toBeInTheDocument()
      await u.selectOptions(assignee, ada.user_id)
      await u.type(screen.getByLabelText('Due date'), '2026-12-31')
      await u.click(screen.getByRole('button', { name: /^create$/i }))
      await waitFor(() =>
        expect(body).toEqual({
          project_id: api.id,
          title: 'Full',
          description: 'Details',
          priority: 'urgent',
          assignee_id: ada.user_id,
          due_date: '2026-12-31',
        }),
      )
    })

    it('shows a server problem next to its field', async () => {
      server.use(
        ...base(),
        http.get('/api/tasks.list', () => HttpResponse.json(page([]))),
        http.post('/api/tasks.create', () =>
          reject(422, 'invalid_arguments', {
            fields: [{ field: 'due_date', message: 'Input should be a valid date' }],
          }),
        ),
      )
      renderApp([url])
      const u = userEvent.setup()
      await u.click(await screen.findByRole('button', { name: /create task/i }))
      await u.type(await screen.findByLabelText('Title'), 'X')
      await u.click(screen.getByRole('button', { name: /^create$/i }))
      expect(await screen.findByText('Input should be a valid date')).toBeInTheDocument()
      expect(screen.getByLabelText('Title')).toHaveValue('X')
    })

    it('shows a refused assignee next to the assignee field', async () => {
      server.use(
        ...base(),
        http.get('/api/tasks.list', () => HttpResponse.json(page([]))),
        http.post('/api/tasks.create', () => reject(409, 'invalid_assignee')),
      )
      renderApp([url])
      const u = userEvent.setup()
      await u.click(await screen.findByRole('button', { name: /create task/i }))
      await u.type(await screen.findByLabelText('Title'), 'X')
      await u.click(screen.getByRole('button', { name: /^create$/i }))
      expect(await screen.findByText(/choose a contributor or owner/i)).toBeInTheDocument()
    })
  })

  describe('opening a task by its address', () => {
    it('links each row to its address and shows all details read-only', async () => {
      server.use(
        ...base(),
        http.get('/api/tasks.list', () => HttpResponse.json(page([task(7)]))),
        http.get('/api/tasks.getByKey', ({ request }) => {
          const q = new URL(request.url).searchParams
          expect(q.get('team_id')).toBe(acme.id)
          expect(q.get('key')).toBe('API-7')
          return HttpResponse.json({
            ok: true,
            task: task(7, {
              description: 'Write it down',
              priority: 'high',
              assignee: { id: ada.user_id, name: 'Ada Lovelace' },
              due_date: '2026-12-31',
            }),
          })
        }),
      )
      const { router } = renderApp([url])
      const u = userEvent.setup()
      await u.click(await screen.findByRole('link', { name: 'API-7' }))
      expect(router.state.location.pathname).toBe(`${url}/API-7`)
      const sheet = await screen.findByRole('dialog')
      expect(await within(sheet).findByText('Write it down')).toBeInTheDocument()
      expect(sheet).toHaveTextContent('Task 7')
      expect(sheet).toHaveTextContent('High')
      expect(sheet).toHaveTextContent('To do')
      expect(await within(sheet).findByText('Ada Lovelace')).toBeInTheDocument()
      expect(sheet).toHaveTextContent(new Date('2026-12-31T00:00:00').toLocaleDateString())
      expect(within(sheet).queryByRole('form', { name: /^edit/i })).not.toBeInTheDocument()
      // The list stays behind the sheet; closing returns to it.
      await u.click(within(sheet).getByRole('button', { name: /close/i }))
      await waitFor(() => expect(router.state.location.pathname).toBe(url))
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    })

    it('flags an overdue due date in the sheet too', async () => {
      server.use(
        ...base(),
        http.get('/api/tasks.list', () => HttpResponse.json(page([]))),
        http.get('/api/tasks.getByKey', () =>
          HttpResponse.json({ ok: true, task: task(7, { due_date: '2020-01-01' }) }),
        ),
      )
      renderApp([`${url}/API-7`])
      const sheet = await screen.findByRole('dialog')
      expect(await within(sheet).findByText('(overdue)')).toBeInTheDocument()
    })

    it('shows not found for a deleted or unknown task', async () => {
      server.use(
        ...base(),
        http.get('/api/tasks.list', () => HttpResponse.json(page([]))),
        http.get('/api/tasks.getByKey', () => reject(404, 'not_found')),
      )
      renderApp([`${url}/API-99`])
      expect(await screen.findByText('Task not found')).toBeInTheDocument()
    })
  })

  describe('deleting', () => {
    it('confirms first; Cancel changes nothing', async () => {
      const spy = vi.fn()
      server.use(
        ...base(),
        http.get('/api/tasks.list', () => HttpResponse.json(page([task(1)]))),
        http.post('/api/tasks.delete', () => {
          spy()
          return HttpResponse.json({ ok: true })
        }),
      )
      renderApp([url])
      const u = userEvent.setup()
      await u.click(await screen.findByRole('button', { name: 'Delete API-1' }))
      expect(await screen.findByRole('dialog')).toHaveTextContent(/delete API-1: Task 1\?/i)
      await u.click(screen.getByRole('button', { name: /^cancel$/i }))
      await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
      expect(spy).not.toHaveBeenCalled()
      expect(screen.getByText('Task 1')).toBeInTheDocument()
    })

    it('removes the task from the list once confirmed', async () => {
      let deleted = false
      let body: unknown
      server.use(
        ...base(),
        http.get('/api/tasks.list', () => HttpResponse.json(page(deleted ? [] : [task(1)]))),
        http.post('/api/tasks.delete', async ({ request }) => {
          body = await request.json()
          deleted = true
          return HttpResponse.json({ ok: true })
        }),
      )
      renderApp([url])
      const u = userEvent.setup()
      await u.click(await screen.findByRole('button', { name: 'Delete API-1' }))
      await u.click(await screen.findByRole('button', { name: /^delete$/i }))
      await waitFor(() => expect(screen.queryByText('Task 1')).not.toBeInTheDocument())
      expect(body).toEqual({ task_id: task(1).id })
    })
  })

  it('gives viewers the list and the sheet but no create or delete controls', async () => {
    server.use(
      ...base('viewer'),
      http.get('/api/tasks.list', () => HttpResponse.json(page([task(1)]))),
    )
    renderApp([url])
    expect(await screen.findByRole('link', { name: 'API-1' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /create task/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /delete/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('columnheader', { name: /actions/i })).not.toBeInTheDocument()
  })
})
