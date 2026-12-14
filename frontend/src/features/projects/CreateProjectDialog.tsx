import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { useProjectsCreateMutation } from '@/api/enhanced'
import { apiError, apiFieldError } from '@/api/errors'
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
import { createProjectSchema, type CreateProjectValues } from './schemas'

interface Props {
  open: boolean
  teamId: string
  onOpenChange: (open: boolean) => void
}

export function CreateProjectDialog({ open, teamId, onOpenChange }: Props) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create project</DialogTitle>
          <DialogDescription>Give the project a name and a short ID, like API.</DialogDescription>
        </DialogHeader>
        {/* Rendered inside the content so its form state resets each time the dialog opens. */}
        <CreateProjectForm teamId={teamId} onDone={() => onOpenChange(false)} />
      </DialogContent>
    </Dialog>
  )
}

function CreateProjectForm({ teamId, onDone }: { teamId: string; onDone: () => void }) {
  const [createProject, { isLoading }] = useProjectsCreateMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const { register, handleSubmit, setValue, setError, formState } = useForm<CreateProjectValues>({
    resolver: zodResolver(createProjectSchema),
    defaultValues: { name: '', key: '' },
  })

  const { errors, isSubmitted } = formState

  // Capitalise as the user types; anything that is not a letter is left for validation to flag.
  const keyField = register('key', {
    onChange: (e: { target: HTMLInputElement }) => {
      const { value, selectionStart, selectionEnd } = e.target
      const upper = value.toUpperCase()
      if (upper === value) return
      setValue('key', upper, { shouldValidate: isSubmitted })
      e.target.setSelectionRange(selectionStart, selectionEnd)
    },
  })

  const onSubmit = async (values: CreateProjectValues) => {
    setFormError(null)
    try {
      const { project } = await createProject({
        projectsCreateRequest: { team_id: teamId, ...values },
      }).unwrap()
      onDone()
      toast.success(`Created ${project.name}`)
    } catch (err) {
      const { status, code } = apiError(err)
      const nameError = apiFieldError(err, 'name')
      const keyError = apiFieldError(err, 'key')
      if (nameError || keyError) {
        if (nameError) setError('name', { message: nameError })
        if (keyError) setError('key', { message: keyError })
      } else if (code === 'key_taken') {
        setError('key', { message: 'That project ID is already taken.' })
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
        id="project-name"
        label="Name"
        autoComplete="off"
        error={errors.name?.message}
        {...register('name')}
      />
      <FormField
        id="project-key"
        label="ID"
        autoComplete="off"
        error={errors.key?.message}
        {...keyField}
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
