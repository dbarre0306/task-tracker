import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const acme = { id: '00000000-0000-4000-8000-000000000010', name: 'Acme', slug: 'acme' }
const api = { id: '00000000-0000-4000-8000-000000000101', key: 'API', name: 'Public API' }
const ada = { id: '00000000-0000-4000-8000-000000000001', name: 'Ada Lovelace' }
const bob = { id: '00000000-0000-4000-8000-000000000002', name: 'Bob' }
const task7 = {
  id: '00000000-0000-4000-8000-000000000207',
  project_id: api.id,
  number: 7,
  key: 'API-7',
  title: 'Fix login',
  description: '',
  status: 'todo',
  priority: 'medium',
  reporter_id: ada.id,
  assignee: null,
  due_date: null,
  version: 1,
  tags: [],
}

const comment = (n: number, author = ada) => ({
  id: `00000000-0000-4000-8000-0000000003${String(n).padStart(2, '0')}`,
  task_id: task7.id,
  author,
  body: `Comment ${n}`,
  created_at: `2026-12-11T09:${String(n).padStart(2, '0')}:00Z`,
})

/**
 * A sheet whose task has `total` comments, alternately Ada's (the signed-in user) and Bob's,
 * seen as `role`; comments.list and comments.delete answer like the server would.
 */
function backend(total: number, role = 'viewer') {
  const limits: number[] = []
  const deleted: string[] = []
  let all = Array.from({ length: total }, (_, n) => comment(n, n % 2 ? bob : ada))
  server.use(
    http.get('/api/orgs.list', () =>
      HttpResponse.json({ ok: true, orgs: [{ ...acme, role }], response_metadata: {} }),
    ),
    http.get('/api/projects.get', () =>
      HttpResponse.json({ ok: true, project: { ...api, org_id: acme.id } }),
    ),
    http.get('/api/orgs.listMembers', () => HttpResponse.json({ ok: true, members: [] })),
    http.get('/api/tasks.list', () => HttpResponse.json({ ok: true, tasks: [], has_more: false })),
    http.get('/api/tasks.getByKey', () => HttpResponse.json({ ok: true, task: task7 })),
    http.get('/api/comments.list', ({ request }) => {
      const limit = Number(new URL(request.url).searchParams.get('limit'))
      limits.push(limit)
      return HttpResponse.json({
        ok: true,
        comments: all.slice(-limit),
        has_more: all.length > limit,
      })
    }),
    http.post('/api/comments.delete', async ({ request }) => {
      const { comment_id } = (await request.json()) as { comment_id: string }
      deleted.push(comment_id)
      all = all.filter((c) => c.id !== comment_id)
      return HttpResponse.json({ ok: true })
    }),
  )
  return { limits, deleted }
}

async function openThread() {
  renderApp(['/orgs/acme/projects/API/tasks/API-7'])
  return within(await screen.findByRole('dialog'))
}

describe("a task's comments in its sheet", () => {
  it('shows each comment oldest first, with its author and when it was written', async () => {
    backend(2)
    const sheet = await openThread()

    const thread = await sheet.findByRole('list', { name: 'Comments' })
    const items = within(thread).getAllByRole('listitem')
    expect(items.map((i) => within(i).getByText(/^Comment/).textContent)).toEqual([
      'Comment 0',
      'Comment 1',
    ])
    expect(items[0]).toHaveTextContent('Ada Lovelace')
    expect(within(items[0]).getByText('AL')).toHaveAttribute('aria-hidden')
    expect(items[1]).toHaveTextContent('Bob')
    expect(within(items[0]).getByText(/./, { selector: 'time' })).toHaveAttribute(
      'datetime',
      '2026-12-11T09:00:00Z',
    )
    expect(sheet.queryByRole('button', { name: /earlier/i })).not.toBeInTheDocument()
  })

  it('says when there are none', async () => {
    backend(0)
    const sheet = await openThread()

    expect(await sheet.findByText('No comments yet.')).toBeInTheDocument()
  })

  it('opens on the latest 20 and shows earlier ones on request', async () => {
    const { limits } = backend(25)
    const u = userEvent.setup()
    const sheet = await openThread()

    const thread = await sheet.findByRole('list', { name: 'Comments' })
    expect(within(thread).getAllByRole('listitem')).toHaveLength(20)
    expect(within(thread).getAllByRole('listitem')[0]).toHaveTextContent('Comment 5')

    await u.click(sheet.getByRole('button', { name: 'Show earlier comments' }))

    expect(await within(thread).findByText('Comment 0')).toBeInTheDocument()
    expect(within(thread).getAllByRole('listitem')).toHaveLength(25)
    expect(sheet.queryByRole('button', { name: /earlier/i })).not.toBeInTheDocument()
    expect(limits).toEqual([20, 40])
  })

  it('says so when the comments cannot be loaded', async () => {
    backend(0)
    server.use(
      http.get('/api/comments.list', () =>
        HttpResponse.json({ ok: false, error: 'internal_error', message: 'x' }, { status: 500 }),
      ),
    )
    const sheet = await openThread()

    expect(await sheet.findByText('Could not load the comments')).toBeInTheDocument()
  })
})

