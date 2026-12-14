import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useWebhooksRegisterMutation } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import { ErrorNote } from '@/components/ErrorNote'
import { FormField } from '@/components/forms/FormField'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { EVENT_LABELS, WEBHOOK_EVENTS } from './events'
import { registerWebhookSchema, type RegisterWebhookValues } from './schemas'

interface Props {
  open: boolean
  teamId: string
  onOpenChange: (open: boolean) => void
  /** Called with the new webhook's secret, which is shown once and never again. */
  onRegistered: (secret: string) => void
}

export function RegisterWebhookDialog({ open, teamId, onOpenChange, onRegistered }: Props) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Register webhook</DialogTitle>
          <DialogDescription>
            We’ll POST a signed JSON message to this URL whenever one of the chosen events happens.
          </DialogDescription>
        </DialogHeader>
        {/* Rendered inside the content so its form state resets each time the dialog opens. */}
        <RegisterWebhookForm
          teamId={teamId}
          onCancel={() => onOpenChange(false)}
          onRegistered={(secret) => {
            onOpenChange(false)
            onRegistered(secret)
          }}
        />
      </DialogContent>
    </Dialog>
  )
}

interface FormProps {
  teamId: string
  onCancel: () => void
  onRegistered: (secret: string) => void
}

function RegisterWebhookForm({ teamId, onCancel, onRegistered }: FormProps) {
  const [registerWebhook, { isLoading }] = useWebhooksRegisterMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const { register, handleSubmit, setError, formState } = useForm<RegisterWebhookValues>({
    resolver: zodResolver(registerWebhookSchema),
    defaultValues: { url: '', events: [] },
  })
  const { errors } = formState

  const onSubmit = async (values: RegisterWebhookValues) => {
    setFormError(null)
    try {
      const { secret } = await registerWebhook({
        webhooksRegisterRequest: { team_id: teamId, ...values },
      }).unwrap()
      onRegistered(secret)
    } catch (err) {
      const { status, code, message } = apiError(err)
      if (code === 'invalid_webhook_url') {
        // The server says exactly which rule the URL breaks.
        setError('url', { message: message ?? 'This URL can’t receive webhooks.' })
      } else if (code === 'permission_denied') {
        setFormError('Only team owners can register webhooks.')
      } else if (status === 429 || code === 'ratelimited') {
        setFormError('Too many attempts. Try again in a minute.')
      } else {
        setFormError('Something went wrong. Please try again.')
      }
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-4">
      {formError && <ErrorNote title="Couldn't register the webhook">{formError}</ErrorNote>}
      <FormField
        id="webhook-url"
        label="URL"
        type="url"
        inputMode="url"
        autoComplete="off"
        placeholder="https://example.com/webhooks/tracker"
        error={errors.url?.message}
        {...register('url')}
      />
      <fieldset
        className="flex flex-col gap-2"
        aria-describedby={errors.events ? 'webhook-events-error' : undefined}
      >
        <legend className="mb-2 text-sm leading-none font-medium">Events</legend>
        {WEBHOOK_EVENTS.map((event) => (
          <label key={event} className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              value={event}
              className="size-4 accent-primary"
              {...register('events')}
            />
            {EVENT_LABELS[event]}
          </label>
        ))}
        {errors.events && (
          <p id="webhook-events-error" role="alert" className="text-sm text-destructive">
            {errors.events.message}
          </p>
        )}
      </fieldset>
      <DialogFooter>
        <Button type="button" variant="outline" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={isLoading}>
          {isLoading ? 'Registering…' : 'Register'}
        </Button>
      </DialogFooter>
    </form>
  )
}
