import { useNavigate, useOutletContext, useParams } from 'react-router'
import { useOrgsListMembersQuery, useTasksGetByKeyQuery } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { TaskOut } from '@/api/generated'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet'
import { Skeleton } from '@/components/ui/skeleton'
import { PRIORITIES } from './schemas'
import type { TasksOutletContext } from './TasksPage'

const STATUS_LABELS: Record<TaskOut['status'], string> = {
  todo: 'To do',
  in_progress: 'In progress',
  done: 'Done',
  cancelled: 'Cancelled',
}

/** The detail sheet over the task list, opened by the task's address; closing returns to the list. */
export function TaskSheet() {
  const { taskKey = '' } = useParams()
  const { orgId, listPath } = useOutletContext<TasksOutletContext>()
  const navigate = useNavigate()
  const { data, isLoading, error } = useTasksGetByKeyQuery({ orgId, key: taskKey })
  const { data: membersData } = useOrgsListMembersQuery({ orgId })
  const assignee = membersData?.members.find((m) => m.user_id === data?.task.assignee_id)

  return (
    <Sheet open onOpenChange={(open) => !open && void navigate(listPath)}>
      <SheetContent>
        {data && <TaskDetails task={data.task} assigneeName={assignee?.full_name} />}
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

function TaskDetails({ task, assigneeName }: { task: TaskOut; assigneeName?: string }) {
  const priority = PRIORITIES.find((p) => p.value === task.priority)?.label ?? task.priority
  return (
    <>
      <SheetHeader>
        <SheetDescription className="font-mono">{task.key}</SheetDescription>
        <SheetTitle>{task.title}</SheetTitle>
      </SheetHeader>
      <dl className="grid grid-cols-[6rem_1fr] gap-x-4 gap-y-3">
        <dt className="text-muted-foreground">Status</dt>
        <dd>{STATUS_LABELS[task.status]}</dd>
        <dt className="text-muted-foreground">Priority</dt>
        <dd>{priority}</dd>
        <dt className="text-muted-foreground">Assignee</dt>
        <dd>{task.assignee_id ? (assigneeName ?? 'Unknown user') : 'Unassigned'}</dd>
        <dt className="text-muted-foreground">Due date</dt>
        <dd>{task.due_date ?? 'No due date'}</dd>
        <dt className="text-muted-foreground">Description</dt>
        <dd className="whitespace-pre-wrap">{task.description || 'No description'}</dd>
      </dl>
    </>
  )
}
