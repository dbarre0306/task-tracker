import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { useProjectsRenameMutation } from '@/api/enhanced'
import { apiError, apiFieldError } from '@/api/errors'
import type { ProjectOut } from '@/api/generated'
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
import { renameProjectSchema, type RenameProjectValues } from './schemas'

interface Props {
  /** The project being renamed; the dialog is open while it is set. */
  project: ProjectOut | null
  onClose: () => void
}

export function RenameProjectDialog({ project, onClose }: Props) {
  return (
    <Dialog open={project !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        {project && (
          <>
            <DialogHeader>
              <DialogTitle>Rename project</DialogTitle>
              <DialogDescription>
                The key {project.key} stays the same; only the name changes.
              </DialogDescription>
            </DialogHeader>
            {/* Keyed so its form state starts fresh for each project it is opened for. */}
            <RenameProjectForm key={project.id} project={project} onDone={onClose} />
          </>
        )}
      </DialogContent>
    </Dialog>
  )
}

function RenameProjectForm({ project, onDone }: { project: ProjectOut; onDone: () => void }) {
  const [renameProject, { isLoading }] = useProjectsRenameMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<RenameProjectValues>({
    resolver: zodResolver(renameProjectSchema),
    defaultValues: { name: project.name },
  })

  const onSubmit = async ({ name }: RenameProjectValues) => {
    setFormError(null)
    try {
      await renameProject({
        projectsRenameRequest: { team_id: project.team_id, key: project.key, name },
      }).unwrap()
      onDone()
      toast.success(`Renamed ${project.key} to ${name}`)
    } catch (err) {
      const nameError = apiFieldError(err, 'name')
      if (nameError) setError('name', { message: nameError })
      else setFormError(renameFailureMessage(apiError(err)))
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
        id="rename-project-name"
        label="Name"
        autoComplete="off"
        error={errors.name?.message}
        {...register('name')}
      />
      <DialogFooter>
        <Button type="button" variant="outline" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" disabled={isLoading}>
          {isLoading ? 'Renaming…' : 'Rename'}
        </Button>
      </DialogFooter>
    </form>
  )
}

function renameFailureMessage({ status, code }: { status?: number; code?: string }): string {
  if (code === 'not_found') return 'This project no longer exists.'
  if (code === 'permission_denied') return "You don't have permission to rename projects."
  if (status === 429 || code === 'ratelimited') return 'Too many attempts. Try again in a minute.'
  return 'Something went wrong. Please try again.'
}
