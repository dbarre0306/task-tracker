import type { WebhookEvent } from '@/api/generated'

/** Every event a webhook can subscribe to, in the order the register form lists them. */
export const WEBHOOK_EVENTS: WebhookEvent[] = [
  'task.created',
  'task.updated',
  'task.deleted',
  'comment.created',
  'tag.deleted',
]

/** How each event reads in the UI. */
export const EVENT_LABELS: Record<WebhookEvent, string> = {
  'task.created': 'Task created',
  'task.updated': 'Task updated',
  'task.deleted': 'Task deleted',
  'comment.created': 'Comment added',
  'tag.deleted': 'Tag deleted',
}
