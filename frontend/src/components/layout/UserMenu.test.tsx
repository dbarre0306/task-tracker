import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it, vi } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

async function logOut() {
  const u = userEvent.setup()
  await u.click(await screen.findByRole('button', { name: 'Ada Lovelace' }))
  await u.click(await screen.findByRole('menuitem', { name: /sign out/i }))
}

describe('UserMenu', () => {
  it('calls auth.logout, clears the session and goes to /login', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/auth.logout', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    const { store, router } = renderApp(['/'])
    await logOut()
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
    expect(spy).toHaveBeenCalledOnce()
    expect(store.getState().auth.status).toBe('anonymous')
    expect(store.getState().auth.accessToken).toBeNull()
    expect(Object.keys(store.getState().api.queries)).toHaveLength(0)
  })

  it('does not send the next sign-in back to the page the user signed out from', async () => {
    server.use(http.post('/api/auth.logout', () => HttpResponse.json({ ok: true })))
    const { router } = renderApp(['/people'])
    await logOut()
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
    await waitFor(() => expect(router.state.location.state).toBeNull())
  })

  it('still clears the session when the request fails', async () => {
    server.use(http.post('/api/auth.logout', () => HttpResponse.error()))
    const { store, router } = renderApp(['/'])
    await logOut()
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
    expect(store.getState().auth.status).toBe('anonymous')
  })
})
