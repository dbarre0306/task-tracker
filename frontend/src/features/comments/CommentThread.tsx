import { useState } from 'react'
import { useCommentsListQuery } from '@/api/enhanced'
import type { CommentListItemOut } from '@/api/generated'
import { ErrorNote } from '@/components/ErrorNote'
import { tintFor } from '@/components/keyTint'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'
import { initials } from './initials'

/** How many comments a sheet opens with, and how many more each "Show earlier" adds. */
export const COMMENT_PAGE = 20
/** The most the server sends at once (`comments.list`'s `limit`). */
const COMMENT_LIMIT_MAX = 500

/** When a comment was written, as the reader's locale writes a date and time. */
function writtenAt(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

/** The task's comments, oldest first, the latest at the bottom just above the composer. */
export function CommentThread({ taskId }: { taskId: string }) {
  const [limit, setLimit] = useState(COMMENT_PAGE)
  // `data` keeps the last thread while a longer one loads, so "Show earlier" doesn't blank it.
  const { data, isLoading, isFetching, isError } = useCommentsListQuery({ taskId, limit })

  if (isLoading) return <Skeleton className="h-12 w-full" />
  if (isError && !data) return <ErrorNote title="Could not load the comments" />
  const comments = data?.comments ?? []
  if (comments.length === 0) return <p className="text-muted-foreground">No comments yet.</p>

  return (
    <div className="flex flex-col gap-4">
      {data?.has_more && limit < COMMENT_LIMIT_MAX && (
        <Button
          variant="ghost"
          size="sm"
          className="self-start"
          disabled={isFetching}
          onClick={() => setLimit((l) => Math.min(l + COMMENT_PAGE, COMMENT_LIMIT_MAX))}
        >
          {isFetching ? 'Loading…' : 'Show earlier comments'}
        </Button>
      )}
      <ol aria-label="Comments" className="flex flex-col gap-4">
        {comments.map((c) => (
          <Comment key={c.id} comment={c} />
        ))}
      </ol>
    </div>
  )
}

function Comment({ comment }: { comment: CommentListItemOut }) {
  const { author } = comment
  return (
    <li className="grid grid-cols-[2rem_1fr] gap-x-3 gap-y-1">
      {/* The author's tint, the same in every thread, tells who wrote what at a glance. */}
      <span
        aria-hidden
        className={cn(
          'row-span-2 flex size-8 items-center justify-center rounded-full text-xs font-semibold',
          tintFor(author.id),
        )}
      >
        {initials(author.name)}
      </span>
      <div className="flex flex-wrap items-baseline gap-x-2">
        <span className="font-semibold">{author.name}</span>
        <time dateTime={comment.created_at} className="text-xs text-muted-foreground">
          {writtenAt(comment.created_at)}
        </time>
      </div>
      <p className="leading-relaxed break-words whitespace-pre-wrap">{comment.body}</p>
    </li>
  )
}
