import { Pencil } from 'lucide-react'
import { type ReactNode, useState } from 'react'
import { useNavigate, useOutletContext, useParams } from 'react-router'
import { useTasksGetByKeyQuery } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { TaskDetailOut } from '@/api/generated'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { CommentComposer } from '@/features/comments/CommentComposer'
import { CommentThread } from '@/features/comments/CommentThread'
import { EditTaskForm } from './EditTaskForm'
import { TaskTags } from './TaskTags'
import { DueDate, PriorityMark, StatusMark } from './TaskMarks'
import type { TasksOutletContext } from './TasksPage'

/** The detail sheet over the task list, opened by the task's address; closing returns to the list. */
export function TaskSheet() {
  const { taskKey = '' } = useParams()
  const { teamId, listPath, canWrite, isOwner } = useOutletContext<TasksOutletContext>()
  const navigate = useNavigate()
  const { data, isLoading, isFetching, error, refetch } = useTasksGetByKeyQuery({
    teamId,
    key: taskKey,
  })
  // The task as it was when editing began, frozen so a background refetch can't move the version
  // the save is checked against (that would silently overwrite someone else's changes).
  const [editing, setEditing] = useState<TaskDetailOut | null>(null)
  const reload = async () => (await refetch().unwrap()).task
  // A tag change bumps the task's version: Edit waits until the sheet has the new one, so the
  // form doesn't start from a stale version and hit a needless conflict.
  const [savingTags, setSavingTags] = useState(false)

  return (
    <Sheet open onOpenChange={(open) => !open && void navigate(listPath)}>
      {/* Wider than the default sheet: the task's description and comments are read here. */}
      <SheetContent className="overflow-y-auto sm:max-w-xl">
        {editing && (
          <>
            <SheetHeader className="border-b pb-5">
              <SheetDescription className="font-heading text-sm font-semibold text-muted-foreground">
                {editing.key}
              </SheetDescription>
              <SheetTitle className="font-heading text-2xl font-semibold">Edit task</SheetTitle>
            </SheetHeader>
            <EditTaskForm
              key={editing.id}
              task={editing}
              teamId={teamId}
              reload={reload}
              onDone={() => setEditing(null)}
            />
          </>
        )}
        {data && !editing && (
          <TaskDetails
            task={data.task}
            onEdit={canWrite ? setEditing : undefined}
            editBlocked={savingTags || isFetching}
            tags={
              <TaskTags
                task={data.task}
                teamId={teamId}
                canEdit={canWrite}
                reload={reload}
                onBusyChange={setSavingTags}
              />
            }
          />
        )}
        {data && !editing && (
          <section aria-labelledby="comments-heading" className="border-t pt-5">
            <h3 id="comments-heading" className="mb-2 text-muted-foreground">
              Comments
            </h3>
            <div className="flex flex-col gap-4">
              <CommentThread key={data.task.id} taskId={data.task.id} isOwner={isOwner} />
              <CommentComposer key={data.task.id} taskId={data.task.id} />
            </div>
          </section>
        )}
        {isLoading && <Skeleton className="h-8 w-48" />}
        {error && <TaskError missing={isMissingTask(error)} />}
      </SheetContent>
    </Sheet>
  )
}

/** A deleted or unknown task is a 404; a key nobody could have created is a 422. */
function isMissingTask(error: unknown): boolean {
  const { status } = apiError(error)
  return status === 404 || status === 422
}

function TaskError({ missing }: { missing: boolean }) {
  return (
    <SheetHeader>
      <SheetTitle>{missing ? 'Task not found' : 'Could not load the task'}</SheetTitle>
      <SheetDescription role={missing ? undefined : 'alert'}>
        {missing
          ? 'This task does not exist or was deleted.'
          : 'Something went wrong. Please try again.'}
      </SheetDescription>
    </SheetHeader>
  )
}

interface DetailsProps {
  task: TaskDetailOut
  /** Set only for people who may edit; without it the sheet is read-only. */
  onEdit?: (task: TaskDetailOut) => void
  /** Edit waits while a change of tags saves and the task reloads. */
  editBlocked: boolean
  /** The Tags row's content: the chips, and the picker for writers. */
  tags: ReactNode
}

function TaskDetails({ task, onEdit, editBlocked, tags }: DetailsProps) {
  return (
    <>
      <SheetHeader className="gap-2 border-b pb-5">
        <SheetDescription className="font-heading text-sm font-semibold text-muted-foreground">
          {task.key}
        </SheetDescription>
        <SheetTitle className="pr-8 font-heading text-2xl leading-tight font-semibold">
          {task.title}
        </SheetTitle>
      </SheetHeader>
      <dl className="grid grid-cols-[6.5rem_1fr] items-center gap-x-4 gap-y-4">
        <dt className="text-muted-foreground">Status</dt>
        <dd>
          <StatusMark status={task.status} />
        </dd>
        <dt className="text-muted-foreground">Priority</dt>
        <dd>
          <PriorityMark priority={task.priority} />
        </dd>
        <dt className="text-muted-foreground">Assignee</dt>
        <dd>{task.assignee ? task.assignee.name : 'Unassigned'}</dd>
        <dt className="text-muted-foreground">Due date</dt>
        <dd>{task.due_date ? <DueDate task={task} /> : 'No due date'}</dd>
        <dt className="self-start pt-0.5 text-muted-foreground">Tags</dt>
        <dd>{tags}</dd>
      </dl>
      <section className="border-t pt-5">
        <h3 className="mb-2 text-muted-foreground">Description</h3>
        <p className="leading-relaxed whitespace-pre-wrap">
          {task.description || 'No description'}
        </p>
      </section>
      {onEdit && (
        <div className="border-t pt-5">
          <Button variant="outline" disabled={editBlocked} onClick={() => onEdit(task)}>
            <Pencil aria-hidden />
            Edit
          </Button>
        </div>
      )}
    </>
  )
}