describe('deleting a comment', () => {
  const DELETE = { name: /^delete comment by/i }

  it("offers to delete only your own comments, unless you're an owner", async () => {
    backend(2, 'contributor')
    const sheet = await openThread()
    await sheet.findByRole('list', { name: 'Comments' })

    expect(sheet.queryAllByRole('button', DELETE).map((b) => b.getAttribute('aria-label'))).toEqual(
      ['Delete comment by Ada Lovelace'],
    )
  })

  it('offers an owner every comment', async () => {
    backend(2, 'owner')
    const sheet = await openThread()
    await sheet.findByRole('list', { name: 'Comments' })

    expect(sheet.queryAllByRole('button', DELETE)).toHaveLength(2)
  })

  it('asks first, quoting the comment, then takes it out of the thread', async () => {
    const { deleted } = backend(2, 'viewer')
    const u = userEvent.setup()
    const sheet = await openThread()

    await u.click(await sheet.findByRole('button', { name: 'Delete comment by Ada Lovelace' }))
    const dialog = within(await screen.findByRole('dialog', { name: 'Delete this comment?' }))
    expect(dialog.getByText('Comment 0')).toBeInTheDocument()
    await u.click(dialog.getByRole('button', { name: 'Delete' }))

    await waitFor(() =>
      expect(
        screen.queryByRole('dialog', { name: 'Delete this comment?' }),
      ).not.toBeInTheDocument(),
    )
    expect(deleted).toEqual([comment(0).id])
    const thread = await sheet.findByRole('list', { name: 'Comments' })
    await waitFor(() => expect(within(thread).queryByText('Comment 0')).not.toBeInTheDocument())
    expect(within(thread).getByText('Comment 1')).toBeInTheDocument()
  })

  it('Cancel closes the dialog without deleting', async () => {
    const { deleted } = backend(1, 'viewer')
    const u = userEvent.setup()
    const sheet = await openThread()

    await u.click(await sheet.findByRole('button', { name: 'Delete comment by Ada Lovelace' }))
    const dialog = within(await screen.findByRole('dialog', { name: 'Delete this comment?' }))
    await u.click(dialog.getByRole('button', { name: 'Cancel' }))

    await waitFor(() =>
      expect(
        screen.queryByRole('dialog', { name: 'Delete this comment?' }),
      ).not.toBeInTheDocument(),
    )
    expect(deleted).toEqual([])
    expect(sheet.getByText('Comment 0')).toBeInTheDocument()
  })

  it('says why when the server refuses, and keeps the dialog open', async () => {
    backend(1, 'viewer')
    server.use(
      http.post('/api/comments.delete', () =>
        HttpResponse.json(
          { ok: false, error: 'not_found', message: 'Organization not found.' },
          { status: 404 },
        ),
      ),
    )
    const u = userEvent.setup()
    const sheet = await openThread()

    await u.click(await sheet.findByRole('button', { name: 'Delete comment by Ada Lovelace' }))
    const dialog = within(await screen.findByRole('dialog', { name: 'Delete this comment?' }))
    await u.click(dialog.getByRole('button', { name: 'Delete' }))

    expect(await dialog.findByText('This comment no longer exists.')).toBeInTheDocument()
  })
})
