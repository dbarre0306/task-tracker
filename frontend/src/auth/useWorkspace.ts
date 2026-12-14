import { skipToken } from '@reduxjs/toolkit/query'
import { useUsersMeQuery } from '@/api/enhanced'
import type { WorkspaceOut } from '@/api/generated'
import { useAppSelector } from '@/app/store'
import { selectAuthStatus } from './authSlice'

/** The signed-in user's workspace (from `users.me`); undefined while it loads or when signed out. */
export function useWorkspace(): WorkspaceOut | undefined {
  const signedIn = useAppSelector(selectAuthStatus) === 'authenticated'
  const { data } = useUsersMeQuery(signedIn ? undefined : skipToken)
  return data?.workspace
}
