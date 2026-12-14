import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { delay, http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { api } from '@/api/enhanced'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'
import { TASK_VIEW_KEY } from '@/ui/uiSlice'
import { moveErrorMessage } from './moveError'

const acme = { id: '00000000-0000-4000-8000-000000000010', name: 'Acme', slug: 'acme' }
const project = { id: '00000000-0000-4000-8000-000000000101', key: 'API', name: 'Public API' }

const card = (number: number, status: string, position: number, over: object = {}) => ({
  id: `00000000-0000-4000-8000-00000000020${number}`,
  number,
  key: `API-${number}`,
  title: `Task ${number}`,
  status,
  priority: 'medium',
  position,
  finished_at: null,
  assignee: null,
  due_date: null,
  tags: [],
  ...over,
})

const cards = [
  card(2, 'todo', 1),
  card(1, 'todo', 0, { assignee: { id: 'u1', name: 'Ada Lovelace' } }),
  card(3, 'in_progress', 0),
]

type Over = Record<string, { total?: number; older?: number }>

/** The board response for these cards: counts are the cards', plus `over` per status. */
const boardOf = (shown: { status: string }[], over: Over = {}) => ({
  ok: true,
  tasks: shown,
  columns: ['todo', 'in_progress', 'done', 'cancelled'].map((status) => ({
    status,
    total: shown.filter((c) => c.status === status).length + (over[status]?.total ?? 0),
    older: over[status]?.older ?? 0,
  })),
  finished_shown_days: 14,
})

const backend = (role = 'owner') => [
  http.get('/api/teams.list', () =>
    HttpResponse.json({ ok: true, teams: [{ ...acme, role }], response_metadata: {} }),
  ),
  http.get('/api/projects.get', () =>
    HttpResponse.json({ ok: true, project: { ...project, team_id: acme.id } }),
  ),
  http.get('/api/tasks.board', () => HttpResponse.json(boardOf(cards))),
  http.get('/api/tasks.list', () => HttpResponse.json({ ok: true, tasks: [], has_more: false })),
]

const boardUrl = '/teams/acme/projects/API/board'

/** The keys in a column, top first. */
const column = (name: string) =>
  within(screen.getByRole('list', { name }))
    .queryAllByRole('link')
    .map((l) => l.textContent)

describe('the kanban board', () => {
  it('shows a column per status with the cards in position order', async () => {
    server.use(...backend())
    renderApp([boardUrl])

    await screen.findByRole('list', { name: 'To do' })
    expect(column('To do')).toEqual(['API-1', 'API-2'])
    expect(column('In progress')).toEqual(['API-3'])
    expect(column('Done')).toEqual([])
    expect(column('Cancelled')).toEqual([])
    expect(screen.getByRole('img', { name: 'Assigned to Ada Lovelace' })).toHaveTextContent('AL')
    expect(screen.getByRole('button', { name: 'Move API-1' })).toBeInTheDocument()
  })

  it("shows each card's tags under its title", async () => {
    const tags = [
      { id: 't-bug', name: 'Bug', color: 'red', is_active: true },
      { id: 't-ui', name: 'UI', color: 'blue', is_active: true },
    ]
    server.use(
      // First match wins, so this comes before the default board.
      http.get('/api/tasks.board', () =>
        HttpResponse.json(boardOf([card(1, 'todo', 0, { tags }), card(2, 'todo', 1)])),
      ),
      ...backend(),
    )
    renderApp([boardUrl])

    const todo = await screen.findByRole('list', { name: 'To do' })
    const [tagged] = within(todo).getAllByRole('list', { name: 'Tags' })
    expect(
      within(tagged)
        .getAllByRole('listitem')
        .map((li) => li.textContent),
    ).toEqual(['Bug', 'UI'])
    expect(within(todo).getAllByRole('list', { name: 'Tags' })).toHaveLength(1)
    expect(column('To do')).toEqual(['API-1', 'API-2'])
  })

  it('gives viewers no way to move cards', async () => {
    server.use(...backend('viewer'))
    renderApp([boardUrl])

    await screen.findByRole('list', { name: 'To do' })
    expect(screen.queryByRole('button', { name: /^move/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /create task/i })).not.toBeInTheDocument()
  })

  it('moves a card at once and keeps it there when the server agrees', async () => {
    // The server holds its answer until the test releases it, so the first checks run while the
    // move is certainly pending; once it agrees, the board it sends has the card moved too.
    let body: unknown
    let release!: () => void
    const answered = new Promise<void>((resolve) => (release = resolve))
    let moved = false
    let boardReads = 0
    const afterMove = [
      card(2, 'todo', 0),
      cards[2],
      { ...cards[1], status: 'in_progress', position: 1 },
    ]
    server.use(
      http.get('/api/tasks.board', () => {
        boardReads += 1
        return HttpResponse.json(boardOf(moved ? afterMove : cards))
      }),
      http.post('/api/tasks.move', async ({ request }) => {
        body = await request.json()
        await answered
        moved = true
        return HttpResponse.json({ ok: true, task: {} })
      }),
      ...backend(),
    )
    const { store } = renderApp([boardUrl])
    await screen.findByRole('list', { name: 'To do' })
    const readsBeforeMove = boardReads

    const moving = store.dispatch(
      api.endpoints.tasksMove.initiate({
        tasksMoveRequest: { task_id: cards[1].id, status: 'in_progress', position: 1 },
      }),
    )

    // At once: the server has not answered yet.
    await waitFor(() => expect(column('In progress')).toEqual(['API-3', 'API-1']))
    expect(column('To do')).toEqual(['API-2'])
    // The counts move with the card: To do and In progress now hold 1 and 2.
    expect(screen.getByLabelText('2 tasks')).toBeInTheDocument()
    expect(boardReads).toBe(readsBeforeMove)

    release()
    await moving
    expect(body).toEqual({ task_id: cards[1].id, status: 'in_progress', position: 1 })
    // The move refetches the board; the card stays where it was dropped.
    await waitFor(() => expect(boardReads).toBeGreaterThan(readsBeforeMove))
    await waitFor(() => expect(column('In progress')).toEqual(['API-3', 'API-1']))
    expect(column('To do')).toEqual(['API-2'])
  })

  it('snaps the card back when the server refuses the move', async () => {
    server.use(
      ...backend(),
      http.post('/api/tasks.move', async () => {
        await delay(50)
        return HttpResponse.json(
          { ok: false, error: 'wip_limit_exceeded', message: 'Limit reached.' },
          { status: 409 },
        )
      }),
    )
    const { store } = renderApp([boardUrl])
    await screen.findByRole('list', { name: 'To do' })

    const moving = store.dispatch(
      api.endpoints.tasksMove.initiate({
        tasksMoveRequest: { task_id: cards[1].id, status: 'done', position: 0 },
      }),
    )
    await waitFor(() => expect(column('Done')).toEqual(['API-1']))
    await moving

    await waitFor(() => expect(column('Done')).toEqual([]))
    expect(column('To do')).toEqual(['API-1', 'API-2'])
  })

  it('shows the latest finished first in done, whatever the order sent', async () => {
    const done = (number: number, finishedAt: string) =>
      card(number, 'done', 0, { position: null, finished_at: finishedAt })
    server.use(
      http.get('/api/tasks.board', () =>
        HttpResponse.json(
          boardOf([done(4, '2027-03-01T09:00:00Z'), done(5, '2027-03-01T11:00:00Z')]),
        ),
      ),
      ...backend(),
    )
    renderApp([boardUrl])

    await waitFor(() => expect(column('Done')).toEqual(['API-5', 'API-4']))
  })

  it('opens a card in the detail sheet and closes back to the board', async () => {
    const u = userEvent.setup()
    server.use(
      ...backend(),
      http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [] })),
      http.get('/api/tasks.getByKey', () =>
        HttpResponse.json({
          ok: true,
          task: {
            ...card(1, 'todo', 0),
            project_id: project.id,
            description: '',
            reporter_id: 'u1',
            version: 1,
          },
        }),
      ),
    )
    const { router } = renderApp([boardUrl])

    await u.click(await screen.findByRole('link', { name: 'API-1' }))

    const sheet = await screen.findByRole('dialog')
    expect(await within(sheet).findByText('Task 1')).toBeInTheDocument()
    await u.keyboard('{Escape}')
    await waitFor(() => expect(router.state.location.pathname).toBe(boardUrl))
  })

  it('remembers the board, so the project opens on it next time', async () => {
    const u = userEvent.setup()
    server.use(...backend())
    const { router } = renderApp(['/teams/acme/projects/API'])
    await waitFor(() =>
      expect(router.state.location.pathname).toBe('/teams/acme/projects/API/tasks'),
    )

    const views = await screen.findByRole('navigation', { name: 'Task view' })
    await u.click(within(views).getByRole('link', { name: 'Board' }))

    await screen.findByRole('list', { name: 'To do' })
    expect(localStorage.getItem(TASK_VIEW_KEY)).toBe('board')
    await router.navigate('/teams/acme/projects/API')
    await waitFor(() => expect(router.state.location.pathname).toBe(boardUrl))
  })
})

