import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { toast } from 'sonner'
import { useTagsCreateMutation } from '@/api/enhanced'
import { apiError, apiFieldError } from '@/api/errors'
import { ErrorNote } from '@/components/ErrorNote'
import { FormField } from '@/components/forms/FormField'
import { TagChip } from '@/components/TagChip'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { ColorPicker } from './ColorPicker'
import { MAX_TAGS_PER_TEAM, createTagSchema, type CreateTagValues } from './schemas'

interface Props {
  open: boolean
  teamId: string
  onOpenChange: (open: boolean) => void
}

export function CreateTagDialog({ open, teamId, onOpenChange }: Props) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create tag</DialogTitle>
          <DialogDescription>Tags are shared by every project in the team.</DialogDescription>
        </DialogHeader>
        {/* Rendered inside the content so its form state resets each time the dialog opens. */}
        <CreateTagForm teamId={teamId} onDone={() => onOpenChange(false)} />
      </DialogContent>
    </Dialog>
  )
}

function CreateTagForm({ teamId, onDone }: { teamId: string; onDone: () => void }) {
  const [createTag, { isLoading }] = useTagsCreateMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const { register, handleSubmit, setError, control, formState } = useForm<CreateTagValues>({
    resolver: zodResolver(createTagSchema),
    defaultValues: { name: '', color: 'gray' },
  })
  const { errors } = formState
  const [name, color] = useWatch({ control, name: ['name', 'color'] })

  const onSubmit = async (values: CreateTagValues) => {
    setFormError(null)
    try {
      const { tag } = await createTag({
        tagsCreateRequest: { team_id: teamId, ...values },
      }).unwrap()
      onDone()
      toast.success(`Created tag ${tag.name}`)
    } catch (err) {
      const { status, code } = apiError(err)
      const nameError = apiFieldError(err, 'name')
      if (nameError) {
        setError('name', { message: nameError })
      } else if (code === 'tag_name_taken') {
        setError('name', { message: 'That tag name is already taken.' })
      } else if (code === 'tag_limit_reached') {
        setFormError(`The team already has ${MAX_TAGS_PER_TEAM} tags, inactive ones included.`)
      } else if (status === 429 || code === 'ratelimited') {
        setFormError('Too many attempts. Try again in a minute.')
      } else {
        setFormError('Something went wrong. Please try again.')
      }
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-4">
      {formError && <ErrorNote title="Couldn't create the tag">{formError}</ErrorNote>}
      <FormField
        id="tag-name"
        label="Name"
        autoComplete="off"
        error={errors.name?.message}
        {...register('name')}
      />
      <ColorPicker field={register('color')} />
      <div className="flex items-center gap-3 text-sm text-muted-foreground">
        <span>Preview</span>
        <TagChip name={name.trim() || 'Tag name'} color={color} />
      </div>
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
