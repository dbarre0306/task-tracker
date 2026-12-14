import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { useTeamsListMembersQuery, useTasksUpdateMutation } from '@/api/enhanced'
import { apiError, apiFieldErrors } from '@/api/errors'
import type { TaskDetailOut } from '@/api/generated'
import { ErrorNote } from '@/components/ErrorNote'
import { FormField } from '@/components/forms/FormField'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { selectClass } from './formStyles'
import { editTaskSchema, PRIORITIES, STATUSES, type EditTaskValues } from './schemas'
import { TaskConflictDialog } from './TaskConflictDialog'
import { changesFrom, FORM_FIELD, toFormValues, type TaskChanges } from './taskEdit'
import { wipLimitMessage } from './wipLimit'
import { WipLimitHelpLink } from './WipLimitHelpLink'

const WIP_ERROR_ID = 'edit-wip-error'

/** The ids of the messages that describe a field right now, for `aria-describedby`. */
function describedBy(...ids: (string | false | null | undefined)[]): string | undefined {
  return ids.filter(Boolean).join(' ') || undefined
}

interface Props {
  /** The task as it was when the user started editing; its version guards the save. */
  task: TaskDetailOut
  teamId: string
  /** Fetches the task as it now is, after someone else changed it. */
  reload: () => Promise<TaskDetailOut>
  /** Leaves edit mode: after a save, a cancel or discarding the user's changes. */
  onDone: () => void
}

/** A conflict: the task as someone else saved it, and the values the user tried to save. */
interface Conflict {
  theirs: TaskDetailOut
  mine: EditTaskValues
}

export function EditTaskForm({ task, teamId, reload, onDone }: Props) {
  const [updateTask, { isLoading }] = useTasksUpdateMutation()
  const { data: membersData } = useTeamsListMembersQuery({ teamId })
  const [formError, setFormError] = useState<string | null>(null)
  // Why the server would not put the task in progress; shown under Status and Assignee.
  const [wipError, setWipError] = useState<string | null>(null)
  const [conflict, setConflict] = useState<Conflict | null>(null)
  const { register, handleSubmit, setError, formState } = useForm<EditTaskValues>({
    resolver: zodResolver(editTaskSchema),
    defaultValues: toFormValues(task),
  })
  const { errors } = formState
  const members = membersData?.members ?? []
  const assignees = members.filter((m) => m.role !== 'viewer')
  // The current assignee stays selectable even if they are now a viewer or have left the team.
  const keptAssignee =
    task.assignee && !assignees.some((m) => m.user_id === task.assignee?.id) ? task.assignee : null
  const nameOf = (userId: string) =>
    members.find((m) => m.user_id === userId)?.full_name ??
    (task.assignee?.id === userId ? task.assignee.name : 'Unknown member')

  const save = async (values: EditTaskValues, version: number) => {
    const changes: TaskChanges = changesFrom(task, values)
    if (Object.keys(changes).length === 0) {
      onDone()
      return
    }
    setFormError(null)
    setWipError(null)
    try {
      await updateTask({
        tasksUpdateRequest: { task_id: task.id, version, ...changes },
      }).unwrap()
      setConflict(null)
      onDone()
      toast.success(`Saved ${task.key}`)
    } catch (err) {
      setConflict(null)
      await showFailure(err, values)
    }
  }

  const showFailure = async (err: unknown, values: EditTaskValues) => {
    const { status, code } = apiError(err)
    const fields = apiFieldErrors(err).filter((f) => f.field in FORM_FIELD)
    const overLimit = wipLimitMessage(err)
    if (code === 'task_version_conflict') {
      try {
        setConflict({ theirs: await reload(), mine: values })
      } catch {
        setFormError('Someone else changed this task, and it could not be reloaded.')
      }
    } else if (fields.length > 0) {
      for (const f of fields) {
        setError(FORM_FIELD[f.field as keyof typeof FORM_FIELD], { message: f.message })
      }
    } else if (overLimit) {
      // The form stays open with the edit, so it can be saved once the assignee has room.
      setWipError(overLimit)
    } else if (code === 'invalid_assignee') {
      setError('assigneeId', { message: 'Choose a contributor or owner of this team.' })
    } else if (status === 404) {
      setFormError('This task no longer exists.')
    } else if (status === 403) {
      setFormError('You no longer have permission to edit this task.')
    } else {
      setFormError('Something went wrong. Please try again.')
    }
  }

  return (
    <form
      onSubmit={handleSubmit((values) => save(values, task.version))}
      noValidate
      aria-label={`Edit ${task.key}`}
      className="flex flex-col gap-4"
    >
      {formError && <ErrorNote title={formError} />}
      <FormField
        id="edit-title"
        label="Title"
        autoComplete="off"
        error={errors.title?.message}
        {...register('title')}
      />
      <div className="grid grid-cols-2 gap-4">
        <div className="flex flex-col gap-2">
          <Label htmlFor="edit-status">Status</Label>
          <select
            id="edit-status"
            aria-describedby={wipError ? WIP_ERROR_ID : undefined}
            className={selectClass}
            {...register('status')}
          >
            {STATUSES.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="edit-priority">Priority</Label>
          <select id="edit-priority" className={selectClass} {...register('priority')}>
            {PRIORITIES.map((p) => (
              <option key={p.value} value={p.value}>
                {p.label}
              </option>
            ))}
          </select>
        </div>
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="edit-assignee">Assignee</Label>
        <select
          id="edit-assignee"
          aria-invalid={!!errors.assigneeId}
          aria-describedby={describedBy(
            errors.assigneeId && 'edit-assignee-error',
            wipError && WIP_ERROR_ID,
          )}
          className={selectClass}
          {...register('assigneeId')}
        >
          <option value="">Unassigned</option>
          {keptAssignee && <option value={keptAssignee.id}>{keptAssignee.name}</option>}
          {assignees.map((m) => (
            <option key={m.user_id} value={m.user_id}>
              {m.full_name}
            </option>
          ))}
        </select>
        {errors.assigneeId && (
          <p id="edit-assignee-error" role="alert" className="text-sm text-destructive">
            {errors.assigneeId.message}
          </p>
        )}
      </div>
      {wipError && (
        <ErrorNote id={WIP_ERROR_ID} title="Over the WIP limit">
          {wipError} <WipLimitHelpLink />
        </ErrorNote>
      )}
      <FormField
        id="edit-due-date"
        label="Due date"
        type="date"
        error={errors.dueDate?.message}
        {...register('dueDate')}
      />
      <div className="flex flex-col gap-2">
        <Label htmlFor="edit-description">Description</Label>
        <textarea
          id="edit-description"
          rows={6}
          className={`${selectClass} h-auto py-1.5`}
          {...register('description')}
        />
      </div>
      <div className="flex justify-end gap-2">
        <Button type="button" variant="outline" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" disabled={isLoading}>
          {isLoading ? 'Saving…' : 'Save'}
        </Button>
      </div>
      <TaskConflictDialog
        theirs={conflict?.theirs ?? null}
        mine={conflict?.mine ?? toFormValues(task)}
        nameOf={nameOf}
        overwriting={isLoading}
        onCancel={() => setConflict(null)}
        onDiscard={() => {
          setConflict(null)
          onDone()
        }}
        onOverwrite={() => conflict && void save(conflict.mine, conflict.theirs.version)}
      />
    </form>
  )
}
