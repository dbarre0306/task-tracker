import { useEffect } from 'react'
import { refreshAccessToken } from '@/api/baseQueryWithReauth'
import { api } from '@/api/enhanced'
import { useAppDispatch } from '@/app/store'
import { clearSession, setSession } from './authSlice'

// Module-level single-flight so StrictMode's double effect issues one refresh.
let bootstrapStarted = false

export function resetBootstrapForTests() {
  bootstrapStarted = false
}

/** On mount: silent `auth.refresh`, then `users.me`. Any failure leaves the user anonymous. */
export function useBootstrapAuth(): void {
  const dispatch = useAppDispatch()
  useEffect(() => {
    if (bootstrapStarted) return
    bootstrapStarted = true
    void (async () => {
      try {
        // Shares the re-auth mutex so a concurrent 401 retry waits instead of refreshing twice.
        const access_token = await dispatch((d, getState) =>
          refreshAccessToken({ dispatch: d, getState }, null),
        )
        if (!access_token) throw new Error('refresh failed')
        const { user } = await dispatch(
          api.endpoints.usersMe.initiate({ usersMeRequest: {} }, { forceRefetch: true }),
        ).unwrap()
        dispatch(setSession({ accessToken: access_token, user }))
      } catch {
        dispatch(clearSession())
      }
    })()
  }, [dispatch])
}
