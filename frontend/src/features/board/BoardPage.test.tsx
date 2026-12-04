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
  assignee: null,
  due_date: null,
  ...over,
})

const cards = [
  card(2, 'todo', 1),
  card(1, 'todo', 0, { assignee: { id: 'u1', name: 'Ada Lovelace' } }),
  card(3, 'in_progress', 0),
]

const backend = (role = 'owner') => [
  http.get('/api/orgs.list', () =>
    HttpResponse.json({ ok: true, orgs: [{ ...acme, role }], response_metadata: {} }),
  ),
  http.get('/api/projects.get', () =>
    HttpResponse.json({ ok: true, project: { ...project, org_id: acme.id } }),
  ),
  http.get('/api/tasks.board', () =>
    HttpResponse.json({ ok: true, tasks: cards, has_more: false }),
  ),
  http.get('/api/tasks.list', () => HttpResponse.json({ ok: true, tasks: [], has_more: false })),
]

const boardUrl = '/orgs/acme/projects/API/board'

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

  it('gives viewers no way to move cards', async () => {
    server.use(...backend('viewer'))
    renderApp([boardUrl])

    await screen.findByRole('list', { name: 'To do' })
    expect(screen.queryByRole('button', { name: /^move/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /create task/i })).not.toBeInTheDocument()
  })

  it('moves a card at once and keeps it there when the server agrees', async () => {
    let body: unknown
    server.use(
      ...backend(),
      http.post('/api/tasks.move', async ({ request }) => {
        body = await request.json()
        await delay(50)
        return HttpResponse.json({ ok: true, task: {} })
      }),
    )
    const { store } = renderApp([boardUrl])
    await screen.findByRole('list', { name: 'To do' })

    const moving = store.dispatch(
      api.endpoints.tasksMove.initiate({
        tasksMoveRequest: { task_id: cards[1].id, status: 'in_progress', position: 1 },
      }),
    )

    await waitFor(() => expect(column('In progress')).toEqual(['API-3', 'API-1']))
    expect(column('To do')).toEqual(['API-2'])
    await moving
    expect(body).toEqual({ task_id: cards[1].id, status: 'in_progress', position: 1 })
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

  it('opens a card in the detail sheet and closes back to the board', async () => {
    const u = userEvent.setup()
    server.use(
      ...backend(),
      http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members: [] })),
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
    const { router } = renderApp(['/orgs/acme/projects/API'])
    await waitFor(() =>
      expect(router.state.location.pathname).toBe('/orgs/acme/projects/API/tasks'),
    )

    const views = await screen.findByRole('navigation', { name: 'Task view' })
    await u.click(within(views).getByRole('link', { name: 'Board' }))

    await screen.findByRole('list', { name: 'To do' })
    expect(localStorage.getItem(TASK_VIEW_KEY)).toBe('board')
    await router.navigate('/orgs/acme/projects/API')
    await waitFor(() => expect(router.state.location.pathname).toBe(boardUrl))
  })
})

describe('moveErrorMessage', () => {
  it('explains a refused move', () => {
    expect(moveErrorMessage({ status: 404, data: { error: 'not_found' } })).toMatch(/no longer/)
    expect(moveErrorMessage({ status: 403, data: { error: 'permission_denied' } })).toMatch(
      /not allowed/,
    )
    expect(
      moveErrorMessage({ status: 409, data: { error: 'wip_limit_exceeded', message: 'Limit.' } }),
    ).toBe('Limit.')
    expect(moveErrorMessage({ status: 'FETCH_ERROR' })).toMatch(/connection/)
  })
})
