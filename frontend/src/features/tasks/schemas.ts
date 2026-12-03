import { z } from 'zod'
import type { Priority, TaskStatus } from '@/api/generated'

// Mirrors the backend's tasks.create rules (the server has the final say).
export const TITLE_MAX = 200

export const PRIORITIES: { value: Priority; label: string }[] = [
  { value: 'low', label: 'Low' },
  { value: 'medium', label: 'Medium' },
  { value: 'high', label: 'High' },
  { value: 'urgent', label: 'Urgent' },
]

export const STATUSES: { value: TaskStatus; label: string }[] = [
  { value: 'todo', label: 'To do' },
  { value: 'in_progress', label: 'In progress' },
  { value: 'done', label: 'Done' },
  { value: 'cancelled', label: 'Cancelled' },
]

export const createTaskSchema = z.object({
  title: z
    .string()
    .trim()
    .min(1, 'Title is required')
    .max(TITLE_MAX, `Title is at most ${TITLE_MAX} characters`),
  description: z.string(),
  priority: z.enum(['low', 'medium', 'high', 'urgent']),
  /** A user id, or '' for nobody. */
  assigneeId: z.string(),
  /** An ISO date (yyyy-mm-dd), or '' for none. */
  dueDate: z.union([z.literal(''), z.iso.date('Enter a valid date')]),
})
export type CreateTaskValues = z.infer<typeof createTaskSchema>

export const taskDefaults: CreateTaskValues = {
  title: '',
  description: '',
  priority: 'medium',
  assigneeId: '',
  dueDate: '',
}

// Mirrors the backend's tasks.update rules: the create fields plus the status.
export const editTaskSchema = createTaskSchema.extend({
  status: z.enum(['todo', 'in_progress', 'done', 'cancelled']),
})
export type EditTaskValues = z.infer<typeof editTaskSchema>
