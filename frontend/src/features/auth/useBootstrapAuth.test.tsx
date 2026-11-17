import { render } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { StrictMode } from 'react'
import { Provider } from 'react-redux'
import { beforeEach, describe, expect, it } from 'vitest'
import { makeStore } from '@/app/store'
import { api } from '@/api/enhanced'
import { server } from '@/test/server'
import { resetBootstrapForTests, useBootstrapAuth } from './useBootstrapAuth'

const user = { id: '00000000-0000-4000-8000-000000000001', email: 'a@b.co', full_name: 'A B' }

function Probe() {
  useBootstrapAuth()
  return null
}

function mount(strict = false) {
  const store = makeStore()
  const tree = (
    <Provider store={store}>
      <Probe />
    </Provider>
  )
  render(strict ? <StrictMode>{tree}</StrictMode> : tree)
  return store
}

const settled = (store: ReturnType<typeof makeStore>) =>
  new Promise<void>((resolve) => {
    const check = () => store.getState().auth.status !== 'unknown' && resolve()
    check()
    store.subscribe(check)
  })

describe('useBootstrapAuth', () => {
  beforeEach(() => resetBootstrapForTests())

  it('refresh + me success authenticates', async () => {
    server.use(
      http.post('/api/auth.refresh', () => HttpResponse.json({ ok: true, access_token: 'tok' })),
      http.post('/api/users.me', ({ request }) => {
        expect(request.headers.get('authorization')).toBe('Bearer tok')
        return HttpResponse.json({ ok: true, user, memberships: [] })
      }),
    )
    const store = mount()
    await settled(store)
    expect(store.getState().auth).toEqual({ accessToken: 'tok', user, status: 'authenticated' })
  })

  it('refresh 401 makes the user anonymous', async () => {
    server.use(
      http.post('/api/auth.refresh', () =>
        HttpResponse.json(
          { ok: false, error: 'invalid_auth', message: 'x', details: null },
          { status: 401 },
        ),
      ),
    )
    const store = mount()
    await settled(store)
    expect(store.getState().auth.status).toBe('anonymous')
  })

  it('StrictMode double mount issues one refresh', async () => {
    let refreshCalls = 0
    server.use(
      http.post('/api/auth.refresh', () => {
        refreshCalls++
        return HttpResponse.json({ ok: true, access_token: 'tok' })
      }),
      http.post('/api/users.me', () => HttpResponse.json({ ok: true, user, memberships: [] })),
    )
    const store = mount(true)
    await settled(store)
    expect(refreshCalls).toBe(1)
    expect(store.getState().auth.status).toBe('authenticated')
  })

  it('a concurrent 401 during bootstrap refresh does not trigger a second refresh', async () => {
    let refreshCalls = 0
    const seen: (string | null)[] = []
    server.use(
      http.post('/api/auth.refresh', async () => {
        refreshCalls++
        await new Promise((r) => setTimeout(r, 80))
        return HttpResponse.json({ ok: true, access_token: 'new' })
      }),
      http.post('/api/api.test', async ({ request }) => {
        const h = request.headers.get('authorization')
        seen.push(h)
        if (h !== 'Bearer new') {
          await new Promise((r) => setTimeout(r, 20))
          return HttpResponse.json(
            { ok: false, error: 'invalid_auth', message: 'x', details: null },
            { status: 401 },
          )
        }
        return HttpResponse.json({ ok: true, args: {} })
      }),
      http.post('/api/users.me', () => HttpResponse.json({ ok: true, user, memberships: [] })),
    )
    const store = makeStore()
    // The request goes out first (no token yet); its 401 lands while bootstrap's refresh holds the lock.
    const pending = store.dispatch(api.endpoints.apiTest.initiate({ apiTestRequest: {} }))
    await new Promise((r) => setTimeout(r, 0))
    render(
      <Provider store={store}>
        <Probe />
      </Provider>,
    )
    const res = await pending
    await settled(store)
    expect(res.isSuccess).toBe(true)
    expect(refreshCalls).toBe(1)
    expect(seen).toEqual([null, 'Bearer new'])
    expect(store.getState().auth.status).toBe('authenticated')
  })
})
