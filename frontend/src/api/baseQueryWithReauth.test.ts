import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { makeStore } from '@/app/store'
import { setSession } from '@/features/auth/authSlice'
import { server } from '@/test/server'
import { refreshAccessToken } from './baseQueryWithReauth'
import { api } from './enhanced'

const user = { id: '00000000-0000-4000-8000-000000000001', email: 'a@b.co', full_name: 'A B' }
const expired = () =>
  HttpResponse.json(
    { ok: false, error: 'token_expired', message: 'x', details: null },
    { status: 401 },
  )

function setup() {
  const store = makeStore()
  store.dispatch(setSession({ accessToken: 'old', user }))
  return store
}

describe('baseQueryWithReauth', () => {
  it('refreshes once and retries with the new bearer', async () => {
    const store = setup()
    const seen: (string | null)[] = []
    let refreshCalls = 0
    server.use(
      http.post('/api/users.me', ({ request }) => {
        const h = request.headers.get('authorization')
        seen.push(h)
        if (h === 'Bearer old') return expired()
        return HttpResponse.json({ ok: true, user, memberships: [] })
      }),
      http.post('/api/auth.refresh', () => {
        refreshCalls++
        return HttpResponse.json({ ok: true, access_token: 'new' })
      }),
    )
    const res = await store.dispatch(api.endpoints.usersMe.initiate({ usersMeRequest: {} }))
    expect(res.isSuccess).toBe(true)
    expect(seen).toEqual(['Bearer old', 'Bearer new'])
    expect(refreshCalls).toBe(1)
    expect(store.getState().auth.accessToken).toBe('new')
  })

  it('two concurrent expired requests trigger exactly one refresh', async () => {
    const store = setup()
    let refreshCalls = 0
    server.use(
      http.post('/api/api.test', ({ request }) => {
        if (request.headers.get('authorization') === 'Bearer old') return expired()
        return HttpResponse.json({ ok: true, args: {} })
      }),
      http.post('/api/users.me', ({ request }) => {
        if (request.headers.get('authorization') === 'Bearer old') return expired()
        return HttpResponse.json({ ok: true, user, memberships: [] })
      }),
      http.post('/api/auth.refresh', async () => {
        refreshCalls++
        await new Promise((r) => setTimeout(r, 30))
        return HttpResponse.json({ ok: true, access_token: 'new' })
      }),
    )
    const [a, b] = await Promise.all([
      store.dispatch(api.endpoints.apiTest.initiate({ apiTestRequest: {} })),
      store.dispatch(api.endpoints.usersMe.initiate({ usersMeRequest: {} })),
    ])
    expect(a.isSuccess).toBe(true)
    expect(b.isSuccess).toBe(true)
    expect(refreshCalls).toBe(1)
  })

  it('refresh failure clears the session', async () => {
    const store = setup()
    let refreshCalls = 0
    server.use(
      http.post('/api/users.me', expired),
      http.post('/api/auth.refresh', () => {
        refreshCalls++
        return HttpResponse.json(
          { ok: false, error: 'invalid_auth', message: 'x', details: null },
          { status: 401 },
        )
      }),
    )
    const res = await store.dispatch(api.endpoints.usersMe.initiate({ usersMeRequest: {} }))
    expect(res.isError).toBe(true)
    expect(refreshCalls).toBe(1)
    expect(store.getState().auth.status).toBe('anonymous')
    expect(store.getState().auth.accessToken).toBeNull()
  })

  it('does not retry auth.login 401s', async () => {
    const store = setup()
    let refreshCalls = 0
    server.use(
      http.post('/api/auth.login', expired),
      http.post('/api/auth.refresh', () => {
        refreshCalls++
        return HttpResponse.json({ ok: true, access_token: 'new' })
      }),
    )
    await store.dispatch(
      api.endpoints.authLogin.initiate({ authLoginRequest: { email: 'a@b.co', password: 'x' } }),
    )
    expect(refreshCalls).toBe(0)
  })

  it('an aborted caller signal does not abort the shared refresh or clear the session', async () => {
    const store = setup()
    server.use(
      http.post('/api/auth.refresh', async () => {
        await new Promise((r) => setTimeout(r, 20))
        return HttpResponse.json({ ok: true, access_token: 'new' })
      }),
    )
    const controller = new AbortController()
    controller.abort()
    const token = await refreshAccessToken(
      {
        getState: store.getState,
        dispatch: store.dispatch,
        signal: controller.signal,
      },
      'old',
    )
    expect(token).toBe('new')
    expect(store.getState().auth.accessToken).toBe('new')
    expect(store.getState().auth.status).not.toBe('anonymous')
  })
})
