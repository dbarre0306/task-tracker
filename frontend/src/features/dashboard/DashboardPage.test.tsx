import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import type {
  DashboardGetResponse,
  DashboardTaskListOut,
  DashboardTaskOut,
  TeamOut,
} from '@/api/generated'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'
import { localToday } from './dashboardModel'

const acme: TeamOut = {
  id: '00000000-0000-4000-8000-000000000010',
  name: 'Acme',
  slug: 'acme',
  role: 'owner',
}
const beta: TeamOut = {
  id: '00000000-0000-4000-8000-000000000011',
  name: 'Beta',
  slug: 'beta',
  role: 'contributor',
}

/** A day relative to today on the test machine's calendar. */
function day(offset: number): string {
  const d = new Date()
  d.setDate(d.getDate() + offset)
  return localToday(d)
}

function task(key: string, title: string, extra: Partial<DashboardTaskOut> = {}): DashboardTaskOut {
  return {
    id: `id-${key}`,
    key,
    title,
    status: 'todo',
    priority: 'medium',
    due_date: null,
    project: { key: key.split('-')[0], name: 'Public API' },
    team: { id: acme.id, name: acme.name, slug: acme.slug },
    assignee: { id: 'me', name: 'Ada Lovelace' },
    ...extra,
  }
}

const list = (...tasks: DashboardTaskOut[]): DashboardTaskListOut => ({
  tasks,
  total: tasks.length,
})
const none = list()

function dashboard(extra: Partial<DashboardGetResponse> = {}): DashboardGetResponse {
  return {
    ok: true,
    mine: {
      overdue: list(task('API-1', 'Fix login', { due_date: day(-3), priority: 'high' })),
      due_soon: list(task('API-2', 'Ship docs', { due_date: day(1) })),
      in_progress: { tasks: [task('API-3', 'Refactor', { status: 'in_progress' })], total: 4 },
      up_next: none,
      wip: [{ team: { id: acme.id, name: 'Acme', slug: 'acme' }, in_progress: 3, wip_limit: 3 }],
      due_days: [{ day: day(1), count: 1 }],
    },
    owned: null,
    ...extra,
  }
}

/** Serve the teams and the dashboard, remembering each dashboard request's arguments. */
function serve(teams: TeamOut[], body: DashboardGetResponse = dashboard()) {
  const asked: URLSearchParams[] = []
  server.use(
    http.get('/api/teams.list', () =>
      HttpResponse.json({ ok: true, teams, response_metadata: {} }),
    ),
    http.get('/api/dashboard.get', ({ request }) => {
      asked.push(new URL(request.url).searchParams)
      return HttpResponse.json(body)
    }),
  )
  return asked
}

