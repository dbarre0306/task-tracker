import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import type { WebhookListItemOut, WebhooksRegisterRequest } from '@/api/generated'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const teamId = '00000000-0000-4000-8000-000000000010'
const URL_A = 'https://hooks.example.com/tracker'
const SECRET = 'xKq3-very-secret-value-0123456789abcdefghijk'

const teamsAs = (role: string) =>
  http.get('/api/teams.list', () =>
    HttpResponse.json({
      ok: true,
      teams: [{ id: teamId, name: 'Acme', slug: 'acme', role }],
      response_metadata: {},
    }),
  )

let nextId = 0
const hook = (overrides: Partial<WebhookListItemOut> = {}): WebhookListItemOut => ({
  id: `00000000-0000-4000-8000-${String(++nextId).padStart(12, '0')}`,
  url: URL_A,
  events: ['task.created'],
  is_active: true,
  disabled_at: null,
  disabled_reason: null,
  consecutive_failures: 0,
  created_at: '2026-12-12T09:00:00Z',
  ...overrides,
})

/** Answers webhooks.list with `hooks` (mutable, so a refetch can see changes). */
function webhooksList(hooks: WebhookListItemOut[]) {
  const requests: URLSearchParams[] = []
  server.use(
    http.get('/api/webhooks.list', ({ request }) => {
      requests.push(new URL(request.url).searchParams)
      return HttpResponse.json({ ok: true, webhooks: hooks, has_more: false })
    }),
  )
  return requests
}

const rejection = (path: string, status: number, error: string, message = 'x') =>
  http.post(path, () => HttpResponse.json({ ok: false, error, message, details: null }, { status }))

async function openRegister() {
  const u = userEvent.setup()
  await u.click(await screen.findByRole('button', { name: 'Register webhook' }))
  const dialog = await screen.findByRole('dialog', { name: 'Register webhook' })
  return { u, dialog }
}

