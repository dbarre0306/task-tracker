import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { useOrgsListMembersQuery, useTasksCreateMutation } from '@/api/enhanced'
import { apiError, apiFieldErrors } from '@/api/errors'
import { FormField } from '@/components/forms/FormField'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Label } from '@/components/ui/label'
import { createTaskSchema, PRIORITIES, taskDefaults, type CreateTaskValues } from './schemas'

interface Props {
  open: boolean
  orgId: string
  projectId: string
  onOpenChange: (open: boolean) => void
}

export function CreateTaskDialog({ open, orgId, projectId, onOpenChange }: Props) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create task</DialogTitle>
          <DialogDescription>Give the task a title; everything else is optional.</DialogDescription>
        </DialogHeader>
        {/* Rendered inside the content so its form state resets each time the dialog opens. */}
        <CreateTaskForm orgId={orgId} projectId={projectId} onDone={() => onOpenChange(false)} />
      </DialogContent>
    </Dialog>
  )
}

const FIELD_NAMES: Record<string, keyof CreateTaskValues> = {
  title: 'title',
  description: 'description',
  priority: 'priority',
  assignee_id: 'assigneeId',
  due_date: 'dueDate',
}

const selectClass =
  'h-8 w-full rounded-lg border border-input bg-transparent px-2.5 text-sm outline-none ' +
  'focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50'

function CreateTaskForm({
  orgId,
  projectId,
  onDone,
}: {
  orgId: string
  projectId: string
  onDone: () => void
}) {
  const [createTask, { isLoading }] = useTasksCreateMutation()
  const { data: membersData } = useOrgsListMembersQuery({ orgId })
  const assignees = membersData?.members.filter((m) => m.role !== 'viewer') ?? []
  const [formError, setFormError] = useState<string | null>(null)
  const { register, handleSubmit, setError, formState } = useForm<CreateTaskValues>({
    resolver: zodResolver(createTaskSchema),
    defaultValues: taskDefaults,
  })
  const { errors } = formState

  const onSubmit = async (values: CreateTaskValues) => {
    setFormError(null)
    try {
      const { task } = await createTask({
        tasksCreateRequest: {
          project_id: projectId,
          title: values.title,
          description: values.description,
          priority: values.priority,
          assignee_id: values.assigneeId || null,
          due_date: values.dueDate || null,
        },
      }).unwrap()
      onDone()
      toast.success(`Created ${task.key}`)
    } catch (err) {
      const { status, code } = apiError(err)
      const fields = apiFieldErrors(err).filter((f) => f.field in FIELD_NAMES)
      if (fields.length > 0) {
        for (const f of fields) setError(FIELD_NAMES[f.field], { message: f.message })
      } else if (code === 'invalid_assignee') {
        setError('assigneeId', { message: 'Choose a contributor or owner of this organization.' })
      } else if (status === 429 || code === 'ratelimited') {
        setFormError('Too many attempts. Try again in a minute.')
      } else {
        setFormError('Something went wrong. Please try again.')
      }
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-4">
      {formError && (
        <p role="alert" className="text-sm text-destructive">
          {formError}
        </p>
      )}
      <FormField
        id="task-title"
        label="Title"
        autoComplete="off"
        error={errors.title?.message}
        {...register('title')}
      />
      <div className="flex flex-col gap-2">
        <Label htmlFor="task-description">Description</Label>
        <textarea
          id="task-description"
          rows={3}
          aria-invalid={!!errors.description}
          aria-describedby={errors.description ? 'task-description-error' : undefined}
          className={`${selectClass} h-auto py-1.5`}
          {...register('description')}
        />
        {errors.description && (
          <p id="task-description-error" role="alert" className="text-sm text-destructive">
            {errors.description.message}
          </p>
        )}
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="task-priority">Priority</Label>
        <select
          id="task-priority"
          aria-invalid={!!errors.priority}
          aria-describedby={errors.priority ? 'task-priority-error' : undefined}
          className={selectClass}
          {...register('priority')}
        >
          {PRIORITIES.map((p) => (
            <option key={p.value} value={p.value}>
              {p.label}
            </option>
          ))}
        </select>
        {errors.priority && (
          <p id="task-priority-error" role="alert" className="text-sm text-destructive">
            {errors.priority.message}
          </p>
        )}
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="task-assignee">Assignee</Label>
        <select
          id="task-assignee"
          aria-invalid={!!errors.assigneeId}
          aria-describedby={errors.assigneeId ? 'task-assignee-error' : undefined}
          className={selectClass}
          {...register('assigneeId')}
        >
          <option value="">Unassigned</option>
          {assignees.map((m) => (
            <option key={m.user_id} value={m.user_id}>
              {m.full_name}
            </option>
          ))}
        </select>
        {errors.assigneeId && (
          <p id="task-assignee-error" role="alert" className="text-sm text-destructive">
            {errors.assigneeId.message}
          </p>
        )}
      </div>
      <FormField
        id="task-due-date"
        label="Due date"
        type="date"
        error={errors.dueDate?.message}
        {...register('dueDate')}
      />
      <DialogFooter>
        <Button type="button" variant="outline" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" disabled={isLoading}>
          {isLoading ? 'Creating…' : 'Create'}
        </Button>
      </DialogFooter>
    </form>
  )
}
