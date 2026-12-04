import { apiError } from '@/api/errors'
import { wipLimitMessage } from '@/features/tasks/wipLimit'

/** Why a move was refused, in words under the toast's "Could not move <key>". */
export function moveErrorMessage(error: unknown): string {
  const { code } = apiError(error)
  const overLimit = wipLimitMessage(error)
  if (overLimit) return overLimit
  if (code === 'not_found') return 'This task no longer exists.'
  if (code === 'permission_denied') return 'You are not allowed to move tasks in this project.'
  const message = (error as { data?: { message?: unknown } } | null)?.data?.message
  if (typeof message === 'string' && message) return message
  return 'Check your connection and try again.'
}
