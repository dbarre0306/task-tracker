import { createSlice, type PayloadAction } from '@reduxjs/toolkit'
import type { UserOut } from '@/api/generated'

export type AuthStatus = 'unknown' | 'authenticated' | 'anonymous'

export interface AuthState {
  accessToken: string | null
  user: UserOut | null
  status: AuthStatus
  /** Anonymous because the user signed out, so the next sign-in starts afresh on the dashboard. */
  signedOut: boolean
}

// The access token lives in Redux memory only; never write it to web storage.
const initialState: AuthState = {
  accessToken: null,
  user: null,
  status: 'unknown',
  signedOut: false,
}

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    setSession(state, action: PayloadAction<{ accessToken: string; user: UserOut }>) {
      state.accessToken = action.payload.accessToken
      state.user = action.payload.user
      state.status = 'authenticated'
      state.signedOut = false
    },
    setAccessToken(state, action: PayloadAction<string>) {
      state.accessToken = action.payload
    },
    clearSession(state) {
      state.accessToken = null
      state.user = null
      state.status = 'anonymous'
    },
    signOut(state) {
      state.accessToken = null
      state.user = null
      state.status = 'anonymous'
      state.signedOut = true
    },
  },
})

export const { setSession, setAccessToken, clearSession, signOut } = authSlice.actions
export const authReducer = authSlice.reducer

type WithAuth = { auth: AuthState }
export const selectAccessToken = (s: WithAuth) => s.auth.accessToken
export const selectAuthStatus = (s: WithAuth) => s.auth.status
export const selectSignedOut = (s: WithAuth) => s.auth.signedOut
export const selectCurrentUser = (s: WithAuth) => s.auth.user
