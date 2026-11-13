import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it, vi } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

async function fill(password: string) {
  const u = userEvent.setup()
  await u.type(await screen.findByLabelText(/full name/i), 'Ada Lovelace')
  await u.type(screen.getByLabelText(/email/i), 'ada@example.com')
  await u.type(screen.getByLabelText(/password/i), password)
  await u.click(screen.getByRole('button', { name: /register/i }))
}

describe('RegisterPage', () => {
  it('maps email_taken onto the email field', async () => {
    server.use(
      http.post('/api/auth.register', () =>
        HttpResponse.json(
          { ok: false, error: 'email_taken', message: 'x', details: null },
          { status: 409 },
        ),
      ),
    )
    renderApp(['/register'], 'anonymous')
    await fill('longenough1')
    const alert = await screen.findByText(/email already registered/i)
    expect(alert).toBeInTheDocument()
    expect(screen.getByLabelText(/email/i)).toHaveAttribute('aria-invalid', 'true')
  })

  it('blocks short passwords client-side without a request', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/auth.register', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    renderApp(['/register'], 'anonymous')
    await fill('short')
    expect(await screen.findByText(/at least 8 characters/i)).toBeInTheDocument()
    expect(spy).not.toHaveBeenCalled()
  })

  it('navigates to /login on success', async () => {
    server.use(
      http.post('/api/auth.register', () =>
        HttpResponse.json({
          ok: true,
          user: {
            id: '00000000-0000-4000-8000-000000000002',
            email: 'ada@example.com',
            full_name: 'Ada Lovelace',
          },
        }),
      ),
    )
    const { router } = renderApp(['/register'], 'anonymous')
    await fill('longenough1')
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
  })

  it('redirects to / when already authenticated', async () => {
    const { router } = renderApp(['/register'])
    await waitFor(() => expect(router.state.location.pathname).toBe('/'))
  })
})
