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
import { Skeleton } from '@/components/ui/skeleton'
import { DueDate, PriorityMark, StatusMark } from './TaskMarks'
import type { TasksOutletContext } from './TasksPage'

/** The detail sheet over the task list, opened by the task's address; closing returns to the list. */
export function TaskSheet() {
  const { taskKey = '' } = useParams()
  const { orgId, listPath } = useOutletContext<TasksOutletContext>()
  const navigate = useNavigate()
  const { data, isLoading, error } = useTasksGetByKeyQuery({ orgId, key: taskKey })

  return (
    <Sheet open onOpenChange={(open) => !open && void navigate(listPath)}>
      <SheetContent>
        {data && <TaskDetails task={data.task} />}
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

function TaskDetails({ task }: { task: TaskDetailOut }) {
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
      </dl>
      <section className="border-t pt-5">
        <h3 className="mb-2 text-muted-foreground">Description</h3>
        <p className="leading-relaxed whitespace-pre-wrap">
          {task.description || 'No description'}
        </p>
      </section>
    </>
  )
}
