import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { useUsersCreateMutation } from '@/api/enhanced'
import { apiError, apiFieldError } from '@/api/errors'
import { ErrorNote } from '@/components/ErrorNote'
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
import { MAX_PEOPLE_PER_WORKSPACE, createPersonSchema, type CreatePersonValues } from './schemas'

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
}

/** Add someone to the workspace by name; they sign in with the creator's password. */
export function CreatePersonDialog({ open, onOpenChange }: Props) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create person</DialogTitle>
          <DialogDescription>
            Their sign-in email is made from their name, and they sign in with your password. Add
            them to a team from its Members page.
          </DialogDescription>
        </DialogHeader>
        {/* Rendered inside the content so its form state resets each time the dialog opens. */}
        <CreatePersonForm onDone={() => onOpenChange(false)} />
      </DialogContent>
    </Dialog>
  )
}

function CreatePersonForm({ onDone }: { onDone: () => void }) {
  const [createPerson, { isLoading }] = useUsersCreateMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<CreatePersonValues>({
    resolver: zodResolver(createPersonSchema),
    defaultValues: { fullName: '' },
  })

  const onSubmit = async ({ fullName }: CreatePersonValues) => {
    setFormError(null)
    try {
      const { user } = await createPerson({
        usersCreateRequest: { full_name: fullName },
      }).unwrap()
      onDone()
      toast.success(`Created ${user.full_name}`, {
        description: `They sign in as ${user.email} with your password.`,
      })
    } catch (err) {
      const nameError = apiFieldError(err, 'full_name')
      if (nameError) setError('fullName', { message: nameError })
      else setFormError(createPersonMessage(apiError(err)))
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-4">
      {formError && <ErrorNote title="Couldn't create the person">{formError}</ErrorNote>}
      <FormField
        id="person-name"
        label="Name"
        autoComplete="off"
        error={errors.fullName?.message}
        {...register('fullName')}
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

function createPersonMessage({ status, code }: { status?: number; code?: string }): string {
  if (code === 'people_limit_reached') {
    return `A workspace can have at most ${MAX_PEOPLE_PER_WORKSPACE} people.`
  }
  if (code === 'permission_denied') return 'Only team owners can create people.'
  if (status === 429 || code === 'ratelimited') return 'Too many attempts. Try again in a minute.'
  return 'Something went wrong. Please try again.'
}
