import { useState } from 'react'
import { useNavigate, useOutletContext, useParams } from 'react-router'
import { useWebhooksDeliveriesQuery, useWebhooksListQuery } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { DeliveryOut, WebhookEvent, WebhookListItemOut } from '@/api/generated'
import { DataTable, EmptyState, TD, TH, TR } from '@/components/DataTable'
import { ErrorNote } from '@/components/ErrorNote'
import { Button } from '@/components/ui/button'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet'
import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'
import { DeliveryStatus } from './DeliveryStatus'
import { EnableWebhookButton } from './EnableWebhookButton'
import { EVENT_LABELS } from './events'

const PAGE = 20
const LIMIT_MAX = 100
/** The log follows the worker live: new deliveries and retries show up while it is open. */
const POLL_MS = 5000

export interface WebhooksOutletContext {
  teamId: string
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

/** A webhook's delivery log beside the list, opened by its address; closing returns to the list. */
export function DeliveryLogSheet() {
  const { webhookId = '' } = useParams()
  const { teamId } = useOutletContext<WebhooksOutletContext>()
  const navigate = useNavigate()
  const [limit, setLimit] = useState(PAGE)
  // Polled too, so a webhook the worker disables while the log is open shows it.
  const { data: list } = useWebhooksListQuery({ teamId, limit: 50 }, { pollingInterval: POLL_MS })
  const { data, isLoading, isFetching, error } = useWebhooksDeliveriesQuery(
    { webhookId, limit },
    { pollingInterval: POLL_MS },
  )
  const webhook = list?.webhooks.find((w) => w.id === webhookId)

  return (
    <Sheet open onOpenChange={(open) => !open && void navigate('..')}>
      <SheetContent className="overflow-y-auto sm:max-w-3xl">
        {error && !data ? (
          <LogError missing={apiError(error).status === 404} />
        ) : (
          <>
            <SheetHeader className="gap-2 border-b pb-5">
              <SheetDescription className="font-heading text-sm font-semibold text-muted-foreground">
                Deliveries
              </SheetDescription>
              <SheetTitle className="pr-8 font-mono text-base break-all">
                {webhook?.url ?? 'Webhook'}
              </SheetTitle>
            </SheetHeader>
            <div className="flex flex-col gap-4 px-4 pb-6">
              {webhook && !webhook.is_active && <DisabledNote webhook={webhook} />}
              {isLoading && <Skeleton className="h-24 w-full" />}
              {data && data.deliveries.length === 0 && <EmptyState>No deliveries yet.</EmptyState>}
              {data && data.deliveries.length > 0 && <DeliveryTable deliveries={data.deliveries} />}
              {data?.response_metadata.next_cursor && limit < LIMIT_MAX && (
                <Button
                  variant="ghost"
                  size="sm"
                  className="self-start"
                  disabled={isFetching}
                  onClick={() => setLimit((l) => Math.min(l + PAGE, LIMIT_MAX))}
                >
                  {isFetching ? 'Loading…' : 'Load more'}
                </Button>
              )}
            </div>
          </>
        )}
      </SheetContent>
    </Sheet>
  )
}

function DisabledNote({ webhook }: { webhook: WebhookListItemOut }) {
  const when = webhook.disabled_at ? ` on ${formatTime(webhook.disabled_at)}` : ''
  return (
    <div
      className={cn(
        'flex flex-wrap items-center justify-between gap-3 rounded-md border border-destructive/35',
        'bg-destructive/6 py-2.5 pr-3 pl-3.5 shadow-[inset_3px_0_0_var(--destructive)]',
      )}
    >
      <p className="text-sm">
        Disabled: {webhook.disabled_reason ?? 'turned off'}
        {when}. No deliveries are sent until it is enabled.
      </p>
      <EnableWebhookButton webhookId={webhook.id} />
    </div>
  )
}

function DeliveryTable({ deliveries }: { deliveries: DeliveryOut[] }) {
  return (
    <DataTable>
      <thead>
        <tr>
          <th className={TH}>Event</th>
          <th className={TH}>Status</th>
          <th className={TH}>Attempts</th>
          <th className={TH}>Next attempt</th>
          <th className={TH}>Last error</th>
          <th className={TH}>Created</th>
        </tr>
      </thead>
      <tbody>
        {deliveries.map((d) => (
          <tr key={d.id} className={TR}>
            <td className={cn(TD, 'text-sm whitespace-nowrap')}>
              {EVENT_LABELS[d.event as WebhookEvent] ?? d.event}
            </td>
            <td className={TD}>
              <DeliveryStatus status={d.status} />
            </td>
            <td className={cn(TD, 'text-sm tabular-nums')}>{d.attempts}</td>
            <td className={cn(TD, 'text-sm whitespace-nowrap')}>
              {d.status === 'pending' && (
                <time aria-label="Next attempt" dateTime={d.next_attempt_at}>
                  {formatTime(d.next_attempt_at)}
                </time>
              )}
            </td>
            <td className={cn(TD, 'max-w-56 font-mono text-xs break-words')}>{d.last_error}</td>
            <td className={cn(TD, 'text-sm whitespace-nowrap')}>
              <time dateTime={d.created_at}>{formatTime(d.created_at)}</time>
            </td>
          </tr>
        ))}
      </tbody>
    </DataTable>
  )
}

function LogError({ missing }: { missing: boolean }) {
  return (
    <SheetHeader>
      <SheetTitle>{missing ? 'Webhook not found' : 'Could not load the deliveries'}</SheetTitle>
      {missing ? (
        <SheetDescription>This webhook does not exist or was deleted.</SheetDescription>
      ) : (
        <ErrorNote title="Something went wrong. Please try again." />
      )}
    </SheetHeader>
  )
}
