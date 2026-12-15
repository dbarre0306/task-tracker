import type { ReactNode } from 'react'
import { Navigate, Outlet, useLocation } from 'react-router'
import { useAppSelector } from '@/app/store'
import { Skeleton } from '@/components/ui/skeleton'
import { selectAuthStatus, selectSignedOut } from './authSlice'

export function RequireAuth({ children }: { children?: ReactNode }) {
  const status = useAppSelector(selectAuthStatus)
  const signedOut = useAppSelector(selectSignedOut)
  const location = useLocation()
  if (status === 'unknown') {
    return <Skeleton data-testid="auth-skeleton" className="m-6 h-24 w-full max-w-md" />
  }
  if (status === 'anonymous') {
    // A session that expired comes back to this page after sign-in; a sign-out never does.
    return <Navigate to="/login" state={signedOut ? null : { from: location }} replace />
  }
  return <>{children ?? <Outlet />}</>
}
