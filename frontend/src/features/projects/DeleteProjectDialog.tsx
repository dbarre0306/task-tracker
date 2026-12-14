import { useState } from 'react'
import { toast } from 'sonner'
import { useProjectsDeleteMutation } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { ProjectOut } from '@/api/generated'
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
  /** The project awaiting confirmation; the dialog is open while it is set. */
  project: ProjectOut | null
  onClose: () => void
}

export function DeleteProjectDialog({ project, onClose }: Props) {
  return (
    <Dialog open={project !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        {/* Keyed so an earlier failure message never carries over to another project. */}
        {project && <DeleteProjectBody key={project.id} project={project} onClose={onClose} />}
      </DialogContent>
    </Dialog>
  )
}

function DeleteProjectBody({ project, onClose }: { project: ProjectOut; onClose: () => void }) {
  const [deleteProject, { isLoading }] = useProjectsDeleteMutation()
  const [error, setError] = useState<string | null>(null)

  const confirm = async () => {
    setError(null)
    try {
      await deleteProject({
        projectsDeleteRequest: { team_id: project.team_id, key: project.key },
      }).unwrap()
      onClose()
      toast.success(`Deleted ${project.name}`)
    } catch (err) {
      setError(deleteFailureMessage(apiError(err)))
    }
  }

  return (
    <>
      <DialogHeader>
        <DialogTitle>
          Delete {project.name} ({project.key})?
        </DialogTitle>
        <DialogDescription>
          Deleted projects are removed from the list. They are not permanently deleted and can be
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
  if (code === 'not_found') return 'This project no longer exists.'
  if (code === 'permission_denied') return "You don't have permission to delete projects."
  if (status === 429 || code === 'ratelimited') return 'Too many attempts. Try again in a minute.'
  return 'Something went wrong. Please try again.'
}
