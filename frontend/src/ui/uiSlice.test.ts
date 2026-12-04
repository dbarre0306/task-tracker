import { beforeEach, describe, expect, it } from 'vitest'
import { clearSession } from '@/auth/authSlice'
import { makeStore } from '@/app/store'
import {
  CURRENT_ORG_KEY,
  TASK_VIEW_KEY,
  loadCurrentOrgSlug,
  loadTaskView,
  selectCurrentOrgSlug,
  selectTaskView,
  setCurrentOrgSlug,
  setTaskView,
  uiReducer,
} from './uiSlice'

describe('uiSlice', () => {
  beforeEach(() => localStorage.clear())

  it('starts with no current org', () => {
    expect(uiReducer(undefined, { type: 'init' })).toEqual({
      currentOrgSlug: null,
      taskView: 'list',
    })
  })

  it('setCurrentOrgSlug stores the slug', () => {
    const s = uiReducer(undefined, setCurrentOrgSlug('acme'))
    expect(selectCurrentOrgSlug({ ui: s })).toBe('acme')
  })

  it('clearSession resets it', () => {
    const s0 = uiReducer(undefined, setCurrentOrgSlug('acme'))
    expect(selectCurrentOrgSlug({ ui: uiReducer(s0, clearSession()) })).toBeNull()
  })

  it('loads the remembered slug from localStorage', () => {
    localStorage.setItem(CURRENT_ORG_KEY, 'acme')
    expect(loadCurrentOrgSlug()).toBe('acme')
  })

  it('store persists changes and forgets on sign-out', () => {
    const store = makeStore()
    store.dispatch(setCurrentOrgSlug('acme'))
    expect(localStorage.getItem(CURRENT_ORG_KEY)).toBe('acme')
    store.dispatch(clearSession())
    expect(localStorage.getItem(CURRENT_ORG_KEY)).toBeNull()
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
      expect(loadCurrentOrgSlug()).toBeNull()
      expect(loadTaskView()).toBe('list')
    } finally {
      Storage.prototype.getItem = original
    }
  })
})
