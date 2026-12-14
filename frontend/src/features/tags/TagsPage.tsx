import { Check, Minus, Pencil, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { useParams, useSearchParams } from 'react-router'
import type { TagListItemOut, TagSort } from '@/api/generated'
import { useTeamsListQuery, useTagsListQuery } from '@/api/enhanced'
import { DataTable, EmptyState, TD, TH, TR } from '@/components/DataTable'
import { PageHeader } from '@/components/layout/PageHeader'
import { RowActionButton } from '@/components/RowActionButton'
import { SearchBox } from '@/components/SearchBox'
import { SortHeader } from '@/components/SortHeader'
import { TagChip } from '@/components/TagChip'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { cn } from '@/lib/utils'
import { CreateTagDialog } from './CreateTagDialog'
import { DeleteTagDialog } from './DeleteTagDialog'
import { EditTagDialog } from './EditTagDialog'
import { MAX_TAGS_PER_TEAM } from './schemas'
import { StateFilter } from './StateFilter'
import {
  MAX_ROWS,
  SEARCH_MAX,
  afterHeaderClick,
  parseTableView,
  toSearchParams,
  withMoreRows,
  withSearch,
  withState,
  type TableView,
} from './tableView'

/** The most tags.list sends at once; a team has fewer than this (MAX_TAGS_PER_TEAM). */
const COUNT_LIMIT = 100

export function TagsPage() {
  const { teamSlug } = useParams()
  const { data, isLoading, isFetching, isError } = useTeamsListQuery({})
  const team = data?.teams.find((o) => o.slug === teamSlug)

  // Owners curate the team's tags; everyone else reads them.
  if (team) return <Tags teamId={team.id} teamName={team.name} canManage={team.role === 'owner'} />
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

interface TagsProps {
  teamId: string
  teamName: string
  /** Owners may create and edit tags. */
  canManage: boolean
}

function Tags({ teamId, teamName, canManage }: TagsProps) {
  const [searchParams, setSearchParams] = useSearchParams()
  const view = parseTableView(searchParams)
  // All the team's tags whatever the table shows, for the owner's count: the cap keeps it well
  // under one page. Asked first, so the table's own request is the last one sent.
  const { data: everyTag } = useTagsListQuery({ teamId, limit: COUNT_LIMIT }, { skip: !canManage })
  const tagCount = everyTag?.tags.length
  const atLimit = tagCount !== undefined && isAtTagLimit(tagCount)
  const { data, isLoading, isError } = useTagsListQuery({
    teamId,
    // An empty search is left out of the request rather than sent empty.
    search: view.search || undefined,
    active: view.state,
    sort: view.sort,
    dir: view.dir,
    limit: view.rows,
  })
  const [creating, setCreating] = useState(false)
  const [editing, setEditing] = useState<TagListItemOut | null>(null)
  const [deleting, setDeleting] = useState<TagListItemOut | null>(null)
  const actions = canManage ? { onEdit: setEditing, onDelete: setDeleting } : undefined
  const show = (next: TableView, replace = false) =>
    setSearchParams(toSearchParams(next), { replace })
  const sortBy = (column: TagSort) => ({
    sorted: view.sort === column ? view.dir : undefined,
    onSort: () => show(afterHeaderClick(view, column)),
  })

  return (
    <section className="space-y-6">
      <PageHeader
        title="Tags"
        description={
          <>
            Shared by every project in {teamName}.
            {canManage && tagCount !== undefined && (
              <>
                {' '}
                {tagCount} of {MAX_TAGS_PER_TEAM} tags used.
              </>
            )}
          </>
        }
        actions={
          canManage && (
            <Button
              size="lg"
              disabled={atLimit}
              aria-describedby={atLimit ? 'tag-limit-note' : undefined}
              onClick={() => setCreating(true)}
            >
              <Plus aria-hidden />
              Create tag
            </Button>
          )
        }
      />
      {canManage && atLimit && (
        <p id="tag-limit-note" className="text-sm text-muted-foreground">
          {teamName} has all {MAX_TAGS_PER_TEAM} of its tags, inactive ones included. Delete one to
          make room for another.
        </p>
      )}
      {isLoading && <Skeleton className="h-24 w-full" />}
      {isError && (
        <p role="alert" className="text-destructive">
          Could not load tags.
        </p>
      )}
      <div role="search" className="flex flex-wrap items-center gap-3">
        <SearchBox
          label="Search tags"
          placeholder="Search name"
          maxLength={SEARCH_MAX}
          search={view.search}
          // Keystrokes replace the address instead of piling up history entries.
          onSearch={(search) => show(withSearch(view, search), true)}
        />
        <StateFilter value={view.state} onChange={(state) => show(withState(view, state))} />
      </div>
      {data && data.tags.length === 0 && <EmptyState>{emptyMessage(view)}</EmptyState>}
      {data && data.tags.length > 0 && (
        <DataTable>
          <thead>
            <tr>
              <SortHeader label="Name" {...sortBy('name')} />
              <SortHeader label="Active" {...sortBy('active')} />
              <th className={cn(TH, 'text-right')}>Tasks</th>
              {actions && (
                <th className={TH}>
                  <span className="sr-only">Actions</span>
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            <TagRows tags={data.tags} actions={actions} />
          </tbody>
        </DataTable>
      )}
      {data?.has_more && view.rows < MAX_ROWS && (
        <Button variant="outline" onClick={() => show(withMoreRows(view))}>
          Load more
        </Button>
      )}
      {data?.has_more && view.rows >= MAX_ROWS && (
        <p className="text-sm text-muted-foreground">
          Showing the first {MAX_ROWS} tags. Search to narrow the list.
        </p>
      )}
      {canManage && (
        <>
          <CreateTagDialog open={creating} teamId={teamId} onOpenChange={setCreating} />
          <EditTagDialog tag={editing} onClose={() => setEditing(null)} />
          <DeleteTagDialog tag={deleting} onClose={() => setDeleting(null)} />
        </>
      )}
    </section>
  )
}

/** The team has every tag it may, so another can't be created. */
function isAtTagLimit(tagCount: number): boolean {
  return tagCount >= MAX_TAGS_PER_TEAM
}

/** Why the table is empty: nothing created yet, or nothing left after the search or state. */
function emptyMessage(view: TableView): string {
  if (view.search) return 'No tags match this search.'
  if (view.state === 'active') return 'No active tags.'
  if (view.state === 'inactive') return 'No inactive tags.'
  return 'No tags yet.'
}

interface RowActions {
  onEdit: (tag: TagListItemOut) => void
  onDelete: (tag: TagListItemOut) => void
}

interface RowsProps {
  tags: TagListItemOut[]
  /** Set only for owners; without it the rows have no actions. */
  actions?: RowActions
}

function TagRows({ tags, actions }: RowsProps) {
  return (
    <>
      {tags.map((t) => (
        <tr key={t.id} className={TR}>
          {/* Inactive tags fade back (a normal state, not an error); their actions don't. */}
          <td className={cn(TD, 'py-2.5 align-middle', !t.is_active && 'opacity-60')}>
            <TagChip name={t.name} color={t.color} />
          </td>
          <td className={cn(TD, 'align-middle', !t.is_active && 'opacity-60')}>
            <ActiveMark active={t.is_active} />
          </td>
          <td
            className={cn(TD, 'text-right align-middle tabular-nums', !t.is_active && 'opacity-60')}
          >
            {t.task_count}
          </td>
          {actions && (
            <td className={cn(TD, 'py-1 text-right align-middle whitespace-nowrap')}>
              <RowActionButton
                icon={Pencil}
                tooltip="Edit"
                label={`Edit ${t.name}`}
                onClick={() => actions.onEdit(t)}
              />
              <RowActionButton
                icon={Trash2}
                tooltip="Delete"
                label={`Delete ${t.name}`}
                onClick={() => actions.onDelete(t)}
              />
            </td>
          )}
        </tr>
      ))}
    </>
  )
}

/** A check for active, a grey dash for inactive; the words are there for screen readers. */
function ActiveMark({ active }: { active: boolean }) {
  const Icon = active ? Check : Minus
  return (
    <span className="inline-flex">
      <Icon
        aria-hidden
        strokeWidth={active ? 2.5 : 2}
        className={cn('size-4', active ? 'text-tag-green-foreground' : 'text-muted-foreground')}
      />
      <span className="sr-only">{active ? 'Active' : 'Inactive'}</span>
    </span>
  )
}