describe('long columns', () => {
  it('shows each column count and loads more of a column on request', async () => {
    const u = userEvent.setup()
    const asked: string[] = []
    server.use(
      http.get('/api/tasks.board', ({ request }) => {
        asked.push(new URL(request.url).searchParams.get('limit_todo') ?? '')
        return HttpResponse.json(boardOf(cards, { todo: { total: 70 } }))
      }),
      ...backend(),
    )
    renderApp([boardUrl])

    const more = await screen.findByRole('button', { name: 'Show 50 more' })
    expect(screen.getByLabelText('72 tasks')).toBeInTheDocument()
    await u.click(more)

    await waitFor(() => expect(asked).toEqual(['50', '100']))
  })

  it('links to the finished tasks that have left the board', async () => {
    server.use(
      http.get('/api/tasks.board', () => HttpResponse.json(boardOf([], { done: { older: 3 } }))),
      ...backend(),
    )
    renderApp([boardUrl])

    const link = await screen.findByRole('link', { name: /3 finished over 14 days ago/ })
    expect(link).toHaveAttribute('href', '/teams/acme/projects/API/tasks?status=done')
    expect(screen.queryByText('No tasks yet.')).not.toBeInTheDocument()
  })
})

describe('moveErrorMessage', () => {
  it('explains a refused move', () => {
    expect(moveErrorMessage({ status: 404, data: { error: 'not_found' } })).toMatch(/no longer/)
    expect(moveErrorMessage({ status: 403, data: { error: 'permission_denied' } })).toMatch(
      /not allowed/,
    )
    expect(
      moveErrorMessage({
        status: 409,
        data: { error: 'wip_limit_exceeded', details: { wip_limit: 3, in_progress: 3 } },
      }),
    ).toMatch(/already has 3 tasks in progress/)
    expect(
      moveErrorMessage({ status: 409, data: { error: 'task_gone_odd', message: 'Odd.' } }),
    ).toBe('Odd.')
    expect(moveErrorMessage({ status: 'FETCH_ERROR' })).toMatch(/connection/)
  })
})
