import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'

interface Props {
  memberName: string | null
  teamName: string
  onConfirm: () => void
  onCancel: () => void
}

/** Asks the owner to confirm before a member is removed; open while `memberName` is set. */
export function RemoveMemberDialog({ memberName, teamName, onConfirm, onCancel }: Props) {
  return (
    <Dialog open={memberName !== null} onOpenChange={(open) => !open && onCancel()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>
            Remove {memberName} from {teamName}?
          </DialogTitle>
          <DialogDescription>They will lose access to the team.</DialogDescription>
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
