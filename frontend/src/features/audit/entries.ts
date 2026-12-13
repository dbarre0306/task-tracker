import type { AuditEntryOut, EntityType } from '@/api/generated'

/** The filter's choices, in the order an owner thinks of them. */
export const ENTITY_TYPES: { value: EntityType; label: string }[] = [
  { value: 'task', label: 'Tasks' },
  { value: 'comment', label: 'Comments' },
  { value: 'project', label: 'Projects' },
  { value: 'tag', label: 'Tags' },
  { value: 'membership', label: 'Members' },
  { value: 'webhook', label: 'Webhooks' },
  { value: 'organization', label: 'Organization' },
]

const ACTION_LABELS: Record<string, string> = {
  'org.created': 'Created the organization',
  'org.member_added': 'Added a member',
  'org.member_removed': 'Removed a member',
  'org.member_role_changed': "Changed a member's role",
  'org.member_wip_limit_changed': "Changed a member's WIP limit",
  'project.created': 'Created a project',
  'project.renamed': 'Renamed a project',
  'project.deleted': 'Deleted a project',
  'task.created': 'Created a task',
  'task.updated': 'Edited a task',
  'task.moved': 'Moved a task',
  'task.deleted': 'Deleted a task',
  'tag.created': 'Created a tag',
  'tag.updated': 'Edited a tag',
  'tag.deleted': 'Deleted a tag',
  'comment.created': 'Commented',
  'comment.deleted': 'Deleted a comment',
  'webhook.created': 'Registered a webhook',
  'webhook.deleted': 'Deleted a webhook',
  'webhook.enabled': 'Enabled a webhook',
}

/** What happened, in words; an action this page doesn't know yet shows as recorded. */
export function actionLabel(action: string): string {
  return ACTION_LABELS[action] ?? action
}

type Fields = Record<string, unknown>

function side(entry: AuditEntryOut, name: 'before' | 'after'): Fields {
  const value: unknown = entry.changes[name]
  return value && typeof value === 'object' ? (value as Fields) : {}
}

function firstText(...values: unknown[]): string | undefined {
  return values.find((v): v is string => typeof v === 'string' && v !== '')
}

/**
 * What the entry is about, as people name it: a task's ID, a comment's task, a project, tag or
 * org name, a webhook's URL, or a member (by `memberName`, from the user id the entry keeps).
 */
export function subjectOf(
  entry: AuditEntryOut,
  memberName: (userId: string) => string | undefined,
): string | undefined {
  const before = side(entry, 'before')
  const after = side(entry, 'after')
  if (entry.entity_type === 'membership') {
    const userId = entry.changes.user_id
    return typeof userId === 'string' ? (memberName(userId) ?? 'A former member') : undefined
  }
  return firstText(
    entry.changes.key,
    after.key,
    before.key,
    after.task,
    before.task,
    after.name,
    before.name,
    after.url,
    before.url,
  )
}

export interface FieldChange {
  field: string
  before?: unknown
  after?: unknown
}

/** Each changed field with its value before and after (either side may be missing). */
export function fieldChanges(entry: AuditEntryOut): FieldChange[] {
  const before = side(entry, 'before')
  const after = side(entry, 'after')
  const fields = [...new Set([...Object.keys(before), ...Object.keys(after)])]
  return fields.map((field) => ({
    field,
    ...(field in before && { before: before[field] }),
    ...(field in after && { after: after[field] }),
  }))
}

/** A recorded value as text: lists joined, nothing as an empty string. */
export function formatValue(value: unknown): string {
  if (value === null || value === undefined) return ''
  if (Array.isArray(value)) return value.map(formatValue).join(', ')
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

/** A field that holds a user id (a task's assignee, a comment's author). */
export function isPersonField(field: string): boolean {
  return field === 'assignee_id' || field === 'author_id' || field === 'user_id'
}

/** `due_date` → "Due date". */
export function fieldLabel(field: string): string {
  const words = field.replace(/_id$/, '').replaceAll('_', ' ')
  return words.charAt(0).toUpperCase() + words.slice(1)
}
