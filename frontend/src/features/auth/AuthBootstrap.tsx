import type { ReactNode } from 'react'
import { useBootstrapAuth } from './useBootstrapAuth'

/** App-root wrapper: runs the silent session bootstrap once. */
export function AuthBootstrap({ children }: { children: ReactNode }) {
  useBootstrapAuth()
  return <>{children}</>
}
