import { apiError } from '@/api/errors'
import { wipLimitMessage } from '@/features/tasks/wipLimit'

/** Why a move was refused, in words for the toast. */
export function moveErrorMessage(error: unknown): string {
  const { code } = apiError(error)
  const overLimit = wipLimitMessage(error)
  if (overLimit) return overLimit
  if (code === 'not_found') return 'This task no longer exists, so it could not be moved.'
  if (code === 'permission_denied') return 'You are not allowed to move tasks in this project.'
  const message = (error as { data?: { message?: unknown } } | null)?.data?.message
  if (typeof message === 'string' && message) return message
  return 'Could not move the task. Check your connection and try again.'
}
