import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const acme = { id: '00000000-0000-4000-8000-000000000010', name: 'Acme', slug: 'acme' }
const api = { id: '00000000-0000-4000-8000-000000000101', key: 'API', name: 'Public API' }
const ada = {
  user_id: '00000000-0000-4000-8000-000000000001',
  email: 'a@b.co',
  full_name: 'Ada Lovelace',
  role: 'owner',
}
const task7 = {
  id: '00000000-0000-4000-8000-000000000207',
  project_id: api.id,
  number: 7,
  key: 'API-7',
  title: 'Fix login',
  description: '',
  status: 'todo',
  priority: 'medium',
  reporter_id: ada.user_id,
  assignee: null,
  due_date: null,
  version: 1,
  tags: [],
}

/** The org (with the user in `role`), the project, an empty list and the task behind the sheet. */
const backend = (role = 'owner') => [
  http.get('/api/orgs.list', () =>
    HttpResponse.json({ ok: true, orgs: [{ ...acme, role }], response_metadata: {} }),
  ),
  http.get('/api/projects.get', () =>
    HttpResponse.json({ ok: true, project: { ...api, org_id: acme.id } }),
  ),
  http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members: [ada] })),
  http.get('/api/tasks.list', () => HttpResponse.json({ ok: true, tasks: [], has_more: false })),
  http.get('/api/tasks.getByKey', () => HttpResponse.json({ ok: true, task: task7 })),
]

/** Answers comments.add as the server would, keeping each request body it was sent. */
function acceptComments() {
  const sent: unknown[] = []
  server.use(
    http.post('/api/comments.add', async ({ request }) => {
      const body = (await request.json()) as { task_id: string; body: string }
      sent.push(body)
      return HttpResponse.json({
        ok: true,
        comment: {
          id: '00000000-0000-4000-8000-000000000301',
          author_id: ada.user_id,
          created_at: '2026-12-11T09:30:00Z',
          ...body,
        },
      })
    }),
  )
  return sent
}

async function openComposer(role = 'owner') {
  server.use(...backend(role))
  const u = userEvent.setup()
  renderApp(['/orgs/acme/projects/API/tasks/API-7'])
  const sheet = within(await screen.findByRole('dialog'))
  const box = await sheet.findByRole('textbox', { name: 'Add a comment' })
  return { u, sheet, box }
}

describe('commenting on a task in its sheet', () => {
  it('sends the comment for the task and empties the box, showing nothing more', async () => {
    const sent = acceptComments()
    const { u, sheet, box } = await openComposer()

    await u.type(box, '  Looks good  ')
    await u.click(sheet.getByRole('button', { name: 'Comment' }))

    await waitFor(() => expect(box).toHaveValue(''))
    expect(sent).toEqual([{ task_id: task7.id, body: 'Looks good' }])
    expect(sheet.queryByText('Looks good')).not.toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('lets a viewer comment too', async () => {
    const sent = acceptComments()
    const { u, sheet, box } = await openComposer('viewer')

    expect(sheet.queryByRole('button', { name: /^edit$/i })).not.toBeInTheDocument()
    await u.type(box, 'A question')
    await u.click(sheet.getByRole('button', { name: 'Comment' }))

    await waitFor(() => expect(sent).toHaveLength(1))
  })

  it('sends on Ctrl+Enter', async () => {
    const sent = acceptComments()
    const { u, box } = await openComposer()

    await u.type(box, 'Quick note{Control>}{Enter}{/Control}')

    await waitFor(() => expect(sent).toEqual([{ task_id: task7.id, body: 'Quick note' }]))
  })

  it('refuses a blank comment without asking the server', async () => {
    const sent = acceptComments()
    const { u, sheet, box } = await openComposer()

    await u.type(box, '   ')
    await u.click(sheet.getByRole('button', { name: 'Comment' }))

    expect(await sheet.findByText('Write something first')).toBeInTheDocument()
    expect(box).toHaveAttribute('aria-invalid', 'true')
    expect(sent).toEqual([])
  })

  it('keeps the text and says why when the task is gone', async () => {
    server.use(
      http.post('/api/comments.add', () =>
        HttpResponse.json(
          { ok: false, error: 'not_found', message: 'Organization not found.' },
          { status: 404 },
        ),
      ),
    )
    const { u, sheet, box } = await openComposer()

    await u.type(box, 'Too late')
    await u.click(sheet.getByRole('button', { name: 'Comment' }))

    expect(await sheet.findByText('This task no longer exists.')).toBeInTheDocument()
    expect(box).toHaveValue('Too late')
  })
})
