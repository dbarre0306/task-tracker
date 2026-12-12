import { Copy } from 'lucide-react'
import { toast } from 'sonner'
import { errorToast } from '@/components/errorToast'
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
  /** The new webhook's secret; the dialog is open while it is set. */
  secret: string | null
  onClose: () => void
}

/** Shows a new webhook's signing secret, the only time it is ever shown. */
export function SecretDialog({ secret, onClose }: Props) {
  const copy = async () => {
    if (!secret) return
    try {
      await navigator.clipboard.writeText(secret)
      toast.success('Secret copied')
    } catch {
      errorToast('Couldn’t copy the secret', 'Select it and copy it by hand.')
    }
  }

  return (
    <Dialog open={secret !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Webhook signing secret</DialogTitle>
          <DialogDescription>
            Each delivery carries an <code>X-Signature</code> header: an HMAC-SHA256 of the body
            made with this secret. Store it where your receiver can check signatures. You won’t see
            this secret again.
          </DialogDescription>
        </DialogHeader>
        <div className="flex items-center gap-2">
          <code className="min-w-0 flex-1 rounded-md border bg-muted px-3 py-2 font-mono text-sm break-all select-all">
            {secret}
          </code>
          <Button
            type="button"
            variant="outline"
            size="icon"
            aria-label="Copy secret"
            onClick={() => void copy()}
          >
            <Copy aria-hidden />
          </Button>
        </div>
        <DialogFooter>
          {/* Nothing to cancel: the webhook exists. Done is the only way on. */}
          <Button type="button" onClick={onClose}>
            Done
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
