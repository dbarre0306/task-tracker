import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const user = {
  id: '00000000-0000-4000-8000-000000000001',
  email: 'ada@example.com',
  full_name: 'Ada Lovelace',
}

async function submit() {
  const u = userEvent.setup()
  await u.type(await screen.findByLabelText(/email/i), 'ada@example.com')
  await u.type(screen.getByLabelText(/password/i), 'longenough1')
  await u.click(screen.getByRole('button', { name: /sign in/i }))
}

const fail = (status: number, error: string) =>
  http.post('/api/auth.login', () =>
    HttpResponse.json({ ok: false, error, message: 'x', details: null }, { status }),
  )

describe('LoginPage', () => {
  it('stores the session and lands on /', async () => {
    server.use(
      http.post('/api/auth.login', () =>
        HttpResponse.json({ ok: true, access_token: 'tok', user }),
      ),
    )
    const { store, router } = renderApp(['/login'], 'anonymous')
    await submit()
    await waitFor(() => expect(store.getState().auth.status).toBe('authenticated'))
    expect(store.getState().auth.accessToken).toBe('tok')
    await waitFor(() => expect(router.state.location.pathname).toBe('/'))
  })

  it('shows a form-level alert on invalid_credentials', async () => {
    server.use(fail(401, 'invalid_credentials'))
    renderApp(['/login'], 'anonymous')
    await submit()
    expect(await screen.findByRole('alert')).toHaveTextContent(/invalid email or password/i)
  })

  it('shows the rate-limit message on 429', async () => {
    server.use(fail(429, 'ratelimited'))
    renderApp(['/login'], 'anonymous')
    await submit()
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Too many attempts. Try again in a minute.',
    )
  })

  it('returns to the originally requested location after login', async () => {
    server.use(
      http.post('/api/auth.login', () =>
        HttpResponse.json({ ok: true, access_token: 'tok', user }),
      ),
    )
    const { router } = renderApp(['/somewhere'], 'anonymous')
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
    await submit()
    await waitFor(() => expect(router.state.location.pathname).toBe('/somewhere'))
  })

  it('restores search params of a deep link after login', async () => {
    server.use(
      http.post('/api/auth.login', () =>
        HttpResponse.json({ ok: true, access_token: 'tok', user }),
      ),
    )
    const { router } = renderApp(['/x?y=1#h'], 'anonymous')
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
    await submit()
    await waitFor(() => expect(router.state.location.pathname).toBe('/x'))
    expect(router.state.location.search).toBe('?y=1')
    expect(router.state.location.hash).toBe('#h')
  })

  it('redirects to / when already authenticated', async () => {
    const { router } = renderApp(['/login'])
    await waitFor(() => expect(router.state.location.pathname).toBe('/'))
  })
})
