import { useNavigate } from 'react-router'
import { api, useAuthLogoutMutation } from '@/api/enhanced'
import { useAppDispatch } from '@/app/store'
import { clearSession } from './authSlice'

/** Returns a callback that signs out: server logout, then local session wipe and redirect. */
export function useLogout(): () => Promise<void> {
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const [logout] = useAuthLogoutMutation()

  return async () => {
    try {
      await logout({ authLogoutRequest: {} }).unwrap()
    } catch {
      // Always sign out locally, even if the request failed.
    }
    dispatch(clearSession())
    dispatch(api.util.resetApiState())
    void navigate('/login', { replace: true })
  }
}
