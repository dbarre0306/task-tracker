import type { TaskDetailOut } from '@/api/generated'
import {
  AlertDialog,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { Button } from '@/components/ui/button'
import { PRIORITIES, STATUSES, type EditTaskValues } from './schemas'
import { differingFields, toFormValues } from './taskEdit'

interface Props {
  /** The task as someone else saved it; the dialog is open while it is set. */
  theirs: TaskDetailOut | null
  /** The values the user tried to save. */
  mine: EditTaskValues
  /** A member's name by id, for showing the assignee the user picked. */
  nameOf: (userId: string) => string
  overwriting: boolean
  /** Closes the dialog and goes back to the form, changes kept. */
  onCancel: () => void
  onDiscard: () => void
  onOverwrite: () => void
}

const LABELS: Record<keyof EditTaskValues, string> = {
  title: 'Title',
  description: 'Description',
  status: 'Status',
  priority: 'Priority',
  assigneeId: 'Assignee',
  dueDate: 'Due date',
}

/** Told when someone else saved the task after it was opened: keep theirs or save over it. */
export function TaskConflictDialog(props: Props) {
  const { theirs, mine, overwriting, onCancel, onDiscard, onOverwrite } = props
  return (
    <AlertDialog open={theirs !== null} onOpenChange={(open) => !open && onCancel()}>
      <AlertDialogContent className="data-[size=default]:sm:max-w-lg">
        <AlertDialogHeader>
          <AlertDialogTitle>Someone else changed this task</AlertDialogTitle>
          <AlertDialogDescription>
            It was saved by someone else after you opened it. Keep their version, or save yours over
            it.
          </AlertDialogDescription>
        </AlertDialogHeader>
        {theirs && <Differences theirs={theirs} mine={mine} nameOf={props.nameOf} />}
        <AlertDialogFooter>
          <Button type="button" variant="outline" onClick={onCancel}>
            Cancel
          </Button>
          <Button type="button" variant="outline" onClick={onDiscard}>
            Reload and discard my changes
          </Button>
          <Button type="button" variant="destructive" disabled={overwriting} onClick={onOverwrite}>
            {overwriting ? 'Overwriting…' : 'Overwrite'}
          </Button>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}

function Differences({
  theirs,
  mine,
  nameOf,
}: {
  theirs: TaskDetailOut
  mine: EditTaskValues
  nameOf: (userId: string) => string
}) {
  const current = toFormValues(theirs)
  const fields = differingFields(current, mine)
  if (fields.length === 0) {
    return <p className="text-sm">Your values match theirs; only the version changed.</p>
  }
  const show = (field: keyof EditTaskValues, values: EditTaskValues) => {
    if (field === 'assigneeId' && values.assigneeId === theirs.assignee?.id) {
      return theirs.assignee.name
    }
    return display(field, values, nameOf)
  }
  return (
    <table className="w-full text-left text-sm">
      <thead className="text-muted-foreground">
        <tr>
          <th className="py-1 pr-3 font-normal">Field</th>
          <th className="py-1 pr-3 font-normal">Their version</th>
          <th className="py-1 font-normal">Yours</th>
        </tr>
      </thead>
      <tbody>
        {fields.map((f) => (
          <tr key={f} className="border-t align-top">
            <th scope="row" className="py-1.5 pr-3 font-medium">
              {LABELS[f]}
            </th>
            <td className="py-1.5 pr-3 break-words">{show(f, current)}</td>
            <td className="py-1.5 break-words">{show(f, mine)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function display(
  field: keyof EditTaskValues,
  values: EditTaskValues,
  nameOf: (userId: string) => string,
): string {
  switch (field) {
    case 'status':
      return STATUSES.find((s) => s.value === values.status)?.label ?? values.status
    case 'priority':
      return PRIORITIES.find((p) => p.value === values.priority)?.label ?? values.priority
    case 'assigneeId':
      return values.assigneeId ? nameOf(values.assigneeId) : 'Unassigned'
    case 'dueDate':
      return values.dueDate
        ? new Date(`${values.dueDate}T00:00:00`).toLocaleDateString()
        : 'No due date'
    case 'description':
      return values.description || 'No description'
    case 'title':
      return values.title
  }
}
