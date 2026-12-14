import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { DeliveryOut, WebhookListItemOut } from '@/api/generated'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const teamId = '00000000-0000-4000-8000-000000000010'
const hookId = '00000000-0000-4000-8000-000000000020'
const URL_A = 'https://hooks.example.com/tracker'
const REASON = '3 deliveries in a row failed'

const webhook = (overrides: Partial<WebhookListItemOut> = {}): WebhookListItemOut => ({
  id: hookId,
  url: URL_A,
  events: ['task.created'],
  is_active: true,
  disabled_at: null,
  disabled_reason: null,
  consecutive_failures: 0,
  created_at: '2026-12-12T09:00:00Z',
  ...overrides,
})

let nextId = 0
const delivery = (overrides: Partial<DeliveryOut> = {}): DeliveryOut => ({
  id: `00000000-0000-4000-8000-${String(++nextId).padStart(12, '0')}`,
  event: 'task.created',
  status: 'succeeded',
  attempts: 1,
  next_attempt_at: '2026-12-12T09:00:00Z',
  last_error: null,
  created_at: '2026-12-12T09:00:00Z',
  updated_at: '2026-12-12T09:00:01Z',
  ...overrides,
})

/** Serves the team, its webhooks (mutable) and the webhook's deliveries; records the requests. */
function serve(hooks: WebhookListItemOut[], deliveries: DeliveryOut[], nextCursor = '') {
  const requests: URLSearchParams[] = []
  server.use(
    http.get('/api/teams.list', () =>
      HttpResponse.json({
        ok: true,
        teams: [{ id: teamId, name: 'Acme', slug: 'acme', role: 'owner' }],
        response_metadata: {},
      }),
    ),
    http.get('/api/webhooks.list', () =>
      HttpResponse.json({ ok: true, webhooks: hooks, has_more: false }),
    ),
    http.get('/api/webhooks.deliveries', ({ request }) => {
      requests.push(new URL(request.url).searchParams)
      return HttpResponse.json({
        ok: true,
        deliveries,
        response_metadata: { next_cursor: nextCursor },
      })
    }),
  )
  return requests
}

const path = `/teams/acme/webhooks/${hookId}`

afterEach(() => {
  vi.useRealTimers()
})

