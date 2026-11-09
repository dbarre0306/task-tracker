import { createSlice, type PayloadAction } from '@reduxjs/toolkit'
import type { UserOut } from '@/api/generated'

export type AuthStatus = 'unknown' | 'authenticated' | 'anonymous'

export interface AuthState {
  accessToken: string | null
  user: UserOut | null
  status: AuthStatus
}

// The access token lives in Redux memory only; never write it to web storage.
const initialState: AuthState = { accessToken: null, user: null, status: 'unknown' }

const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    setSession(state, action: PayloadAction<{ accessToken: string; user: UserOut }>) {
      state.accessToken = action.payload.accessToken
      state.user = action.payload.user
      state.status = 'authenticated'
    },
    setAccessToken(state, action: PayloadAction<string>) {
      state.accessToken = action.payload
    },
    clearSession(state) {
      state.accessToken = null
      state.user = null
      state.status = 'anonymous'
    },
  },
})

export const { setSession, setAccessToken, clearSession } = authSlice.actions
export const authReducer = authSlice.reducer

type WithAuth = { auth: AuthState }
export const selectAccessToken = (s: WithAuth) => s.auth.accessToken
export const selectAuthStatus = (s: WithAuth) => s.auth.status
export const selectCurrentUser = (s: WithAuth) => s.auth.user
