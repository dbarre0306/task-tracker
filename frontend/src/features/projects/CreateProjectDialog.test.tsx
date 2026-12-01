import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { Provider } from 'react-redux'
import { describe, expect, it, vi } from 'vitest'
import { makeStore } from '@/app/store'
import { server } from '@/test/server'
import { CreateProjectDialog } from './CreateProjectDialog'

const orgId = '00000000-0000-4000-8000-000000000010'
const project = {
  id: '00000000-0000-4000-8000-000000000101',
  org_id: orgId,
  key: 'API',
  name: 'Api',
}

function setup(onOpenChange = vi.fn()) {
  render(
    <Provider store={makeStore()}>
      <CreateProjectDialog open orgId={orgId} onOpenChange={onOpenChange} />
    </Provider>,
  )
  return { onOpenChange, u: userEvent.setup() }
}

const reject = (status: number, error: string) =>
  http.post('/api/projects.create', () =>
    HttpResponse.json({ ok: false, error, message: 'x', details: null }, { status }),
  )

describe('CreateProjectDialog', () => {
  it('blocks an empty name and key client-side without a request', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/projects.create', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    const { u } = setup()
    await u.click(await screen.findByRole('button', { name: /^create$/i }))
    expect(await screen.findByText(/name is required/i)).toBeInTheDocument()
    expect(screen.getByText(/key is required/i)).toBeInTheDocument()
    expect(spy).not.toHaveBeenCalled()
  })

  it('sends the org, trimmed name and key, then closes', async () => {
    let body: unknown
    server.use(
      http.post('/api/projects.create', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json({ ok: true, project })
      }),
    )
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), '  Api ')
    await u.type(screen.getByLabelText('Key'), 'API')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    await waitFor(() => expect(onOpenChange).toHaveBeenCalledWith(false))
    expect(body).toEqual({ org_id: orgId, name: 'Api', key: 'API' })
  })

  it('keeps the dialog open with a message when the server refuses', async () => {
    server.use(reject(500, 'internal_error'))
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Api')
    await u.type(screen.getByLabelText('Key'), 'API')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/something went wrong/i)
    expect(onOpenChange).not.toHaveBeenCalled()
    expect(screen.getByLabelText('Name')).toHaveValue('Api')
  })

  it('shows a rate-limit message', async () => {
    server.use(reject(429, 'ratelimited'))
    const { u } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Api')
    await u.type(screen.getByLabelText('Key'), 'API')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    expect(await screen.findByText(/too many attempts/i)).toBeInTheDocument()
  })
})
