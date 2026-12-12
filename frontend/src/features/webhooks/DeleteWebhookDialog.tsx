import { useState } from 'react'
import { toast } from 'sonner'
import { useWebhooksDeleteMutation } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { WebhookListItemOut } from '@/api/generated'
import { ErrorNote } from '@/components/ErrorNote'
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
  /** The webhook awaiting confirmation; the dialog is open while it is set. */
  webhook: WebhookListItemOut | null
  onClose: () => void
}

export function DeleteWebhookDialog({ webhook, onClose }: Props) {
  return (
    <Dialog open={webhook !== null} onOpenChange={(open) => !open && onClose()}>
      <DialogContent>
        {/* Keyed so an earlier failure message never carries over to another webhook. */}
        {webhook && <DeleteWebhookBody key={webhook.id} webhook={webhook} onClose={onClose} />}
      </DialogContent>
    </Dialog>
  )
}

function DeleteWebhookBody({
  webhook,
  onClose,
}: {
  webhook: WebhookListItemOut
  onClose: () => void
}) {
  const [deleteWebhook, { isLoading }] = useWebhooksDeleteMutation()
  const [error, setError] = useState<string | null>(null)

  const confirm = async () => {
    setError(null)
    try {
      await deleteWebhook({ webhooksDeleteRequest: { webhook_id: webhook.id } }).unwrap()
      onClose()
      toast.success('Deleted webhook')
    } catch (err) {
      setError(deleteFailureMessage(apiError(err)))
    }
  }

  return (
    <>
      <DialogHeader>
        <DialogTitle>Delete webhook?</DialogTitle>
        <DialogDescription>
          Nothing more will be sent to it, including deliveries still waiting.
        </DialogDescription>
      </DialogHeader>
      <p className="font-mono text-sm break-all">{webhook.url}</p>
      {error && <ErrorNote title="Couldn't delete the webhook">{error}</ErrorNote>}
      <DialogFooter>
        <Button type="button" variant="outline" onClick={onClose}>
          Cancel
        </Button>
        <Button
          type="button"
          variant="destructive"
          disabled={isLoading}
          onClick={() => void confirm()}
        >
          {isLoading ? 'Deleting…' : 'Delete'}
        </Button>
      </DialogFooter>
    </>
  )
}

function deleteFailureMessage({ status, code }: { status?: number; code?: string }): string {
  if (code === 'not_found') return 'This webhook no longer exists.'
  if (code === 'permission_denied') return "You don't have permission to delete webhooks."
  if (status === 429 || code === 'ratelimited') return 'Too many attempts. Try again in a minute.'
  return 'Something went wrong. Please try again.'
}