describe('WebhooksPage', () => {
  it('lists each webhook with its URL, event names and status', async () => {
    server.use(teamsAs('owner'))
    const requests = webhooksList([
      hook({ events: ['task.created', 'comment.created'] }),
      hook({
        url: 'https://other.example.com/in',
        is_active: false,
        disabled_at: '2026-12-12T10:00:00Z',
        disabled_reason: '3 deliveries in a row failed',
      }),
    ])
    renderApp(['/teams/acme/webhooks'])

    const rows = await screen.findAllByRole('row')
    expect(rows).toHaveLength(3)
    expect(within(rows[1]).getByText(URL_A)).toBeInTheDocument()
    expect(within(rows[1]).getByText('Task created')).toBeInTheDocument()
    expect(within(rows[1]).getByText('Comment added')).toBeInTheDocument()
    expect(within(rows[1]).getByText('Active')).toBeInTheDocument()
    expect(within(rows[2]).getByText('Disabled')).toBeInTheDocument()
    expect(within(rows[2]).getByText('3 deliveries in a row failed')).toBeInTheDocument()
    expect(Object.fromEntries(requests.at(-1)!)).toEqual({ team_id: teamId, limit: '50' })
  })

  it('says when there are no webhooks yet', async () => {
    server.use(teamsAs('owner'))
    webhooksList([])
    renderApp(['/teams/acme/webhooks'])

    expect(await screen.findByText('No webhooks yet.')).toBeInTheDocument()
  })

  it.each(['contributor', 'viewer'])('tells a %s the page is for owners', async (role) => {
    server.use(teamsAs(role))
    const requests = webhooksList([hook()])
    renderApp(['/teams/acme/webhooks'])

    expect(
      await screen.findByRole('heading', { name: 'Webhooks not available' }),
    ).toBeInTheDocument()
    expect(requests).toHaveLength(0)
  })

  it('links owners to the page from the sidebar', async () => {
    server.use(teamsAs('owner'))
    webhooksList([])
    renderApp(['/teams/acme/tags'])

    const link = await screen.findByRole('link', { name: 'Webhooks' })
    expect(link).toHaveAttribute('href', '/teams/acme/webhooks')
  })

  it.each(['contributor', 'viewer'])('hides the sidebar link from a %s', async (role) => {
    server.use(teamsAs(role))
    renderApp(['/teams/acme/tags'])

    await screen.findByRole('link', { name: 'Tags' })
    expect(screen.queryByRole('link', { name: 'Webhooks' })).not.toBeInTheDocument()
  })

  it('register: needs a URL and at least one event', async () => {
    server.use(teamsAs('owner'))
    webhooksList([])
    let calls = 0
    server.use(http.post('/api/webhooks.register', () => void calls++))
    renderApp(['/teams/acme/webhooks'])
    const { u, dialog } = await openRegister()

    await u.click(within(dialog).getByRole('button', { name: 'Register' }))

    expect(await within(dialog).findByText('URL is required')).toBeInTheDocument()
    expect(within(dialog).getByText('Choose at least one event')).toBeInTheDocument()
    expect(calls).toBe(0)
  })

  it('register: Cancel closes without calling the API', async () => {
    server.use(teamsAs('owner'))
    webhooksList([])
    let calls = 0
    server.use(http.post('/api/webhooks.register', () => void calls++))
    renderApp(['/teams/acme/webhooks'])
    const { u, dialog } = await openRegister()

    await u.type(within(dialog).getByLabelText('URL'), URL_A)
    await u.click(within(dialog).getByRole('button', { name: 'Cancel' }))

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(calls).toBe(0)
  })

  it('register: sends the URL and events, then shows the secret once', async () => {
    server.use(teamsAs('owner'))
    const hooks: WebhookListItemOut[] = []
    webhooksList(hooks)
    let sent: WebhooksRegisterRequest | undefined
    server.use(
      http.post('/api/webhooks.register', async ({ request }) => {
        sent = (await request.json()) as WebhooksRegisterRequest
        const created = hook({ url: sent.url, events: sent.events })
        hooks.push(created)
        return HttpResponse.json({
          ok: true,
          webhook: { ...created, team_id: teamId },
          secret: SECRET,
        })
      }),
    )
    renderApp(['/teams/acme/webhooks'])
    const { u, dialog } = await openRegister()

    await u.type(within(dialog).getByLabelText('URL'), `  ${URL_A}  `)
    await u.click(within(dialog).getByRole('checkbox', { name: 'Task created' }))
    await u.click(within(dialog).getByRole('checkbox', { name: 'Task deleted' }))
    await u.click(within(dialog).getByRole('button', { name: 'Register' }))

    const secretDialog = await screen.findByRole('dialog', { name: 'Webhook signing secret' })
    expect(sent).toEqual({ team_id: teamId, url: URL_A, events: ['task.created', 'task.deleted'] })
    expect(within(secretDialog).getByText(SECRET)).toBeInTheDocument()
    expect(within(secretDialog).getByText(/You won’t see this secret again/)).toBeInTheDocument()

    await u.click(within(secretDialog).getByRole('button', { name: 'Copy secret' }))
    expect(await navigator.clipboard.readText()).toBe(SECRET)

    await u.click(within(secretDialog).getByRole('button', { name: 'Done' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(screen.queryByText(SECRET)).not.toBeInTheDocument()
    expect(await screen.findByText(URL_A)).toBeInTheDocument()
  })

  it('register: shows the server’s reason for a URL it refuses', async () => {
    server.use(teamsAs('owner'))
    webhooksList([])
    server.use(
      rejection(
        '/api/webhooks.register',
        409,
        'invalid_webhook_url',
        'URL must not point to a private or reserved address.',
      ),
    )
    renderApp(['/teams/acme/webhooks'])
    const { u, dialog } = await openRegister()

    await u.type(within(dialog).getByLabelText('URL'), 'https://10.0.0.1/hook')
    await u.click(within(dialog).getByRole('checkbox', { name: 'Task created' }))
    await u.click(within(dialog).getByRole('button', { name: 'Register' }))

    expect(
      await within(dialog).findByText('URL must not point to a private or reserved address.'),
    ).toBeInTheDocument()
    expect(screen.queryByRole('dialog', { name: 'Webhook signing secret' })).toBeNull()
  })

  it('delete: confirms with the URL, then calls webhooks.delete', async () => {
    server.use(teamsAs('owner'))
    const target = hook()
    const hooks = [target]
    webhooksList(hooks)
    let sent: unknown
    server.use(
      http.post('/api/webhooks.delete', async ({ request }) => {
        sent = await request.json()
        hooks.splice(0)
        return HttpResponse.json({ ok: true })
      }),
    )
    renderApp(['/teams/acme/webhooks'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: `Delete ${URL_A}` }))
    const dialog = await screen.findByRole('dialog', { name: 'Delete webhook?' })
    expect(within(dialog).getByText(URL_A)).toBeInTheDocument()
    await u.click(within(dialog).getByRole('button', { name: 'Delete' }))

    await waitFor(() => expect(sent).toEqual({ webhook_id: target.id }))
    expect(await screen.findByText('No webhooks yet.')).toBeInTheDocument()
  })

  it('delete: Cancel sends nothing', async () => {
    server.use(teamsAs('owner'))
    webhooksList([hook()])
    let calls = 0
    server.use(http.post('/api/webhooks.delete', () => void calls++))
    renderApp(['/teams/acme/webhooks'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: `Delete ${URL_A}` }))
    const dialog = await screen.findByRole('dialog', { name: 'Delete webhook?' })
    await u.click(within(dialog).getByRole('button', { name: 'Cancel' }))

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(calls).toBe(0)
  })

  it('delete: says so when the webhook is already gone', async () => {
    server.use(teamsAs('owner'))
    webhooksList([hook()])
    server.use(rejection('/api/webhooks.delete', 404, 'not_found'))
    renderApp(['/teams/acme/webhooks'])
    const u = userEvent.setup()

    await u.click(await screen.findByRole('button', { name: `Delete ${URL_A}` }))
    const dialog = await screen.findByRole('dialog', { name: 'Delete webhook?' })
    await u.click(within(dialog).getByRole('button', { name: 'Delete' }))

    expect(await within(dialog).findByText('This webhook no longer exists.')).toBeInTheDocument()
  })
})
