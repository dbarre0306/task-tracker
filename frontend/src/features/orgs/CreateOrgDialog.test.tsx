import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { Provider } from 'react-redux'
import { MemoryRouter, useLocation } from 'react-router'
import { describe, expect, it, vi } from 'vitest'
import { makeStore } from '@/app/store'
import { selectCurrentOrgSlug } from '@/ui/uiSlice'
import { server } from '@/test/server'
import { CreateOrgDialog } from './CreateOrgDialog'

const org = {
  id: '00000000-0000-4000-8000-000000000010',
  name: 'Acme Corp',
  slug: 'acme-corp',
  role: 'owner',
}

function Where() {
  return <div data-testid="where">{useLocation().pathname}</div>
}

function setup(onOpenChange = vi.fn()) {
  const store = makeStore()
  render(
    <Provider store={store}>
      <MemoryRouter>
        <CreateOrgDialog open onOpenChange={onOpenChange} />
        <Where />
      </MemoryRouter>
    </Provider>,
  )
  return { store, onOpenChange, u: userEvent.setup() }
}

const reject = (status: number, error: string) =>
  http.post('/api/orgs.create', () =>
    HttpResponse.json({ ok: false, error, message: 'x', details: null }, { status }),
  )

describe('CreateOrgDialog', () => {
  it('makes the slug follow the name until the slug is edited', async () => {
    const { u } = setup()
    const name = await screen.findByLabelText('Name')
    const slug = screen.getByLabelText('Slug')
    await u.type(name, 'Acme Corp')
    expect(slug).toHaveValue('acme-corp')
    await u.clear(slug)
    await u.type(slug, 'mine')
    await u.type(name, ' Inc')
    expect(slug).toHaveValue('mine')
  })

  it('blocks an invalid slug client-side without a request', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/orgs.create', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    const { u } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Hi')
    await u.click(screen.getByRole('button', { name: /create/i }))
    expect(await screen.findByText(/at least 3 characters/i)).toBeInTheDocument()
    expect(spy).not.toHaveBeenCalled()
  })

  it('maps slug_taken onto the slug field', async () => {
    server.use(reject(409, 'slug_taken'))
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Acme Corp')
    await u.click(screen.getByRole('button', { name: /create/i }))
    expect(await screen.findByText(/slug is already taken/i)).toBeInTheDocument()
    expect(screen.getByLabelText('Slug')).toHaveAttribute('aria-invalid', 'true')
    expect(onOpenChange).not.toHaveBeenCalled()
  })

  it('shows a rate-limit message', async () => {
    server.use(reject(429, 'ratelimited'))
    const { u } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Acme Corp')
    await u.click(screen.getByRole('button', { name: /create/i }))
    expect(await screen.findByText(/too many attempts/i)).toBeInTheDocument()
  })

  it('on success remembers the org, closes and navigates to it', async () => {
    let body: unknown
    server.use(
      http.post('/api/orgs.create', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json({ ok: true, org })
      }),
    )
    const { u, store, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), '  Acme Corp ')
    await u.click(screen.getByRole('button', { name: /create/i }))
    await waitFor(() => expect(onOpenChange).toHaveBeenCalledWith(false))
    expect(body).toEqual({ name: 'Acme Corp', slug: 'acme-corp' })
    expect(selectCurrentOrgSlug(store.getState())).toBe('acme-corp')
    expect(screen.getByTestId('where')).toHaveTextContent('/orgs/acme-corp')
  })

  it('closes on Cancel without calling the API', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/orgs.create', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Acme Corp')
    await u.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(onOpenChange).toHaveBeenCalledWith(false)
    expect(spy).not.toHaveBeenCalled()
  })
})
