import { createSlice, type PayloadAction } from '@reduxjs/toolkit'
import { clearSession } from '@/auth/authSlice'

export const CURRENT_ORG_KEY = 'tracker.currentOrgSlug'

export interface UiState {
  currentOrgSlug: string | null
}

/** Reads the remembered org slug; storage can be blocked or throw, so never rely on it. */
export function loadCurrentOrgSlug(): string | null {
  try {
    return localStorage.getItem(CURRENT_ORG_KEY)
  } catch {
    return null
  }
}

/** Mirrors the slug into localStorage (removes it when null). Called from a store subscriber. */
export function persistCurrentOrgSlug(slug: string | null): void {
  try {
    if (slug === null) localStorage.removeItem(CURRENT_ORG_KEY)
    else localStorage.setItem(CURRENT_ORG_KEY, slug)
  } catch {
    // Storage unavailable: the choice just won't be remembered.
  }
}

const uiSlice = createSlice({
  name: 'ui',
  initialState: (): UiState => ({ currentOrgSlug: loadCurrentOrgSlug() }),
  reducers: {
    setCurrentOrgSlug(state, action: PayloadAction<string | null>) {
      state.currentOrgSlug = action.payload
    },
  },
  extraReducers: (builder) => {
    builder.addCase(clearSession, (state) => {
      state.currentOrgSlug = null
    })
  },
})

export const { setCurrentOrgSlug } = uiSlice.actions
export const uiReducer = uiSlice.reducer

export const selectCurrentOrgSlug = (s: { ui: UiState }) => s.ui.currentOrgSlug
