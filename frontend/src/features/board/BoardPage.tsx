import { CollisionPriority } from '@dnd-kit/abstract'
import { move } from '@dnd-kit/helpers'
import { DragDropProvider, useDroppable } from '@dnd-kit/react'
import { useSortable } from '@dnd-kit/react/sortable'
import { GripVertical, OctagonX, Plus } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link, Outlet } from 'react-router'
import { useTasksBoardQuery, useTasksMoveMutation } from '@/api/enhanced'
import type { BoardCardOut, TaskStatus } from '@/api/generated'
import { EmptyState } from '@/components/DataTable'
import { errorToast } from '@/components/errorToast'
import { KeyStamp } from '@/components/KeyStamp'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { TagChips } from '@/components/TagChips'
import { cn } from '@/lib/utils'
import { CreateTaskDialog } from '@/features/tasks/CreateTaskDialog'
import { ProjectGate, type ProjectPageProps } from '@/features/tasks/ProjectGate'
import { DueDate, PriorityMark, StatusMark } from '@/features/tasks/TaskMarks'
import type { TasksOutletContext } from '@/features/tasks/TasksPage'
import { TaskViewToggle } from '@/features/tasks/TaskViewToggle'
import { useRememberTaskView } from '@/features/tasks/useRememberTaskView'
import { wipLimitMessage } from '@/features/tasks/wipLimit'
import { WipLimitHelpLink } from '@/features/tasks/WipLimitHelpLink'
import { STATUSES } from '@/features/tasks/schemas'
import { isMove, placeOf, toColumns, type Columns } from './boardModel'
import { moveErrorMessage } from './moveError'

/** Cards a column shows at first, and how many more each "Show more" adds (as tasks.board). */
const COLUMN_PAGE = 50
/** The most cards a column shows; past that, the list is the place to look. */
const COLUMN_MAX = 500

const FIRST_PAGE = Object.fromEntries(STATUSES.map((s) => [s.value, COLUMN_PAGE])) as Record<
  TaskStatus,
  number
>

export function BoardPage() {
  return <ProjectGate render={(props) => <Board {...props} />} />
}

function Board({ teamId, teamSlug, project, canWrite, isOwner }: ProjectPageProps) {
  useRememberTaskView('board')
  // How many cards each column shows; "Show more" raises one column's limit.
  const [limits, setLimits] = useState(FIRST_PAGE)
  const { data, isLoading, isError } = useTasksBoardQuery({
    projectId: project.id,
    limitTodo: limits.todo,
    limitInProgress: limits.in_progress,
    limitDone: limits.done,
    limitCancelled: limits.cancelled,
  })
  const [moveTask] = useTasksMoveMutation()
  const [creating, setCreating] = useState(false)
  // The columns as the user drags, ahead of the server; null when nothing is being dragged.
  const [dragging, setDragging] = useState<Columns | null>(null)
  const draggingRef = useRef<Columns | null>(null)
  // The card whose last move the server refused; marked until its error toast is closed.
  const [refusedId, setRefusedId] = useState<string | null>(null)
  const projectPath = `/teams/${teamSlug}/projects/${project.key}`
  const boardPath = `${projectPath}/board`
  const context: TasksOutletContext = { teamId, listPath: boardPath, canWrite, isOwner }

  const cards = data?.tasks ?? []
  const byId = new Map(cards.map((c) => [c.id, c]))
  // The columns as the server has them (with any move not yet confirmed), and as shown.
  const saved = toColumns(cards)
  const columns = dragging ?? saved
  const counts = new Map(data?.columns.map((c) => [c.status, c]))
  const isEmpty = !data?.columns.some((c) => c.total > 0 || c.older > 0)
  const showMore = (status: TaskStatus) =>
    setLimits((l) => ({ ...l, [status]: Math.min(l[status] + COLUMN_PAGE, COLUMN_MAX) }))
  const showDragging = (next: Columns | null) => {
    draggingRef.current = next
    setDragging(next)
  }

  const drop = (taskId: string) => {
    const from = placeOf(saved, taskId)
    const to = draggingRef.current ? placeOf(draggingRef.current, taskId) : undefined
    showDragging(null)
    if (!isMove(from, to)) return
    // The card stays where it was dropped (an optimistic update) and snaps back on an error.
    moveTask({ tasksMoveRequest: { task_id: taskId, status: to.status, position: to.index } })
      .unwrap()
      .catch((error: unknown) => refuseMove(taskId, error))
  }

  const refuseMove = (taskId: string, error: unknown) => {
    const key = byId.get(taskId)?.key ?? 'the task'
    setRefusedId(taskId)
    const why = moveErrorMessage(error)
    // A refusal at someone's WIP limit says where the rule is explained.
    const description = wipLimitMessage(error) ? (
      <>
        {why} <WipLimitHelpLink />
      </>
    ) : (
      why
    )
    errorToast(`Could not move ${key}`, description, {
      onDismiss: () => setRefusedId((id) => (id === taskId ? null : id)),
    })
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
      {data && isEmpty && <EmptyState>No tasks yet.</EmptyState>}
      {data && !isEmpty && (
        <DragDropProvider
          onDragStart={() => showDragging(saved)}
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
              <BoardColumn
                key={value}
                status={value}
                label={label}
                total={counts.get(value)?.total ?? 0}
                footer={
                  <ColumnFooter
                    shown={saved[value].length}
                    total={counts.get(value)?.total ?? 0}
                    older={counts.get(value)?.older ?? 0}
                    limit={limits[value]}
                    finishedDays={data.finished_shown_days}
                    olderHref={`${projectPath}/tasks?status=${value}`}
                    onShowMore={() => showMore(value)}
                  />
                }
              >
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
                        refused={id === refusedId}
                      />
                    )
                  )
                })}
              </BoardColumn>
            ))}
          </div>
        </DragDropProvider>
      )}
      <CreateTaskDialog
        open={creating}
        teamId={teamId}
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
  /** Tasks in the column, including those not shown yet. */
  total: number
  footer: React.ReactNode
  children: React.ReactNode
}

