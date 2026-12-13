import { useWebhooksEnableMutation } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import { errorToast } from '@/components/errorToast'
import { Button } from '@/components/ui/button'

interface Props {
  webhookId: string
  /** Accessible name when the button's place doesn't say which webhook, e.g. in a table row. */
  label?: string
}

/**
 * Turns a webhook the worker disabled back on, with no confirmation: nothing is lost, and new
 * events queue deliveries again (those cancelled while it was off stay failed).
 */
export function EnableWebhookButton({ webhookId, label }: Props) {
  const [enable, { isLoading }] = useWebhooksEnableMutation()

  async function onClick() {
    try {
      await enable({ webhooksEnableRequest: { webhook_id: webhookId } }).unwrap()
    } catch (err) {
      errorToast('Couldn’t enable the webhook', apiError(err).message ?? 'Please try again.')
    }
  }

  return (
    <Button
      variant="outline"
      size="sm"
      aria-label={label}
      disabled={isLoading}
      onClick={() => void onClick()}
    >
      {isLoading ? 'Enabling…' : 'Enable'}
    </Button>
  )
}
