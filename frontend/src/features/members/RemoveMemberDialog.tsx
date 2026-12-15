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
  teamName: string
  onConfirm: () => void
  onCancel: () => void
}

/** Asks the owner to confirm before a member is removed; open while `member` is set. */
export function RemoveMemberDialog({ member, teamName, onConfirm, onCancel }: Props) {
  return (
    <Dialog open={member !== null} onOpenChange={(open) => !open && onCancel()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>
            Remove {member?.full_name} from {teamName}?
          </DialogTitle>
          <DialogDescription>
            They will lose access to the team.
            {member && member.open_tasks > 0 && ` ${unassignNote(member.open_tasks)}`}
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <Button variant="outline" onClick={onCancel}>
            Cancel
          </Button>
          <Button variant="destructive" onClick={onConfirm}>
            Remove
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
