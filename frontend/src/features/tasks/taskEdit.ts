import type { TaskDetailOut, TasksUpdateRequest } from '@/api/generated'
import type { EditTaskValues } from './schemas'

/** The fields of a `tasks.update` request that carry an edit (all but the id and version). */
export type TaskChanges = Omit<TasksUpdateRequest, 'task_id' | 'version'>

/** The task as the edit form's values: no assignee or due date is ''. */
export function toFormValues(task: TaskDetailOut): EditTaskValues {
  return {
    title: task.title,
    description: task.description,
    status: task.status,
    priority: task.priority,
    assigneeId: task.assignee?.id ?? '',
    dueDate: task.due_date ?? '',
  }
}

/** The form fields as the request names them. */
const REQUEST_FIELD: Record<keyof EditTaskValues, keyof TaskChanges> = {
  title: 'title',
  description: 'description',
  status: 'status',
  priority: 'priority',
  assigneeId: 'assignee_id',
  dueDate: 'due_date',
}

/** The form field a request field's server-side error belongs to. */
export const FORM_FIELD = Object.fromEntries(
  Object.entries(REQUEST_FIELD).map(([form, request]) => [request, form]),
) as Record<keyof TaskChanges, keyof EditTaskValues>

/** The names of the fields whose values differ between `a` and `b`. */
export function differingFields(a: EditTaskValues, b: EditTaskValues): (keyof EditTaskValues)[] {
  return (Object.keys(REQUEST_FIELD) as (keyof EditTaskValues)[]).filter((f) => a[f] !== b[f])
}

/**
 * Only what the user changed from the task they opened, so a save never resets a field they
 * left alone. An emptied assignee or due date is sent as null to clear it.
 */
export function changesFrom(opened: TaskDetailOut, values: EditTaskValues): TaskChanges {
  const changes: Record<string, unknown> = {}
  for (const field of differingFields(toFormValues(opened), values)) {
    changes[REQUEST_FIELD[field]] =
      values[field] === '' && isClearable(field) ? null : values[field]
  }
  return changes as TaskChanges
}

const isClearable = (field: keyof EditTaskValues) => field === 'assigneeId' || field === 'dueDate'
