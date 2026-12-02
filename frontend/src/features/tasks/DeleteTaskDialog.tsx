import { useState } from 'react'
import { toast } from 'sonner'
import { useTasksDeleteMutation } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { TaskOut } from '@/api/generated'

/** What the dialog needs of a task: a list row or a full task both fit. */
export type DeletableTask = Pick<TaskOut, 'id' | 'key' | 'title'>
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'

interface Props {
  /** The task awaiting confirmation; the dialog is open while it is set. */
  task: DeletableTask | null
  onClose: () => void
}

export function DeleteTaskDialog({ task, onClose }: Props) {
  return (
    <Dialog open={task !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        {/* Keyed so an earlier failure message never carries over to another task. */}
        {task && <DeleteTaskBody key={task.id} task={task} onClose={onClose} />}
      </DialogContent>
    </Dialog>
  )
}

function DeleteTaskBody({ task, onClose }: { task: DeletableTask; onClose: () => void }) {
  const [deleteTask, { isLoading }] = useTasksDeleteMutation()
  const [error, setError] = useState<string | null>(null)

  const confirm = async () => {
    setError(null)
    try {
      await deleteTask({ tasksDeleteRequest: { task_id: task.id } }).unwrap()
      onClose()
      toast.success(`Deleted ${task.key}`)
    } catch (err) {
      setError(deleteFailureMessage(apiError(err)))
    }
  }

  return (
    <>
      <DialogHeader>
        <DialogTitle>
          Delete {task.key}: {task.title}?
        </DialogTitle>
        <DialogDescription>
          Deleted tasks are removed from the list. They are not permanently deleted and can be
          recovered later if needed.
        </DialogDescription>
      </DialogHeader>
      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      <DialogFooter>
        <Button type="button" variant="outline" onClick={onClose}>
          Cancel
        </Button>
        <Button
          type="button"
          variant="destructive"
          disabled={isLoading}
          onClick={() => void confirm()}
        >
          {isLoading ? 'Deleting…' : 'Delete'}
        </Button>
      </DialogFooter>
    </>
  )
}

function deleteFailureMessage({ status, code }: { status?: number; code?: string }): string {
  if (code === 'not_found') return 'This task no longer exists.'
  if (code === 'permission_denied') return "You don't have permission to delete tasks."
  if (status === 429 || code === 'ratelimited') return 'Too many attempts. Try again in a minute.'
  return 'Something went wrong. Please try again.'
}
