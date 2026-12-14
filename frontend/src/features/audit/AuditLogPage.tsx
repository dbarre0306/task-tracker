import { ChevronRight } from 'lucide-react'
import { Fragment, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router'
import { useAuditListQuery, useTeamsListMembersQuery, useTeamsListQuery } from '@/api/enhanced'
import type { AuditEntryOut, EntityType } from '@/api/generated'
import { DataTable, EmptyState, TD, TH, TR } from '@/components/DataTable'
import { ErrorNote } from '@/components/ErrorNote'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { cn } from '@/lib/utils'
import {
  ENTITY_TYPES,
  actionLabel,
  fieldChanges,
  fieldLabel,
  formatValue,
  isPersonField,
  subjectOf,
} from './entries'

const PAGE = 25

const selectClass =
  'h-9 rounded-lg border border-input bg-surface px-2.5 text-sm outline-none ' +
  'focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50'

export function AuditLogPage() {
  const { teamSlug } = useParams()
  const { data, isLoading, isFetching, isError } = useTeamsListQuery({})
  const team = data?.teams.find((o) => o.slug === teamSlug)

  if (team) {
    return team.role === 'owner' ? (
      <AuditLog teamId={team.id} teamName={team.name} />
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
        title="Audit log not available"
        description="Only team owners can review the audit log."
      />
      <Button variant="outline" render={<Link to={`/teams/${teamSlug}`} />}>
        Back to team
      </Button>
    </section>
  )
}

interface Filters {
  entityType?: EntityType
  actorId?: string
}

/** The filters live in the address (`?type=task&actor=…`), so a filtered log can be shared. */
function useFilters(): [Filters, (filters: Filters) => void] {
  const [params, setParams] = useSearchParams()
  const type = params.get('type')
  const filters: Filters = {
    entityType: ENTITY_TYPES.find((t) => t.value === type)?.value,
    actorId: params.get('actor') || undefined,
  }
  const setFilters = ({ entityType, actorId }: Filters) =>
    setParams(
      {
        ...(entityType && { type: entityType }),
        ...(actorId && { actor: actorId }),
      },
      { replace: true },
    )
  return [filters, setFilters]
}

function AuditLog({ teamId, teamName }: { teamId: string; teamName: string }) {
  const [filters, setFilters] = useFilters()
  const { data: members } = useTeamsListMembersQuery({ teamId })
  const people = [...(members?.members ?? [])].sort((a, b) =>
    a.full_name.localeCompare(b.full_name),
  )
  const memberName = (userId: string) => people.find((m) => m.user_id === userId)?.full_name

  return (
    <section className="space-y-6">
      <PageHeader title="Audit log" description={`Who changed what in ${teamName}, and when.`} />
      <div role="search" className="flex flex-wrap items-center gap-2">
        <select
          aria-label="Filter by kind"
          className={selectClass}
          value={filters.entityType ?? ''}
          onChange={(e) =>
            setFilters({ ...filters, entityType: (e.target.value as EntityType) || undefined })
          }
        >
          <option value="">Everything</option>
          {ENTITY_TYPES.map((t) => (
            <option key={t.value} value={t.value}>
              {t.label}
            </option>
          ))}
        </select>
        <select
          aria-label="Filter by person"
          className={selectClass}
          value={filters.actorId ?? ''}
          onChange={(e) => setFilters({ ...filters, actorId: e.target.value || undefined })}
        >
          <option value="">Everyone</option>
          {people.map((m) => (
            <option key={m.user_id} value={m.user_id}>
              {m.full_name}
            </option>
          ))}
        </select>
        {(filters.entityType || filters.actorId) && (
          <Button variant="ghost" size="sm" onClick={() => setFilters({})}>
            Clear filters
          </Button>
        )}
      </div>
      {/* A new filter starts again from the first page. */}
      <Entries
        key={`${filters.entityType ?? ''}|${filters.actorId ?? ''}`}
        teamId={teamId}
        filters={filters}
        memberName={memberName}
      />
    </section>
  )
}

interface EntriesProps {
  teamId: string
  filters: Filters
  memberName: (userId: string) => string | undefined
}

function Entries({ teamId, filters, memberName }: EntriesProps) {
  const [cursor, setCursor] = useState('')
  const { data, isLoading, isFetching, error } = useAuditListQuery({
    teamId,
    entityType: filters.entityType,
    actorId: filters.actorId,
    limit: PAGE,
    cursor,
  })
  const next = data?.response_metadata.next_cursor

  if (isLoading) return <Skeleton className="h-24 w-full" />
  if (error && !data) return <ErrorNote title="Could not load the audit log." />
  if (!data || data.entries.length === 0) {
    return <EmptyState>Nothing recorded yet{filtered(filters) && ' for these filters'}.</EmptyState>
  }
  return (
    <div className="flex flex-col gap-4">
      <DataTable>
        <thead>
          <tr>
            <th className={cn(TH, 'w-10')}>
              <span className="sr-only">Changes</span>
            </th>
            <th className={TH}>When</th>
            <th className={TH}>Who</th>
            <th className={TH}>What</th>
            <th className={TH}>Item</th>
          </tr>
        </thead>
        <tbody>
          {data.entries.map((e) => (
            <EntryRow
              key={e.id}
              entry={e}
              subject={subjectOf(e, memberName)}
              memberName={memberName}
            />
          ))}
        </tbody>
      </DataTable>
      {error && <ErrorNote title="Could not load more entries." />}
      {next && (
        <Button
          variant="ghost"
          size="sm"
          className="self-start"
          disabled={isFetching}
          onClick={() => setCursor(next)}
        >
          {isFetching ? 'Loading…' : 'Load more'}
        </Button>
      )}
    </div>
  )
}

const filtered = (filters: Filters) => !!(filters.entityType || filters.actorId)

function formatTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

interface EntryRowProps {
  entry: AuditEntryOut
  subject?: string
  memberName: (userId: string) => string | undefined
}

function EntryRow({ entry, subject, memberName }: EntryRowProps) {
  const [open, setOpen] = useState(false)
  const changes = fieldChanges(entry)
  const what = actionLabel(entry.action)
  const detailsId = `audit-${entry.id}`

  return (
    <Fragment>
      <tr className={TR}>
        <td className={cn(TD, 'py-1.5 pr-0 align-middle')}>
          {changes.length > 0 && (
            <Button
              variant="ghost"
              size="icon-sm"
              aria-expanded={open}
              aria-controls={detailsId}
              aria-label={`${open ? 'Hide' : 'Show'} changes: ${what}${subject ? ` ${subject}` : ''}`}
              onClick={() => setOpen((o) => !o)}
            >
              <ChevronRight
                aria-hidden
                className={cn('transition-transform', open && 'rotate-90')}
              />
            </Button>
          )}
        </td>
        <td className={cn(TD, 'align-middle text-sm whitespace-nowrap')}>
          <time dateTime={entry.created_at}>{formatTime(entry.created_at)}</time>
        </td>
        <td className={cn(TD, 'align-middle text-sm whitespace-nowrap')}>
          {entry.actor.full_name}
        </td>
        <td className={cn(TD, 'align-middle text-sm')}>{what}</td>
        <td className={cn(TD, 'max-w-72 align-middle font-mono text-xs break-all')}>{subject}</td>
      </tr>
      {open && (
        <tr id={detailsId} className="border-t bg-muted/25">
          <td />
          <td colSpan={4} className="px-4 py-3">
            <ChangeTable entry={entry} memberName={memberName} />
          </td>
        </tr>
      )}
    </Fragment>
  )
}

/** The changed fields, each with its value before and after; people by name where known. */
function ChangeTable({ entry, memberName }: Omit<EntryRowProps, 'subject'>) {
  const changes = fieldChanges(entry)
  const show = (field: string, value: unknown) =>
    (isPersonField(field) && typeof value === 'string' && memberName(value)) || formatValue(value)
  const hasBefore = changes.some((c) => 'before' in c)
  const hasAfter = changes.some((c) => 'after' in c)
  return (
    <table className="text-sm" aria-label="Changes">
      <thead>
        <tr className="text-xs text-muted-foreground">
          <th className="py-1 pr-6 text-left font-medium">Field</th>
          {hasBefore && <th className="py-1 pr-6 text-left font-medium">Before</th>}
          {hasAfter && <th className="py-1 text-left font-medium">After</th>}
        </tr>
      </thead>
      <tbody>
        {changes.map((c) => (
          <tr key={c.field} className="align-top">
            <th scope="row" className="py-1 pr-6 text-left font-normal text-muted-foreground">
              {fieldLabel(c.field)}
            </th>
            {hasBefore && (
              <td className="max-w-80 py-1 pr-6 break-words whitespace-pre-wrap">
                {show(c.field, c.before)}
              </td>
            )}
            {hasAfter && (
              <td className="max-w-80 py-1 font-medium break-words whitespace-pre-wrap">
                {show(c.field, c.after)}
              </td>
            )}
          </tr>
        ))}
      </tbody>
    </table>
  )
}
