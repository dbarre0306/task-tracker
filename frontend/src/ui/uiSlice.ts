import { createSlice, type PayloadAction } from '@reduxjs/toolkit'
import { clearSession } from '@/auth/authSlice'

export const CURRENT_ORG_KEY = 'tracker.currentOrgSlug'
export const TASK_VIEW_KEY = 'tracker.taskView'

/** How a project's tasks are shown: the table or the kanban board. */
export type TaskView = 'list' | 'board'

export interface UiState {
  currentOrgSlug: string | null
  /** The view a project opens in: the one the user last picked. */
  taskView: TaskView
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

/** Reads the remembered task view, the list when none (or storage is blocked). */
export function loadTaskView(): TaskView {
  try {
    return localStorage.getItem(TASK_VIEW_KEY) === 'board' ? 'board' : 'list'
  } catch {
    return 'list'
  }
}

/** Mirrors the task view into localStorage. Called from a store subscriber. */
export function persistTaskView(view: TaskView): void {
  try {
    localStorage.setItem(TASK_VIEW_KEY, view)
  } catch {
    // Storage unavailable: the choice just won't be remembered.
  }
}

const uiSlice = createSlice({
  name: 'ui',
  initialState: (): UiState => ({
    currentOrgSlug: loadCurrentOrgSlug(),
    taskView: loadTaskView(),
  }),
  reducers: {
    setCurrentOrgSlug(state, action: PayloadAction<string | null>) {
      state.currentOrgSlug = action.payload
    },
    setTaskView(state, action: PayloadAction<TaskView>) {
      state.taskView = action.payload
    },
  },
  extraReducers: (builder) => {
    builder.addCase(clearSession, (state) => {
      state.currentOrgSlug = null
    })
  },
})

export const { setCurrentOrgSlug, setTaskView } = uiSlice.actions
export const uiReducer = uiSlice.reducer

export const selectCurrentOrgSlug = (s: { ui: UiState }) => s.ui.currentOrgSlug

export const selectTaskView = (s: { ui: UiState }) => s.ui.taskView