describe('DeliveryLogSheet', () => {
  it('opens at /teams/acme/webhooks/:id beside the list and lists deliveries newest first', async () => {
    const requests = serve(
      [webhook()],
      [
        delivery({ event: 'comment.created', created_at: '2026-12-12T10:00:00Z' }),
        delivery({ event: 'task.created', created_at: '2026-12-12T09:00:00Z' }),
      ],
    )
    renderApp([path])

    const sheet = await screen.findByRole('dialog', { name: URL_A })
    const rows = await within(sheet).findAllByRole('row')
    expect(within(rows[1]).getByText('Comment added')).toBeInTheDocument()
    expect(within(rows[2]).getByText('Task created')).toBeInTheDocument()
    expect(Object.fromEntries(requests[0])).toEqual({ webhook_id: hookId, limit: '20' })
    // The list stays behind the sheet.
    expect(screen.getByRole('heading', { name: 'Webhooks', hidden: true })).toBeInTheDocument()
  })

  it("opens from the row's Deliveries link", async () => {
    serve([webhook()], [delivery()])
    renderApp(['/teams/acme/webhooks'])

    await userEvent.click(await screen.findByRole('link', { name: `Deliveries for ${URL_A}` }))

    expect(await screen.findByRole('dialog', { name: URL_A })).toBeInTheDocument()
  })

  it('shows attempts and last error; next attempt only for pending rows', async () => {
    serve(
      [webhook()],
      [
        delivery({
          status: 'pending',
          attempts: 1,
          last_error: 'HTTP 500',
          next_attempt_at: '2026-12-12T09:00:30Z',
        }),
        delivery({ status: 'failed', attempts: 3, last_error: 'timeout after 10s' }),
      ],
    )
    renderApp([path])

    const sheet = await screen.findByRole('dialog', { name: URL_A })
    const rows = await within(sheet).findAllByRole('row')
    const pending = within(rows[1])
    expect(pending.getByText('Pending')).toBeInTheDocument()
    expect(pending.getByText('HTTP 500')).toBeInTheDocument()
    expect(pending.getByRole('cell', { name: '1' })).toBeInTheDocument()
    expect(pending.getByLabelText('Next attempt')).toBeInTheDocument()
    const failed = within(rows[2])
    expect(failed.getByText('Failed')).toBeInTheDocument()
    expect(failed.getByText('timeout after 10s')).toBeInTheDocument()
    expect(failed.getByRole('cell', { name: '3' })).toBeInTheDocument()
    expect(failed.queryByLabelText('Next attempt')).not.toBeInTheDocument()
  })

  it('polls every 5s while open', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const requests = serve([webhook()], [delivery()])
    renderApp([path])
    await screen.findByRole('dialog', { name: URL_A })
    await waitFor(() => expect(requests).toHaveLength(1))

    await act(() => vi.advanceTimersByTimeAsync(5000))

    await waitFor(() => expect(requests).toHaveLength(2))
  })

  it('Load more asks for 20 more', async () => {
    const requests = serve([webhook()], [delivery()], 'more')
    renderApp([path])

    const sheet = await screen.findByRole('dialog', { name: URL_A })
    await userEvent.click(await within(sheet).findByRole('button', { name: 'Load more' }))

    await waitFor(() => expect(requests.at(-1)!.get('limit')).toBe('40'))
  })

  it('has no Load more on the last page', async () => {
    serve([webhook()], [delivery()], '')
    renderApp([path])

    const sheet = await screen.findByRole('dialog', { name: URL_A })
    await within(sheet).findAllByRole('row')
    expect(within(sheet).queryByRole('button', { name: 'Load more' })).not.toBeInTheDocument()
  })

  it('a disabled webhook shows its reason and Enable calls webhooks.enable', async () => {
    const hooks = [
      webhook({ is_active: false, disabled_at: '2026-12-12T10:00:00Z', disabled_reason: REASON }),
    ]
    serve(hooks, [delivery({ status: 'failed', attempts: 3 })])
    const enabled: unknown[] = []
    server.use(
      http.post('/api/webhooks.enable', async ({ request }) => {
        enabled.push(await request.json())
        hooks[0] = webhook()
        return HttpResponse.json({ ok: true })
      }),
    )
    renderApp([path])

    const sheet = await screen.findByRole('dialog', { name: URL_A })
    expect(await within(sheet).findByText(new RegExp(`Disabled: ${REASON} on`))).toBeInTheDocument()
    await userEvent.click(within(sheet).getByRole('button', { name: 'Enable' }))

    await waitFor(() => expect(enabled).toEqual([{ webhook_id: hookId }]))
    await waitFor(() =>
      expect(within(sheet).queryByText(new RegExp(`Disabled: ${REASON}`))).not.toBeInTheDocument(),
    )
  })

  it('a disabled webhook can be enabled from its row', async () => {
    const hooks = [webhook({ is_active: false, disabled_reason: REASON })]
    serve(hooks, [])
    const enabled: unknown[] = []
    server.use(
      http.post('/api/webhooks.enable', async ({ request }) => {
        enabled.push(await request.json())
        hooks[0] = webhook()
        return HttpResponse.json({ ok: true })
      }),
    )
    renderApp(['/teams/acme/webhooks'])

    const rows = await screen.findAllByRole('row')
    await userEvent.click(within(rows[1]).getByRole('button', { name: `Enable ${URL_A}` }))

    await waitFor(() => expect(enabled).toEqual([{ webhook_id: hookId }]))
    expect(await within(rows[1]).findByText('Active')).toBeInTheDocument()
  })

  it('an unknown or deleted webhook id shows a not-found state in the sheet', async () => {
    serve([], [])
    server.use(
      http.get('/api/webhooks.deliveries', () =>
        HttpResponse.json(
          { ok: false, error: 'not_found', message: 'team not found', details: null },
          { status: 404 },
        ),
      ),
    )
    renderApp([path])

    const sheet = await screen.findByRole('dialog', { name: 'Webhook not found' })
    expect(within(sheet).getByText(/does not exist or was deleted/)).toBeInTheDocument()
  })
})
