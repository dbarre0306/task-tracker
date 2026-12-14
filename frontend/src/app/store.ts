import { configureStore } from '@reduxjs/toolkit'
import { useDispatch, useSelector } from 'react-redux'
import { baseApi } from '@/api/baseApi'
import { authReducer } from '@/auth/authSlice'
import { persistCurrentTeamSlug, persistTaskView, uiReducer } from '@/ui/uiSlice'

export const makeStore = () => {
  const store = configureStore({
    reducer: {
      [baseApi.reducerPath]: baseApi.reducer,
      auth: authReducer,
      ui: uiReducer,
    },
    middleware: (getDefault) => getDefault().concat(baseApi.middleware),
  })
  // Remember the current team and task view across reloads; reducers stay pure, so persist here.
  let last = store.getState().ui
  store.subscribe(() => {
    const ui = store.getState().ui
    if (ui.currentTeamSlug !== last.currentTeamSlug) persistCurrentTeamSlug(ui.currentTeamSlug)
    if (ui.taskView !== last.taskView) persistTaskView(ui.taskView)
    last = ui
  })
  return store
}

export const store = makeStore()

export type AppStore = ReturnType<typeof makeStore>
export type RootState = ReturnType<AppStore['getState']>
export type AppDispatch = AppStore['dispatch']

export const useAppDispatch = useDispatch.withTypes<AppDispatch>()
export const useAppSelector = useSelector.withTypes<RootState>()
