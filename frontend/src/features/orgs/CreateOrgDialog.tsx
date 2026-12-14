import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useNavigate } from 'react-router'
import { toast } from 'sonner'
import { useOrgsCreateMutation } from '@/api/enhanced'
import { apiError } from '@/api/errors'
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
import { setCurrentOrgSlug } from '@/ui/uiSlice'
import { createOrgSchema, type CreateOrgValues } from './schemas'
import { slugify } from './slug'

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function CreateOrgDialog({ open, onOpenChange }: Props) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create organization</DialogTitle>
          <DialogDescription>Organizations group projects and members.</DialogDescription>
        </DialogHeader>
        {/* Rendered inside the content so its form state resets each time the dialog opens. */}
        <CreateOrgForm onDone={() => onOpenChange(false)} />
      </DialogContent>
    </Dialog>
  )
}

function CreateOrgForm({ onDone }: { onDone: () => void }) {
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const [createOrg, { isLoading }] = useOrgsCreateMutation()
  const [formError, setFormError] = useState<string | null>(null)
  // Once the user edits the slug by hand, stop deriving it from the name.
  const [slugEdited, setSlugEdited] = useState(false)
  const {
    register,
    handleSubmit,
    setError,
    setValue,
    formState: { errors },
  } = useForm<CreateOrgValues>({
    resolver: zodResolver(createOrgSchema),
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

  const onSubmit = async (values: CreateOrgValues) => {
    setFormError(null)
    try {
      const { org } = await createOrg({ orgsCreateRequest: values }).unwrap()
      dispatch(setCurrentOrgSlug(org.slug))
      onDone()
      void navigate(`/orgs/${org.slug}/projects`)
      toast.success(`Created ${org.name}`)
    } catch (err) {
      const { status, code } = apiError(err)
      if (code === 'slug_taken') {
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
        id="org-name"
        label="Name"
        autoComplete="off"
        error={errors.name?.message}
        {...nameField}
      />
      <FormField
        id="org-slug"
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
