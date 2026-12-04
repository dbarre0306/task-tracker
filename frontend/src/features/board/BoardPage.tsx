import { CollisionPriority } from '@dnd-kit/abstract'
import { move } from '@dnd-kit/helpers'
import { DragDropProvider, useDroppable } from '@dnd-kit/react'
import { useSortable } from '@dnd-kit/react/sortable'
import { GripVertical, Plus } from 'lucide-react'
import { useRef, useState } from 'react'
import { Link, Outlet } from 'react-router'
import { toast } from 'sonner'
import { useTasksBoardQuery, useTasksMoveMutation } from '@/api/enhanced'
import type { BoardCardOut, TaskStatus } from '@/api/generated'
import { EmptyState } from '@/components/DataTable'
import { KeyStamp } from '@/components/KeyStamp'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'
import { CreateTaskDialog } from '@/features/tasks/CreateTaskDialog'
import { ProjectGate, type ProjectPageProps } from '@/features/tasks/ProjectGate'
import { DueDate, PriorityMark, StatusMark } from '@/features/tasks/TaskMarks'
import type { TasksOutletContext } from '@/features/tasks/TasksPage'
import { TaskViewToggle } from '@/features/tasks/TaskViewToggle'
import { useRememberTaskView } from '@/features/tasks/useRememberTaskView'
import { STATUSES } from '@/features/tasks/schemas'
import { isMove, placeOf, toColumns, type Columns } from './boardModel'
import { moveErrorMessage } from './moveError'

export function BoardPage() {
  return <ProjectGate render={(props) => <Board {...props} />} />
}

function Board({ orgId, orgSlug, project, canWrite }: ProjectPageProps) {
  useRememberTaskView('board')
  const { data, isLoading, isError } = useTasksBoardQuery({ projectId: project.id })
  const [moveTask] = useTasksMoveMutation()
  const [creating, setCreating] = useState(false)
  // The columns as the user drags, ahead of the server; null when nothing is being dragged.
  const [dragging, setDragging] = useState<Columns | null>(null)
  const draggingRef = useRef<Columns | null>(null)
  const projectPath = `/orgs/${orgSlug}/projects/${project.key}`
  const boardPath = `${projectPath}/board`
  const context: TasksOutletContext = { orgId, listPath: boardPath, canWrite }

  const cards = data?.tasks ?? []
  const byId = new Map(cards.map((c) => [c.id, c]))
  const columns = dragging ?? toColumns(cards)
  const showDragging = (next: Columns | null) => {
    draggingRef.current = next
    setDragging(next)
  }

  const drop = (taskId: string) => {
    const from = placeOf(toColumns(cards), taskId)
    const to = draggingRef.current ? placeOf(draggingRef.current, taskId) : undefined
    showDragging(null)
    if (!isMove(from, to)) return
    // The card stays where it was dropped (an optimistic update) and snaps back on an error.
    moveTask({ tasksMoveRequest: { task_id: taskId, status: to.status, position: to.index } })
      .unwrap()
      .catch((error: unknown) => toast.error(moveErrorMessage(error)))
  }

  return (
    <section className="space-y-6">
      <PageHeader
        lead={<KeyStamp projectKey={project.key} size="lg" />}
        title={project.name}
        actions={
          <>
            <TaskViewToggle projectPath={projectPath} current="board" />
            {canWrite && (
              <Button size="lg" onClick={() => setCreating(true)}>
                <Plus aria-hidden />
                Create task
              </Button>
            )}
          </>
        }
      />
      {isLoading && <Skeleton className="h-64 w-full" />}
      {isError && (
        <p role="alert" className="text-destructive">
          Could not load the board.
        </p>
      )}
      {data && cards.length === 0 && <EmptyState>No tasks yet.</EmptyState>}
      {data && cards.length > 0 && (
        <DragDropProvider
          onDragStart={() => showDragging(toColumns(cards))}
          onDragOver={(event) => {
            const current = draggingRef.current
            if (current) showDragging(move(current, event))
          }}
          onDragEnd={(event) => {
            const id = event.operation.source?.id
            if (event.canceled || id == null) showDragging(null)
            else drop(String(id))
          }}
        >
          <div
            className={cn(
              'grid auto-cols-[minmax(16rem,1fr)] grid-flow-col gap-4 overflow-x-auto pb-2',
            )}
          >
            {STATUSES.map(({ value, label }) => (
              <BoardColumn key={value} status={value} label={label} count={columns[value].length}>
                {columns[value].map((id, index) => {
                  const card = byId.get(id)
                  return (
                    card && (
                      <BoardCard
                        key={id}
                        card={card}
                        index={index}
                        status={value}
                        href={`${boardPath}/${card.key}`}
                        canMove={canWrite}
                      />
                    )
                  )
                })}
              </BoardColumn>
            ))}
          </div>
        </DragDropProvider>
      )}
      {data?.has_more && (
        <p className="text-sm text-muted-foreground">
          This board shows the first {cards.length} tasks. Use the list to find the others.
        </p>
      )}
      <CreateTaskDialog
        open={creating}
        orgId={orgId}
        projectId={project.id}
        onOpenChange={setCreating}
      />
      <Outlet context={context} />
    </section>
  )
}

