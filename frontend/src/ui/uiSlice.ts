import { createSlice, type PayloadAction } from '@reduxjs/toolkit'
import { clearSession } from '@/auth/authSlice'

export const CURRENT_TEAM_KEY = 'tracker.currentTeamSlug'
export const TASK_VIEW_KEY = 'tracker.taskView'

/** How a project's tasks are shown: the table or the kanban board. */
export type TaskView = 'list' | 'board'

export interface UiState {
  currentTeamSlug: string | null
  /** The view a project opens in: the one the user last picked. */
  taskView: TaskView
}

/** Reads the remembered team slug; storage can be blocked or throw, so never rely on it. */
export function loadCurrentTeamSlug(): string | null {
  try {
    return localStorage.getItem(CURRENT_TEAM_KEY)
  } catch {
    return null
  }
}

/** Mirrors the slug into localStorage (removes it when null). Called from a store subscriber. */
export function persistCurrentTeamSlug(slug: string | null): void {
  try {
    if (slug === null) localStorage.removeItem(CURRENT_TEAM_KEY)
    else localStorage.setItem(CURRENT_TEAM_KEY, slug)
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
    currentTeamSlug: loadCurrentTeamSlug(),
    taskView: loadTaskView(),
  }),
  reducers: {
    setCurrentTeamSlug(state, action: PayloadAction<string | null>) {
      state.currentTeamSlug = action.payload
    },
    setTaskView(state, action: PayloadAction<TaskView>) {
      state.taskView = action.payload
    },
  },
  extraReducers: (builder) => {
    builder.addCase(clearSession, (state) => {
      state.currentTeamSlug = null
    })
  },
})

export const { setCurrentTeamSlug, setTaskView } = uiSlice.actions
export const uiReducer = uiSlice.reducer

export const selectCurrentTeamSlug = (s: { ui: UiState }) => s.ui.currentTeamSlug

export const selectTaskView = (s: { ui: UiState }) => s.ui.taskView
