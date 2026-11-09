import type { ReactNode } from 'react'
import { Navigate, Outlet, useLocation } from 'react-router'
import { useAppSelector } from '@/app/store'
import { Skeleton } from '@/components/ui/skeleton'
import { selectAuthStatus } from './authSlice'

export function RequireAuth({ children }: { children?: ReactNode }) {
  const status = useAppSelector(selectAuthStatus)
  const location = useLocation()
  if (status === 'unknown') {
    return <Skeleton data-testid="auth-skeleton" className="m-6 h-24 w-full max-w-md" />
  }
  if (status === 'anonymous') {
    return <Navigate to="/login" state={{ from: location }} replace />
  }
  return <>{children ?? <Outlet />}</>
}
