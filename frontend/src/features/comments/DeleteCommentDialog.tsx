import { useState } from 'react'
import { useCommentsDeleteMutation } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { CommentListItemOut } from '@/api/generated'
import { ErrorNote } from '@/components/ErrorNote'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'

/** How much of the comment the dialog quotes, so the user can tell which one it is. */
const QUOTE_MAX = 160

interface Props {
  /** The comment awaiting confirmation; the dialog is open while it is set. */
  comment: CommentListItemOut | null
  onClose: () => void
}

export function DeleteCommentDialog({ comment, onClose }: Props) {
  return (
    <Dialog open={comment !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        {/* Keyed so an earlier failure message never carries over to another comment. */}
        {comment && <DeleteCommentBody key={comment.id} comment={comment} onClose={onClose} />}
      </DialogContent>
    </Dialog>
  )
}

/** The start of the comment, cut at a word where it is long. */
function quote(body: string): string {
  if (body.length <= QUOTE_MAX) return body
  const cut = body.slice(0, QUOTE_MAX)
  return `${cut.slice(0, cut.lastIndexOf(' ') > 0 ? cut.lastIndexOf(' ') : QUOTE_MAX)}…`
}

/** Why the comment could not be deleted, in words. */
function deleteCommentError(err: unknown): string {
  const { status } = apiError(err)
  if (status === 404) return 'This comment no longer exists.'
  if (status === 403) return 'You can only delete your own comments.'
  return 'Something went wrong. Please try again.'
}

function DeleteCommentBody({
  comment,
  onClose,
}: {
  comment: CommentListItemOut
  onClose: () => void
}) {
  const [deleteComment, { isLoading }] = useCommentsDeleteMutation()
  const [error, setError] = useState<string | null>(null)

  const confirm = async () => {
    setError(null)
    try {
      await deleteComment({ commentsDeleteRequest: { comment_id: comment.id } }).unwrap()
      onClose()
    } catch (err) {
      setError(deleteCommentError(err))
    }
  }

  return (
    <>
      <DialogHeader>
        <DialogTitle>Delete this comment?</DialogTitle>
        <DialogDescription>
          {comment.author.name}&rsquo;s comment will be removed from the thread.
        </DialogDescription>
      </DialogHeader>
      <blockquote className="border-l-2 pl-3 break-words whitespace-pre-wrap text-muted-foreground">
        {quote(comment.body)}
      </blockquote>
      {error && <ErrorNote title={error} />}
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
