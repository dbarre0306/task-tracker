import { History, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, Outlet, useParams } from 'react-router'
import { useTeamsListQuery, useWebhooksListQuery } from '@/api/enhanced'
import type { WebhookListItemOut } from '@/api/generated'
import { DataTable, EmptyState, TD, TH, TR } from '@/components/DataTable'
import { PageHeader } from '@/components/layout/PageHeader'
import { RowActionButton } from '@/components/RowActionButton'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { cn } from '@/lib/utils'
import type { WebhooksOutletContext } from './DeliveryLogSheet'
import { DeleteWebhookDialog } from './DeleteWebhookDialog'
import { EnableWebhookButton } from './EnableWebhookButton'
import { EVENT_LABELS } from './events'
import { RegisterWebhookDialog } from './RegisterWebhookDialog'
import { SecretDialog } from './SecretDialog'

export function WebhooksPage() {
  const { teamSlug } = useParams()
  const { data, isLoading, isFetching, isError } = useTeamsListQuery({})
  const team = data?.teams.find((o) => o.slug === teamSlug)

  if (team) {
    return team.role === 'owner' ? (
      <Webhooks teamId={team.id} teamName={team.name} />
    ) : (
      <NotAvailable teamSlug={team.slug} />
    )
  }
  if (isLoading || isFetching) return <Skeleton className="h-8 w-48" />
  if (isError) {
    return (
      <p role="alert" className="text-destructive">
        Could not load teams.
      </p>
    )
  }
  return <NotFoundPage />
}

function NotAvailable({ teamSlug }: { teamSlug: string }) {
  return (
    <section className="space-y-6">
      <PageHeader
        title="Webhooks not available"
        description="Only team owners can manage webhooks."
      />
      <Button variant="outline" render={<Link to={`/teams/${teamSlug}`} />}>
        Back to team
      </Button>
    </section>
  )
}

function Webhooks({ teamId, teamName }: { teamId: string; teamName: string }) {
  const { data, isLoading, isError } = useWebhooksListQuery({ teamId, limit: 50 })
  const [registering, setRegistering] = useState(false)
  const [secret, setSecret] = useState<string | null>(null)
  const [deleting, setDeleting] = useState<WebhookListItemOut | null>(null)

  return (
    <section className="space-y-6">
      <PageHeader
        title="Webhooks"
        description={`Signed notifications to your systems when work changes in ${teamName}.`}
        actions={
          <Button size="lg" onClick={() => setRegistering(true)}>
            <Plus aria-hidden />
            Register webhook
          </Button>
        }
      />
      {isLoading && <Skeleton className="h-24 w-full" />}
      {isError && (
        <p role="alert" className="text-destructive">
          Could not load webhooks.
        </p>
      )}
      {data && data.webhooks.length === 0 && <EmptyState>No webhooks yet.</EmptyState>}
      {data && data.webhooks.length > 0 && (
        <DataTable>
          <thead>
            <tr>
              <th className={TH}>URL</th>
              <th className={TH}>Events</th>
              <th className={TH}>Status</th>
              <th className={TH}>
                <span className="sr-only">Actions</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {data.webhooks.map((w) => (
              <WebhookRow key={w.id} webhook={w} onDelete={setDeleting} />
            ))}
          </tbody>
        </DataTable>
      )}
      <RegisterWebhookDialog
        open={registering}
        teamId={teamId}
        onOpenChange={setRegistering}
        onRegistered={setSecret}
      />
      <SecretDialog secret={secret} onClose={() => setSecret(null)} />
      <DeleteWebhookDialog webhook={deleting} onClose={() => setDeleting(null)} />
      <Outlet context={{ teamId } satisfies WebhooksOutletContext} />
    </section>
  )
}

interface RowProps {
  webhook: WebhookListItemOut
  onDelete: (webhook: WebhookListItemOut) => void
}

function WebhookRow({ webhook: w, onDelete }: RowProps) {
  return (
    <tr className={TR}>
      <td className={cn(TD, 'max-w-80 align-middle font-mono text-sm break-all')}>{w.url}</td>
      <td className={cn(TD, 'align-middle')}>
        <ul className="flex flex-wrap gap-1.5">
          {w.events.map((e) => (
            <li key={e} className="rounded-md bg-muted px-2 py-0.5 text-xs whitespace-nowrap">
              {EVENT_LABELS[e]}
            </li>
          ))}
        </ul>
      </td>
      <td className={cn(TD, 'align-middle')}>
        <WebhookStatus webhook={w} />
      </td>
      <td className={cn(TD, 'py-1 text-right align-middle whitespace-nowrap')}>
        <Button
          variant="ghost"
          size="sm"
          aria-label={`Deliveries for ${w.url}`}
          render={<Link to={w.id} />}
        >
          <History aria-hidden />
          Deliveries
        </Button>
        <RowActionButton
          icon={Trash2}
          tooltip="Delete"
          label={`Delete ${w.url}`}
          onClick={() => onDelete(w)}
        />
      </td>
    </tr>
  )
}

/**
 * Active, or Disabled with the worker's reason (a webhook it turned off after failures) and a
 * button to turn it back on.
 */
function WebhookStatus({ webhook: w }: { webhook: WebhookListItemOut }) {
  if (w.is_active) return <span className="text-sm">Active</span>
  return (
    <div className="flex flex-col items-start gap-1">
      <span className="text-sm font-medium text-destructive">Disabled</span>
      {w.disabled_reason && (
        <span className="text-xs text-muted-foreground">{w.disabled_reason}</span>
      )}
      <EnableWebhookButton webhookId={w.id} label={`Enable ${w.url}`} />
    </div>
  )
}