describe('DashboardPage', () => {
  it("sums up the user's own tasks and lists them, most pressing first", async () => {
    const asked = serve([acme])
    renderApp(['/'])

    expect(await screen.findByRole('heading', { level: 1, name: 'Dashboard' })).toBeInTheDocument()
    const summary = await screen.findByText(/^You have/)
    expect(summary).toHaveTextContent('You have 1 overdue, 1 due this week and 4 more in progress.')
    expect(within(summary).getByRole('link', { name: '1 overdue' })).toHaveAttribute(
      'href',
      '#mine-overdue',
    )
    const overdue = screen.getByRole('region', { name: /^Overdue/ })
    expect(within(overdue).getByRole('link', { name: /API-1 Fix login/ })).toHaveAttribute(
      'href',
      '/tasks/acme/API-1',
    )
    expect(within(overdue).getByText('3 days late')).toBeInTheDocument()
    expect(within(screen.getByRole('region', { name: /^Due this week/ })).getByText('Tomorrow'))
    expect(screen.getByText('Showing the first 1 of 4.')).toBeInTheDocument()
    expect(screen.getByText('Nothing waiting to be started.')).toBeInTheDocument()
    expect(screen.getByText('3 of 3')).toBeInTheDocument()
    expect(asked[0].get('today')).toBe(localToday())
    expect(asked[0].has('team_id')).toBe(false)
  })

  it('marks due days on the strip, with what is late before today', async () => {
    serve([acme])
    renderApp(['/'])
    const strip = await screen.findByRole('figure', { name: /next two weeks/ })
    expect(within(strip).getByText(/^Today: 0 tasks/)).toBeInTheDocument()
    expect(within(strip).getAllByText(/: 1 task$/)).toHaveLength(2) // late, and tomorrow
  })

  it('says so when nothing is assigned to the user', async () => {
    const empty = dashboard()
    empty.mine = { ...empty.mine, overdue: none, due_soon: none, in_progress: none, wip: [] }
    serve([acme], empty)
    renderApp(['/'])
    expect(await screen.findByText(/Nothing is assigned to you/)).toBeInTheDocument()
  })

  it('narrows to one team, kept in the address', async () => {
    const asked = serve([acme, beta])
    const { router } = renderApp(['/'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: 'Beta' }))

    await waitFor(() => expect(router.state.location.search).toBe('?team=beta'))
    await waitFor(() => expect(asked.at(-1)?.get('team_id')).toBe(beta.id))
    expect(screen.getByRole('button', { name: 'Beta' })).toHaveAttribute('aria-pressed', 'true')
  })

  it('opens a task as a sheet over the dashboard, and closing it keeps the team filter', async () => {
    serve([acme, beta])
    const getByKey: URLSearchParams[] = []
    server.use(
      http.get('/api/tasks.getByKey', ({ request }) => {
        getByKey.push(new URL(request.url).searchParams)
        const t = { id: 'id-API-1', key: 'API-1', title: 'Fix login', description: '' }
        const rest = { status: 'todo', priority: 'high', assignee: null, due_date: null }
        return HttpResponse.json({ ok: true, task: { ...t, ...rest, version: 1, tags: [] } })
      }),
    )
    const { router } = renderApp(['/?team=acme'])
    const u = userEvent.setup()

    const overdue = await screen.findByRole('region', { name: /^Overdue/ })
    const link = within(overdue).getByRole('link', { name: /API-1 Fix login/ })
    expect(link).toHaveAttribute('href', '/tasks/acme/API-1?team=acme')
    await u.click(link)

    const sheet = await screen.findByRole('dialog', { name: 'Fix login' })
    expect(getByKey[0].get('team_id')).toBe(acme.id)
    expect(
      screen.getByRole('heading', { level: 1, name: 'Dashboard', hidden: true }),
    ).toBeInTheDocument()
    await u.click(within(sheet).getByRole('button', { name: 'Close' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/'))
    expect(router.state.location.search).toBe('?team=acme')
  })

  it('opens nothing for a task in a team the user is not in', async () => {
    serve([acme])
    renderApp(['/tasks/zeta/ZZ-1'])
    expect(await screen.findByText(/^You have/)).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('shows owners everyone’s late and pressing tasks, and each member’s load', async () => {
    serve(
      [acme],
      dashboard({
        owned: {
          teams: [{ id: acme.id, name: 'Acme', slug: 'acme' }],
          overdue: list(task('API-7', 'Rotate keys', { due_date: day(-9) })),
          pressing: list(task('API-8', 'Outage', { priority: 'urgent', assignee: null })),
          workload: [
            {
              team: { id: acme.id, name: 'Acme', slug: 'acme' },
              user: { id: 'u1', name: 'Grace Hopper' },
              open: 5,
              in_progress: 1,
              overdue: 2,
              wip_limit: 3,
              is_active: true,
            },
          ],
          unassigned: [],
        },
      }),
    )
    renderApp(['/'])

    expect(await screen.findByRole('heading', { level: 2, name: 'Acme' })).toBeInTheDocument()
    const pressing = screen.getByRole('region', { name: /^Urgent and high priority/ })
    expect(within(pressing).getByText('Unassigned')).toBeInTheDocument()
    const row = screen.getByRole('row', { name: /Grace Hopper/ })
    expect(within(row).getByText('1 of 3')).toBeInTheDocument()
    expect(within(row).getByText('2')).toBeInTheDocument()
  })

  it('lists inactive members with open tasks, then the unassigned tasks, last', async () => {
    const team = { id: acme.id, name: 'Acme', slug: 'acme' }
    const load = { team, in_progress: 0, overdue: 0, wip_limit: 3, is_active: true }
    serve(
      [acme],
      dashboard({
        owned: {
          teams: [team],
          overdue: list(),
          pressing: list(),
          workload: [
            { ...load, user: { id: 'u1', name: 'Grace Hopper' }, open: 2 },
            { ...load, user: { id: 'u2', name: 'Ada Lovelace' }, open: 4, is_active: false },
          ],
          unassigned: [{ team, open: 6, in_progress: 1, overdue: 3 }],
        },
      }),
    )
    renderApp(['/'])

    const workload = await screen.findByRole('region', { name: 'Workload' })
    const rows = within(workload).getAllByRole('row').slice(1)
    expect(rows.map((r) => within(r).getAllByRole('cell')[0].textContent)).toEqual([
      'Grace Hopper',
      'Ada LovelaceInactive',
      'Unassigned',
    ])
    expect(within(rows[0]).getByText('0 of 3')).toBeInTheDocument()
    expect(within(rows[1]).queryByText(/of 3/)).not.toBeInTheDocument()
    expect(rows[2]).toHaveTextContent(/Unassigned\s*1\s*6\s*3/)
  })

  it('has no Unassigned row when every open task has someone', async () => {
    const team = { id: acme.id, name: 'Acme', slug: 'acme' }
    serve(
      [acme],
      dashboard({
        owned: {
          teams: [team],
          overdue: list(),
          pressing: list(),
          workload: [
            {
              team,
              user: { id: 'u1', name: 'Grace Hopper' },
              open: 1,
              in_progress: 0,
              overdue: 0,
              wip_limit: null,
              is_active: true,
            },
          ],
          unassigned: [],
        },
      }),
    )
    renderApp(['/'])

    const workload = await screen.findByRole('region', { name: 'Workload' })
    expect(within(workload).queryByText('Unassigned')).not.toBeInTheDocument()
  })

  it('has no owner sections for someone who owns no team', async () => {
    serve([beta])
    renderApp(['/'])
    await screen.findByText(/^You have/)
    expect(screen.queryByRole('heading', { name: 'Workload' })).not.toBeInTheDocument()
  })
})
