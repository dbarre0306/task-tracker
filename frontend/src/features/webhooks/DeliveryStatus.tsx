import type { DeliveryStatus as Status } from '@/api/generated'
import { cn } from '@/lib/utils'

const LABELS: Record<Status, string> = {
  pending: 'Pending',
  in_flight: 'Sending',
  succeeded: 'Delivered',
  failed: 'Failed',
}

const TONES: Record<Status, string> = {
  pending: 'text-muted-foreground',
  in_flight: 'text-muted-foreground',
  succeeded: 'text-foreground',
  failed: 'font-medium text-destructive',
}

/** A delivery's status in words: pending waits for its (next) attempt, failed is final. */
export function DeliveryStatus({ status }: { status: Status }) {
  return <span className={cn('text-sm whitespace-nowrap', TONES[status])}>{LABELS[status]}</span>
}
