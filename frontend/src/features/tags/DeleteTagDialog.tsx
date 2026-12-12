import { useState } from 'react'
import { toast } from 'sonner'
import { useTagsDeleteMutation } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { TagListItemOut } from '@/api/generated'
import { ErrorNote } from '@/components/ErrorNote'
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

interface Props {
  /** The tag awaiting confirmation; the dialog is open while it is set. */
  tag: TagListItemOut | null
  onClose: () => void
}

export function DeleteTagDialog({ tag, onClose }: Props) {
  return (
    <Dialog open={tag !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        {/* Keyed so an earlier failure message never carries over to another tag. */}
        {tag && <DeleteTagBody key={tag.id} tag={tag} onClose={onClose} />}
      </DialogContent>
    </Dialog>
  )
}

/** What deleting takes with it: the tag on this many tasks, in words. */
function consequence(taskCount: number): string {
  if (taskCount === 0) return 'No tasks have it.'
  if (taskCount === 1) return 'It will be removed from 1 task.'
  return `It will be removed from ${taskCount} tasks.`
}

function DeleteTagBody({ tag, onClose }: { tag: TagListItemOut; onClose: () => void }) {
  const [deleteTag, { isLoading }] = useTagsDeleteMutation()
  const [error, setError] = useState<string | null>(null)

  const confirm = async () => {
    setError(null)
    try {
      await deleteTag({ tagsDeleteRequest: { tag_id: tag.id } }).unwrap()
      onClose()
      toast.success(`Deleted tag ${tag.name}`)
    } catch (err) {
      setError(deleteFailureMessage(apiError(err)))
    }
  }

  return (
    <>
      <DialogHeader>
        <DialogTitle>Delete tag {tag.name}?</DialogTitle>
        <DialogDescription>{consequence(tag.task_count)} This can't be undone.</DialogDescription>
      </DialogHeader>
      <div>
        <TagChip name={tag.name} color={tag.color} inactive={!tag.is_active} />
      </div>
      {error && <ErrorNote title="Couldn't delete the tag">{error}</ErrorNote>}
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
  if (code === 'not_found') return 'This tag no longer exists.'
  if (code === 'permission_denied') return "You don't have permission to delete tags."
  if (status === 429 || code === 'ratelimited') return 'Too many attempts. Try again in a minute.'
  return 'Something went wrong. Please try again.'
}
