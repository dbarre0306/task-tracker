import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import type { AuditEntryOut } from '@/api/generated'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const teamId = '00000000-0000-4000-8000-000000000010'
const ada = { user_id: '00000000-0000-4000-8000-0000000000a1', full_name: 'Ada Lovelace' }
const grace = { user_id: '00000000-0000-4000-8000-0000000000a2', full_name: 'Grace Hopper' }

const teamsAs = (role: string) =>
  http.get('/api/teams.list', () =>
    HttpResponse.json({
      ok: true,
      teams: [{ id: teamId, name: 'Acme', slug: 'acme', role }],
      response_metadata: {},
    }),
  )

const members = http.get('/api/teams.listMembers', () =>
  HttpResponse.json({
    ok: true,
    members: [ada, grace].map((m) => ({ ...m, email: 'x@y.z', role: 'owner', wip_limit: null })),
  }),
)

let nextId = 0
const entry = (overrides: Partial<AuditEntryOut> = {}): AuditEntryOut => ({
  id: `00000000-0000-4000-8000-${String(++nextId).padStart(12, '0')}`,
  action: 'task.updated',
  entity_type: 'task',
  entity_id: '00000000-0000-4000-8000-0000000000f1',
  actor: { id: ada.user_id, full_name: ada.full_name },
  changes: { key: 'API-1', before: { title: 'Fix login' }, after: { title: 'Fix the login page' } },
  created_at: '2026-12-13T09:00:00Z',
  ...overrides,
})

/** Answers audit.list with `pages`, keyed by the cursor asked for (`''` for the first). */
function auditList(pages: Record<string, { entries: AuditEntryOut[]; next?: string }>) {
  const requests: URLSearchParams[] = []
  server.use(
    http.get('/api/audit.list', ({ request }) => {
      const params = new URL(request.url).searchParams
      requests.push(params)
      const page = pages[params.get('cursor') ?? ''] ?? { entries: [] }
      return HttpResponse.json({
        ok: true,
        entries: page.entries,
        response_metadata: { next_cursor: page.next ?? '' },
      })
    }),
  )
  return requests
}

describe('AuditLogPage', () => {
  it('shows a title edit with who made it, and its old and new title when expanded', async () => {
    server.use(teamsAs('owner'), members)
    const requests = auditList({ '': { entries: [entry()] } })
    renderApp(['/teams/acme/audit-log'])

    const row = within(await screen.findByRole('row', { name: /Edited a task/ }))
    expect(row.getByText('Ada Lovelace')).toBeInTheDocument()
    expect(row.getByText('API-1')).toBeInTheDocument()
    expect(Object.fromEntries(requests[0])).toEqual({ team_id: teamId, limit: '25', cursor: '' })

    const u = userEvent.setup()
    await u.click(row.getByRole('button', { name: 'Show changes: Edited a task API-1' }))

    const changes = within(screen.getByRole('table', { name: 'Changes' }))
    const title = within(changes.getByRole('row', { name: /Title/ }))
    expect(title.getByText('Fix login')).toBeInTheDocument()
    expect(title.getByText('Fix the login page')).toBeInTheDocument()
  })

  it('names members and people in changes from the member list', async () => {
    server.use(teamsAs('owner'), members)
    auditList({
      '': {
        entries: [
          entry({
            action: 'team.member_role_changed',
            entity_type: 'membership',
            changes: {
              user_id: grace.user_id,
              before: { role: 'viewer' },
              after: { role: 'owner' },
            },
          }),
          entry({
            action: 'team.member_removed',
            entity_type: 'membership',
            changes: { user_id: 'gone', before: { role: 'viewer' } },
          }),
          entry({
            changes: {
              key: 'API-2',
              before: { assignee_id: null },
              after: { assignee_id: grace.user_id },
            },
          }),
        ],
      },
    })
    renderApp(['/teams/acme/audit-log'])

    expect(
      await screen.findByRole('row', { name: /Changed a member's role Grace Hopper/ }),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('row', { name: /Removed a member A former member/ }),
    ).toBeInTheDocument()

    const u = userEvent.setup()
    await u.click(screen.getByRole('button', { name: 'Show changes: Edited a task API-2' }))
    const assignee = within(screen.getByRole('row', { name: /Assignee/ }))
    expect(assignee.getByText('Grace Hopper')).toBeInTheDocument()
  })

  it('loads more entries below the ones already shown', async () => {
    server.use(teamsAs('owner'), members)
    const requests = auditList({
      '': { entries: [entry({ changes: { key: 'API-1' } })], next: 'c2' },
      c2: { entries: [entry({ changes: { key: 'API-2' } })] },
    })
    renderApp(['/teams/acme/audit-log'])

    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: 'Load more' }))

    expect(await screen.findByText('API-2')).toBeInTheDocument()
    expect(screen.getByText('API-1')).toBeInTheDocument()
    expect(requests.at(-1)!.get('cursor')).toBe('c2')
    expect(screen.queryByRole('button', { name: 'Load more' })).not.toBeInTheDocument()
  })

  it('filters by kind and person, starting again from the first page', async () => {
    server.use(teamsAs('owner'), members)
    const requests = auditList({ '': { entries: [entry()], next: 'c2' }, c2: { entries: [] } })
    renderApp(['/teams/acme/audit-log'])
    const u = userEvent.setup()
    await u.click(await screen.findByRole('button', { name: 'Load more' }))
    await waitFor(() => expect(requests.at(-1)!.get('cursor')).toBe('c2'))

    await u.selectOptions(screen.getByRole('combobox', { name: 'Filter by kind' }), 'Tags')
    await u.selectOptions(
      screen.getByRole('combobox', { name: 'Filter by person' }),
      'Grace Hopper',
    )

    await waitFor(() =>
      expect(Object.fromEntries(requests.at(-1)!)).toEqual({
        team_id: teamId,
        limit: '25',
        cursor: '',
        entity_type: 'tag',
        actor_id: grace.user_id,
      }),
    )
    await u.click(screen.getByRole('button', { name: 'Clear filters' }))
    await waitFor(() => expect(requests.at(-1)!.get('entity_type')).toBeNull())
  })

  it('says when nothing matches', async () => {
    server.use(teamsAs('owner'), members)
    auditList({})
    renderApp(['/teams/acme/audit-log?type=webhook'])

    expect(await screen.findByText('Nothing recorded yet for these filters.')).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: 'Filter by kind' })).toHaveValue('webhook')
  })

  it('is not available to a non-owner', async () => {
    server.use(teamsAs('contributor'))
    renderApp(['/teams/acme/audit-log'])

    expect(
      await screen.findByRole('heading', { name: 'Audit log not available' }),
    ).toBeInTheDocument()
  })
})
