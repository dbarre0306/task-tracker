import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { toast } from 'sonner'
import { useTagsUpdateMutation } from '@/api/enhanced'
import { apiError, apiFieldError } from '@/api/errors'
import type { TagOut, TagsUpdateRequest } from '@/api/generated'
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
import { editTagSchema, type EditTagValues } from './schemas'

interface Props {
  /** The tag being edited; the dialog is open while it is set. */
  tag: TagOut | null
  onClose: () => void
}

export function EditTagDialog({ tag, onClose }: Props) {
  return (
    <Dialog open={tag !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        {tag && (
          <>
            <DialogHeader>
              <DialogTitle>Edit tag</DialogTitle>
              <DialogDescription>
                Changes show on every task that has the tag. An inactive tag stays on its tasks but
                is not offered for new ones.
              </DialogDescription>
            </DialogHeader>
            {/* Keyed so its form state starts fresh for each tag it is opened for. */}
            <EditTagForm key={tag.id} tag={tag} onDone={onClose} />
          </>
        )}
      </DialogContent>
    </Dialog>
  )
}

/** Only what differs from the tag; the server leaves the rest alone. */
function changedFields(tag: TagOut, values: EditTagValues): Partial<TagsUpdateRequest> {
  const changes: Partial<TagsUpdateRequest> = {}
  if (values.name !== tag.name) changes.name = values.name
  if (values.color !== tag.color) changes.color = values.color
  if (values.is_active !== tag.is_active) changes.is_active = values.is_active
  return changes
}

function EditTagForm({ tag, onDone }: { tag: TagOut; onDone: () => void }) {
  const [updateTag, { isLoading }] = useTagsUpdateMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const { register, handleSubmit, setError, control, formState } = useForm<EditTagValues>({
    resolver: zodResolver(editTagSchema),
    defaultValues: { name: tag.name, color: tag.color, is_active: tag.is_active },
  })
  const { errors } = formState
  const [name, color] = useWatch({ control, name: ['name', 'color'] })

  const onSubmit = async (values: EditTagValues) => {
    setFormError(null)
    const changes = changedFields(tag, values)
    if (Object.keys(changes).length === 0) return onDone()
    try {
      const { tag: saved } = await updateTag({
        tagsUpdateRequest: { tag_id: tag.id, ...changes },
      }).unwrap()
      onDone()
      toast.success(`Saved tag ${saved.name}`)
    } catch (err) {
      const { status, code } = apiError(err)
      const nameError = apiFieldError(err, 'name')
      if (nameError) {
        setError('name', { message: nameError })
      } else if (code === 'tag_name_taken') {
        setError('name', { message: 'That tag name is already taken.' })
      } else if (status === 429 || code === 'ratelimited') {
        setFormError('Too many attempts. Try again in a minute.')
      } else if (status === 404) {
        setFormError('This tag is no longer there. Close the dialog to refresh the list.')
      } else {
        setFormError('Something went wrong. Please try again.')
      }
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-4">
      {formError && <ErrorNote title="Couldn't save the tag">{formError}</ErrorNote>}
      <FormField
        id="tag-name"
        label="Name"
        autoComplete="off"
        error={errors.name?.message}
        {...register('name')}
      />
      <ColorPicker field={register('color')} />
      <label className="flex items-center gap-2.5 text-sm font-medium">
        <input
          type="checkbox"
          role="switch"
          className="size-4 accent-foreground"
          {...register('is_active')}
        />
        Active
      </label>
      <div className="flex items-center gap-3 text-sm text-muted-foreground">
        <span>Preview</span>
        <TagChip name={name.trim() || 'Tag name'} color={color} />
      </div>
      <DialogFooter>
        <Button type="button" variant="outline" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" disabled={isLoading}>
          {isLoading ? 'Saving…' : 'Save'}
        </Button>
      </DialogFooter>
    </form>
  )
}
