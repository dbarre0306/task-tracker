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

/** Answers comments.add and comments.list as the server would, keeping each body it was sent. */
function acceptComments() {
  const sent: { task_id: string; body: string }[] = []
  const stored = () =>
    sent.map((c, n) => ({
      id: `00000000-0000-4000-8000-00000000030${n}`,
      task_id: c.task_id,
      author: { id: ada.user_id, name: ada.full_name },
      body: c.body,
      created_at: '2026-12-11T09:30:00Z',
    }))
  server.use(
    http.post('/api/comments.add', async ({ request }) => {
      sent.push((await request.json()) as { task_id: string; body: string })
      const { author, ...comment } = stored().at(-1)!
      return HttpResponse.json({ ok: true, comment: { ...comment, author_id: author.id } })
    }),
    http.get('/api/comments.list', () =>
      HttpResponse.json({ ok: true, comments: stored(), has_more: false }),
    ),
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
  it('sends the comment for the task, empties the box and shows it in the thread', async () => {
    const sent = acceptComments()
    const { u, sheet, box } = await openComposer()
    expect(await sheet.findByText('No comments yet.')).toBeInTheDocument()

    await u.type(box, '  Looks good  ')
    await u.click(sheet.getByRole('button', { name: 'Comment' }))

    const thread = await sheet.findByRole('list', { name: 'Comments' })
    expect(await within(thread).findByText('Looks good')).toBeInTheDocument()
    expect(box).toHaveValue('')
    expect(sent).toEqual([{ task_id: task7.id, body: 'Looks good' }])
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
