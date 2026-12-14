import { beforeEach, describe, expect, it } from 'vitest'
import { clearSession } from '@/auth/authSlice'
import { makeStore } from '@/app/store'
import {
  CURRENT_TEAM_KEY,
  TASK_VIEW_KEY,
  loadCurrentTeamSlug,
  loadTaskView,
  selectCurrentTeamSlug,
  selectTaskView,
  setCurrentTeamSlug,
  setTaskView,
  uiReducer,
} from './uiSlice'

describe('uiSlice', () => {
  beforeEach(() => localStorage.clear())

  it('starts with no current team', () => {
    expect(uiReducer(undefined, { type: 'init' })).toEqual({
      currentTeamSlug: null,
      taskView: 'list',
    })
  })

  it('setCurrentTeamSlug stores the slug', () => {
    const s = uiReducer(undefined, setCurrentTeamSlug('acme'))
    expect(selectCurrentTeamSlug({ ui: s })).toBe('acme')
  })

  it('clearSession resets it', () => {
    const s0 = uiReducer(undefined, setCurrentTeamSlug('acme'))
    expect(selectCurrentTeamSlug({ ui: uiReducer(s0, clearSession()) })).toBeNull()
  })

  it('loads the remembered slug from localStorage', () => {
    localStorage.setItem(CURRENT_TEAM_KEY, 'acme')
    expect(loadCurrentTeamSlug()).toBe('acme')
  })

  it('store persists changes and forgets on sign-out', () => {
    const store = makeStore()
    store.dispatch(setCurrentTeamSlug('acme'))
    expect(localStorage.getItem(CURRENT_TEAM_KEY)).toBe('acme')
    store.dispatch(clearSession())
    expect(localStorage.getItem(CURRENT_TEAM_KEY)).toBeNull()
  })

  it('remembers the task view across stores, the list by default', () => {
    expect(loadTaskView()).toBe('list')
    makeStore().dispatch(setTaskView('board'))
    expect(localStorage.getItem(TASK_VIEW_KEY)).toBe('board')
    expect(selectTaskView(makeStore().getState())).toBe('board')
  })

  it('survives unavailable storage', () => {
    const original = Storage.prototype.getItem
    Storage.prototype.getItem = () => {
      throw new Error('blocked')
    }
    try {
      expect(loadCurrentTeamSlug()).toBeNull()
      expect(loadTaskView()).toBe('list')
    } finally {
      Storage.prototype.getItem = original
    }
  })
})