/** One status column; it is a drop target of its own, so an empty column still takes cards. */
function BoardColumn({ status, label, total, footer, children }: ColumnProps) {
  const { ref, isDropTarget } = useDroppable({
    id: status,
    type: 'column',
    accept: 'item',
    collisionPriority: CollisionPriority.Low,
  })
  return (
    // The whole column takes drops, blank space included; its footer sits right under the cards.
    <div
      ref={ref}
      className={cn(
        'flex min-h-48 flex-col rounded-xl border bg-muted/30 transition-colors',
        isDropTarget && 'border-foreground/25 bg-muted/70',
      )}
    >
      <h2 className="flex items-center justify-between px-3 pt-3 pb-2 text-sm font-medium">
        <StatusMark status={status} />
        <span className="text-muted-foreground tabular-nums" aria-label={`${total} tasks`}>
          {total}
        </span>
      </h2>
      <ol aria-label={label} className="flex flex-col gap-2 px-2 pb-3">
        {children}
      </ol>
      {footer}
    </div>
  )
}

interface FooterProps {
  /** Cards the column shows now. */
  shown: number
  total: number
  /** Finished tasks that have left the board by age (done and cancelled only). */
  older: number
  limit: number
  finishedDays: number
  /** The list, filtered to this status, where the older tasks are. */
  olderHref: string
  onShowMore: () => void
}

/** Under a column: "Show more" while it has hidden cards, and where older finished tasks went. */
function ColumnFooter(props: FooterProps) {
  const { shown, total, older, limit, finishedDays, olderHref, onShowMore } = props
  const hidden = total - shown
  if (hidden <= 0 && older === 0) return null
  return (
    <div className="mx-2 mb-2 flex flex-col items-start gap-1 border-t pt-2 text-sm">
      {hidden > 0 && limit < COLUMN_MAX && (
        <Button variant="ghost" size="sm" className="-ml-2.5" onClick={onShowMore}>
          Show {Math.min(hidden, COLUMN_PAGE)} more
        </Button>
      )}
      {hidden > 0 && limit >= COLUMN_MAX && (
        <p className="text-muted-foreground">{hidden} more in the list.</p>
      )}
      {older > 0 && (
        <Link
          to={olderHref}
          className={cn(
            'rounded-sm text-muted-foreground underline-offset-4 outline-none',
            'hover:text-foreground hover:underline focus-visible:ring-2 focus-visible:ring-ring',
          )}
        >
          {older} finished over {finishedDays} days ago →
        </Link>
      )}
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
  /** The server refused this card's last move, so it snapped back here. */
  refused: boolean
}

/**
 * A task card. It is dragged by its grip, which is also the keyboard handle (Space or Enter to
 * pick up, arrows to move, Space or Enter to drop, Escape to cancel), so Enter on the card's key
 * still opens the task.
 */
function BoardCard({ card, index, status, href, canMove, refused }: CardProps) {
  const { ref, handleRef, isDragging } = useSortable({
    id: card.id,
    index,
    group: status,
    type: 'item',
    accept: 'item',
    disabled: !canMove,
  })
  // A refused card may snap back into a column scrolled out of sight.
  const faceRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    if (refused) faceRef.current?.scrollIntoView?.({ block: 'nearest', inline: 'nearest' })
  }, [refused])
  return (
    // dnd-kit animates the item itself, so the refusal's shake goes on the card face inside it.
    <li ref={ref} aria-describedby={refused ? `refused-${card.id}` : undefined}>
      <div
        ref={faceRef}
        className={cn(
          'group/card flex gap-1 rounded-lg border bg-card p-2 shadow-xs',
          isDragging && 'opacity-60 shadow-md',
          refused && [
            'border-destructive/40 bg-destructive/6 shadow-[inset_3px_0_0_var(--destructive)]',
            'animate-refuse motion-reduce:animate-none',
          ],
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
          <TagChips tags={card.tags} />
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
            <PriorityMark priority={card.priority} />
            {card.due_date && <DueDate task={card} />}
          </div>
          {refused && (
            <p
              id={`refused-${card.id}`}
              className="flex items-center gap-1.5 text-xs font-medium text-destructive"
            >
              <OctagonX aria-hidden className="size-3.5" />
              Move refused
            </p>
          )}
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
