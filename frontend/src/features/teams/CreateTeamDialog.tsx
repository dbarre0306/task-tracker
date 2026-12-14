import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useNavigate } from 'react-router'
import { toast } from 'sonner'
import { useTeamsCreateMutation } from '@/api/enhanced'
import { apiError, apiFieldError } from '@/api/errors'
import { useAppDispatch } from '@/app/store'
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
import { setCurrentTeamSlug } from '@/ui/uiSlice'
import { createTeamSchema, type CreateTeamValues } from './schemas'
import { slugify } from './slug'

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function CreateTeamDialog({ open, onOpenChange }: Props) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create team</DialogTitle>
          <DialogDescription>Teams group projects and members.</DialogDescription>
        </DialogHeader>
        {/* Rendered inside the content so its form state resets each time the dialog opens. */}
        <CreateTeamForm onDone={() => onOpenChange(false)} />
      </DialogContent>
    </Dialog>
  )
}

function CreateTeamForm({ onDone }: { onDone: () => void }) {
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const [createTeam, { isLoading }] = useTeamsCreateMutation()
  const [formError, setFormError] = useState<string | null>(null)
  // Once the user edits the slug by hand, stop deriving it from the name.
  const [slugEdited, setSlugEdited] = useState(false)
  const {
    register,
    handleSubmit,
    setError,
    setValue,
    formState: { errors },
  } = useForm<CreateTeamValues>({
    resolver: zodResolver(createTeamSchema),
    defaultValues: { name: '', slug: '' },
  })

  const nameField = register('name', {
    onChange: (e: { target: { value: string } }) => {
      if (!slugEdited) setValue('slug', slugify(e.target.value))
    },
  })
  const slugField = register('slug', {
    onChange: () => {
      setSlugEdited(true)
    },
  })

  const onSubmit = async (values: CreateTeamValues) => {
    setFormError(null)
    try {
      const { team } = await createTeam({ teamsCreateRequest: values }).unwrap()
      dispatch(setCurrentTeamSlug(team.slug))
      onDone()
      void navigate(`/teams/${team.slug}/projects`)
      toast.success(`Created ${team.name}`)
    } catch (err) {
      const { status, code } = apiError(err)
      const nameError = apiFieldError(err, 'name')
      const slugError = apiFieldError(err, 'slug')
      if (nameError || slugError) {
        if (nameError) setError('name', { message: nameError })
        if (slugError) setError('slug', { message: slugError })
      } else if (code === 'slug_taken') {
        setError('slug', { message: 'Slug is already taken' })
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
        id="team-name"
        label="Name"
        autoComplete="off"
        error={errors.name?.message}
        {...nameField}
      />
      <FormField
        id="team-slug"
        label="Slug"
        autoComplete="off"
        error={errors.slug?.message}
        {...slugField}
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
