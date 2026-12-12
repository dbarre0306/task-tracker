import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { toast } from 'sonner'
import { useTagsCreateMutation } from '@/api/enhanced'
import { apiError } from '@/api/errors'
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
import { MAX_TAGS_PER_ORG, createTagSchema, type CreateTagValues } from './schemas'

interface Props {
  open: boolean
  orgId: string
  onOpenChange: (open: boolean) => void
}

export function CreateTagDialog({ open, orgId, onOpenChange }: Props) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create tag</DialogTitle>
          <DialogDescription>
            Tags are shared by every project in the organization.
          </DialogDescription>
        </DialogHeader>
        {/* Rendered inside the content so its form state resets each time the dialog opens. */}
        <CreateTagForm orgId={orgId} onDone={() => onOpenChange(false)} />
      </DialogContent>
    </Dialog>
  )
}

function CreateTagForm({ orgId, onDone }: { orgId: string; onDone: () => void }) {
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
      const { tag } = await createTag({ tagsCreateRequest: { org_id: orgId, ...values } }).unwrap()
      onDone()
      toast.success(`Created tag ${tag.name}`)
    } catch (err) {
      const { status, code } = apiError(err)
      if (code === 'tag_name_taken') {
        setError('name', { message: 'That tag name is already taken.' })
      } else if (code === 'tag_limit_reached') {
        setFormError(
          `The organization already has ${MAX_TAGS_PER_ORG} tags, inactive ones included.`,
        )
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
