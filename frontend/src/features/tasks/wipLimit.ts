/**
 * Why the server refused to put a task in progress (`wip_limit_exceeded`), in words for the user,
 * or null for any other error.
 */
export function wipLimitMessage(error: unknown): string | null {
  const data = (error as { data?: WipLimitErrorBody } | null)?.data
  if (data?.error !== 'wip_limit_exceeded') return null
  const inProgress = data.details?.in_progress
  if (typeof inProgress !== 'number') {
    return typeof data.message === 'string' ? data.message : 'The assignee is at their WIP limit.'
  }
  const tasks = inProgress === 1 ? 'task' : 'tasks'
  return (
    `The assignee already has ${inProgress} ${tasks} in progress, their WIP limit. ` +
    'Finish or hand one over first.'
  )
}

interface WipLimitErrorBody {
  error?: unknown
  message?: unknown
  details?: { wip_limit?: unknown; in_progress?: unknown } | null
}
