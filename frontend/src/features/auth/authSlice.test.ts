import { describe, expect, it } from 'vitest'
import {
  authReducer,
  clearSession,
  selectAccessToken,
  selectAuthStatus,
  selectCurrentUser,
  setAccessToken,
  setSession,
} from './authSlice'

const user = { id: '00000000-0000-4000-8000-000000000001', email: 'a@b.co', full_name: 'A B' }

describe('authSlice', () => {
  it('starts unknown with no token', () => {
    const s = authReducer(undefined, { type: 'init' })
    expect(s).toEqual({ accessToken: null, user: null, status: 'unknown' })
  })

  it('setSession authenticates', () => {
    const s = authReducer(undefined, setSession({ accessToken: 't', user }))
    expect(s).toEqual({ accessToken: 't', user, status: 'authenticated' })
    expect(selectAccessToken({ auth: s })).toBe('t')
    expect(selectAuthStatus({ auth: s })).toBe('authenticated')
    expect(selectCurrentUser({ auth: s })).toEqual(user)
  })

  it('setAccessToken only swaps the token', () => {
    const s0 = authReducer(undefined, setSession({ accessToken: 't', user }))
    const s = authReducer(s0, setAccessToken('t2'))
    expect(s).toEqual({ accessToken: 't2', user, status: 'authenticated' })
  })

  it('clearSession makes the user anonymous', () => {
    const s0 = authReducer(undefined, setSession({ accessToken: 't', user }))
    expect(authReducer(s0, clearSession())).toEqual({
      accessToken: null,
      user: null,
      status: 'anonymous',
    })
  })

  it('never writes the token to web storage', () => {
    authReducer(undefined, setSession({ accessToken: 'secret', user }))
    expect(JSON.stringify({ ...localStorage })).not.toContain('secret')
    expect(JSON.stringify({ ...sessionStorage })).not.toContain('secret')
  })
})
