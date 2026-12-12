import { zodResolver } from '@hookform/resolvers/zod'
import { useState, type KeyboardEvent } from 'react'
import { useForm } from 'react-hook-form'
import { useCommentsAddMutation } from '@/api/enhanced'
import { apiError, apiFieldErrors } from '@/api/errors'
import { ErrorNote } from '@/components/ErrorNote'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { selectClass } from '@/features/tasks/formStyles'
import { commentSchema, type CommentValues } from './schemas'

const FIELD_ID = 'comment-body'

/** Why the comment was refused, in words. */
function addCommentError(err: unknown): string {
  const { status } = apiError(err)
  if (status === 404) return 'This task no longer exists.'
  if (status === 403) return 'You no longer have permission to comment on this task.'
  return 'Something went wrong. Please try again.'
}

/** Ctrl+Enter (⌘+Enter on a Mac) sends the comment, as in most comment boxes. */
function isSendShortcut(e: KeyboardEvent): boolean {
  return e.key === 'Enter' && (e.metaKey || e.ctrlKey)
}

/** A box to write a comment on the task; a sent comment joins the thread and empties the box. */
export function CommentComposer({ taskId }: { taskId: string }) {
  const [addComment, { isLoading }] = useCommentsAddMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const { register, handleSubmit, setError, reset, formState } = useForm<CommentValues>({
    resolver: zodResolver(commentSchema),
    defaultValues: { body: '' },
  })
  const error = formState.errors.body?.message

  const send = async ({ body }: CommentValues) => {
    setFormError(null)
    try {
      await addComment({ commentsAddRequest: { task_id: taskId, body } }).unwrap()
      reset()
    } catch (err) {
      const field = apiFieldErrors(err).find((f) => f.field === 'body')
      if (field) setError('body', { message: field.message })
      else setFormError(addCommentError(err))
    }
  }
  const submit = handleSubmit(send)

  return (
    <form onSubmit={submit} noValidate aria-label="Add a comment" className="flex flex-col gap-2">
      {/* The section's "Comments" heading says what the box is for; the label is for readers. */}
      <Label htmlFor={FIELD_ID} className="sr-only">
        Add a comment
      </Label>
      <textarea
        id={FIELD_ID}
        rows={3}
        placeholder="Write a comment…"
        aria-invalid={!!error}
        aria-describedby={error ? `${FIELD_ID}-error` : undefined}
        className={`${selectClass} h-auto py-1.5`}
        onKeyDown={(e) => {
          if (isSendShortcut(e)) {
            e.preventDefault()
            void submit()
          }
        }}
        {...register('body')}
      />
      {error && (
        <p id={`${FIELD_ID}-error`} role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}
      {formError && <ErrorNote title={formError} />}
      <div className="flex justify-end">
        <Button type="submit" disabled={isLoading}>
          {isLoading ? 'Sending…' : 'Comment'}
        </Button>
      </div>
    </form>
  )
}
