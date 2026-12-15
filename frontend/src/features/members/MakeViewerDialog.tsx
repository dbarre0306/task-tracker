import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { unassignNote } from './unassignNote'

interface Props {
  member: { full_name: string; open_tasks: number } | null
  onConfirm: () => void
  onCancel: () => void
}

/**
 * Asks the owner to confirm before someone with open tasks becomes a viewer, which takes them
 * off those tasks; open while `member` is set.
 */
export function MakeViewerDialog({ member, onConfirm, onCancel }: Props) {
  return (
    <Dialog open={member !== null} onOpenChange={(open) => !open && onCancel()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Make {member?.full_name} a viewer?</DialogTitle>
          <DialogDescription>
            Viewers can&apos;t be assigned tasks. {member && unassignNote(member.open_tasks)}
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="outline" onClick={onCancel}>
            Cancel
          </Button>
          <Button onClick={onConfirm}>Make viewer</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