interface ColumnProps {
  status: TaskStatus
  label: string
  count: number
  children: React.ReactNode
}

/** One status column; it is a drop target of its own, so an empty column still takes cards. */
function BoardColumn({ status, label, count, children }: ColumnProps) {
  const { ref, isDropTarget } = useDroppable({
    id: status,
    type: 'column',
    accept: 'item',
    collisionPriority: CollisionPriority.Low,
  })
  return (
    <div
      className={cn(
        'flex min-h-48 flex-col rounded-xl border bg-muted/30 transition-colors',
        isDropTarget && 'border-foreground/25 bg-muted/70',
      )}
    >
      <h2 className="flex items-center justify-between px-3 pt-3 pb-2 text-sm font-medium">
        <StatusMark status={status} />
        <span className="text-muted-foreground tabular-nums" aria-label={`${count} tasks`}>
          {count}
        </span>
      </h2>
      <ol ref={ref} aria-label={label} className="flex flex-1 flex-col gap-2 px-2 pb-3">
        {children}
      </ol>
    </div>
  )
}

interface CardProps {
  card: BoardCardOut
  index: number
  status: TaskStatus
  /** The card's detail sheet. */
  href: string
  /** Viewers see the board but can't move cards. */
  canMove: boolean
}

/**
 * A task card. It is dragged by its grip, which is also the keyboard handle (Space or Enter to
 * pick up, arrows to move, Space or Enter to drop, Escape to cancel), so Enter on the card's key
 * still opens the task.
 */
function BoardCard({ card, index, status, href, canMove }: CardProps) {
  const { ref, handleRef, isDragging } = useSortable({
    id: card.id,
    index,
    group: status,
    type: 'item',
    accept: 'item',
    disabled: !canMove,
  })
  return (
    <li
      ref={ref}
      className={cn(
        'group/card flex gap-1 rounded-lg border bg-card p-2 shadow-xs',
        isDragging && 'opacity-60 shadow-md',
      )}
    >
      {canMove && (
        <button
          ref={handleRef}
          type="button"
          aria-label={`Move ${card.key}`}
          className={cn(
            'flex w-5 shrink-0 cursor-grab touch-none items-start justify-center rounded pt-0.5',
            'text-muted-foreground/60 outline-none hover:text-foreground',
            'focus-visible:ring-2 focus-visible:ring-ring active:cursor-grabbing',
          )}
        >
          <GripVertical aria-hidden className="size-4" />
        </button>
      )}
      <div className="min-w-0 flex-1 space-y-2">
        <div className="flex items-start justify-between gap-2">
          <Link
            to={href}
            className={cn(
              'rounded-sm font-heading text-sm font-semibold text-muted-foreground',
              'underline-offset-4 outline-none hover:underline',
              'focus-visible:ring-2 focus-visible:ring-ring',
            )}
          >
            {card.key}
          </Link>
          {card.assignee && <Initials name={card.assignee.name} />}
        </div>
        <p className="text-sm leading-snug font-medium break-words">{card.title}</p>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
          <PriorityMark priority={card.priority} />
          {card.due_date && <DueDate task={card} />}
        </div>
      </div>
    </li>
  )
}

/** An assignee as a small circle with their initials; the full name is its label. */
function Initials({ name }: { name: string }) {
  const initials = name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join('')
  return (
    <span
      title={name}
      aria-label={`Assigned to ${name}`}
      role="img"
      className={cn(
        'inline-flex size-6 shrink-0 items-center justify-center rounded-full bg-secondary',
        'text-[0.65rem] font-semibold text-secondary-foreground',
      )}
    >
      {initials}
    </span>
  )
}
