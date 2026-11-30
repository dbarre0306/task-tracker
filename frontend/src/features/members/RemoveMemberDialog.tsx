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
  orgName: string
  onConfirm: () => void
  onCancel: () => void
}

/** Asks the owner to confirm before a member is removed; open while `memberName` is set. */
export function RemoveMemberDialog({ memberName, orgName, onConfirm, onCancel }: Props) {
  return (
    <Dialog open={memberName !== null} onOpenChange={(open) => !open && onCancel()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>
            Remove {memberName} from {orgName}?
          </DialogTitle>
          <DialogDescription>They will lose access to the organization.</DialogDescription>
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
