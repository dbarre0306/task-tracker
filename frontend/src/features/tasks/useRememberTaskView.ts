import { useEffect } from 'react'
import { useAppDispatch } from '@/app/store'
import { setTaskView, type TaskView } from '@/ui/uiSlice'

/** Remembers that the user is on this view, so the project opens in it next time. */
export function useRememberTaskView(view: TaskView) {
  const dispatch = useAppDispatch()
  useEffect(() => {
    dispatch(setTaskView(view))
  }, [dispatch, view])
}
