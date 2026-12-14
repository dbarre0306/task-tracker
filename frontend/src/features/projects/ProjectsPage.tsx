import { Pencil, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router'
import type { ProjectOut, ProjectSort } from '@/api/generated'
import { useTeamsListQuery, useProjectsListQuery } from '@/api/enhanced'
import { DataTable, EmptyState, TD, TH, TR } from '@/components/DataTable'
import { KeyStamp } from '@/components/KeyStamp'
import { PageHeader } from '@/components/layout/PageHeader'
import { RowActionButton } from '@/components/RowActionButton'
import { SearchBox } from '@/components/SearchBox'
import { SortHeader } from '@/components/SortHeader'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { NotFoundPage } from '@/features/home/NotFoundPage'
import { cn } from '@/lib/utils'
import { CreateProjectDialog } from './CreateProjectDialog'
import { DeleteProjectDialog } from './DeleteProjectDialog'
import { RenameProjectDialog } from './RenameProjectDialog'
import {
  MAX_ROWS,
  SEARCH_MAX,
  afterHeaderClick,
  parseTableView,
  toSearchParams,
  withMoreRows,
  withSearch,
  type TableView,
} from './tableView'

export function ProjectsPage() {
  const { teamSlug } = useParams()
  const { data, isLoading, isFetching, isError } = useTeamsListQuery({})
  const team = data?.teams.find((o) => o.slug === teamSlug)

  if (team)
    return (
      <ProjectsList
        teamId={team.id}
        teamName={team.name}
        canCreate={team.role !== 'viewer'}
        canDelete={team.role === 'owner'}
      />
    )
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

interface ListProps {
  teamId: string
  teamName: string
  canCreate: boolean
  canDelete: boolean
}

function ProjectsList({ teamId, teamName, canCreate, canDelete }: ListProps) {
  const [searchParams, setSearchParams] = useSearchParams()
  const view = parseTableView(searchParams)
  const { data, isLoading, isError } = useProjectsListQuery({
    teamId,
    // An empty search is left out of the request rather than sent empty.
    search: view.search || undefined,
    sort: view.sort,
    dir: view.dir,
    limit: view.rows,
  })
  const [creating, setCreating] = useState(false)
  const [renaming, setRenaming] = useState<ProjectOut | null>(null)
  const [deleting, setDeleting] = useState<ProjectOut | null>(null)
  const onRename = canCreate ? setRenaming : undefined
  const onDelete = canDelete ? setDeleting : undefined
  const show = (next: TableView, replace = false) =>
    setSearchParams(toSearchParams(next), { replace })
  const sortBy = (column: ProjectSort) => ({
    sorted: view.sort === column ? view.dir : undefined,
    onSort: () => show(afterHeaderClick(view, column)),
  })

  return (
    <section className="space-y-6">
      <PageHeader
        title="Projects"
        description={`Every project in ${teamName}.`}
        actions={
          canCreate && (
            <Button size="lg" onClick={() => setCreating(true)}>
              <Plus aria-hidden />
              Create project
            </Button>
          )
        }
      />
      {isLoading && <Skeleton className="h-24 w-full" />}
      {isError && (
        <p role="alert" className="text-destructive">
          Could not load projects.
        </p>
      )}
      <div role="search">
        <SearchBox
          label="Search projects"
          placeholder="Search ID or name"
          maxLength={SEARCH_MAX}
          search={view.search}
          // Keystrokes replace the address instead of piling up history entries.
          onSearch={(search) => show(withSearch(view, search), true)}
        />
      </div>
      {data && data.projects.length === 0 && (
        <EmptyState>
          {view.search ? 'No projects match this search.' : 'No projects yet.'}
        </EmptyState>
      )}
      {data && data.projects.length > 0 && (
        <DataTable>
          <thead>
            <tr>
              <SortHeader label="ID" {...sortBy('key')} />
              <SortHeader label="Name" {...sortBy('name')} />
              {onRename && (
                <th className={TH}>
                  <span className="sr-only">Actions</span>
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            <ProjectRows projects={data.projects} onRename={onRename} onDelete={onDelete} />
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
          Showing the first {MAX_ROWS} projects. Search to narrow the list.
        </p>
      )}
      <CreateProjectDialog open={creating} teamId={teamId} onOpenChange={setCreating} />
      <RenameProjectDialog project={renaming} onClose={() => setRenaming(null)} />
      <DeleteProjectDialog project={deleting} onClose={() => setDeleting(null)} />
    </section>
  )
}

interface RowsProps {
  projects: ProjectOut[]
  /** Set only for people who may rename; without it the rows have no actions. */
  onRename?: (project: ProjectOut) => void
  /** Set only for owners. */
  onDelete?: (project: ProjectOut) => void
}

function ProjectRows({ projects, onRename, onDelete }: RowsProps) {
  return (
    <>
      {projects.map((p) => (
        <tr key={p.id} className={TR}>
          <td className={cn(TD, 'py-2.5 align-middle')}>
            <Link
              to={`${p.key}/tasks`}
              className={
                'inline-flex rounded-md outline-none focus-visible:ring-2 focus-visible:ring-ring'
              }
            >
              <KeyStamp projectKey={p.key} className="transition-transform hover:-translate-y-px" />
            </Link>
          </td>
          <td className={cn(TD, 'align-middle font-medium')}>{p.name}</td>
          {onRename && (
            <td className={cn(TD, 'py-1 text-right align-middle whitespace-nowrap')}>
              <RowActionButton
                icon={Pencil}
                tooltip="Rename"
                label={`Rename ${p.name}`}
                onClick={() => onRename(p)}
              />
              {onDelete && (
                <RowActionButton
                  icon={Trash2}
                  tooltip="Delete"
                  label={`Delete ${p.name}`}
                  onClick={() => onDelete(p)}
                />
              )}
            </td>
          )}
        </tr>
      ))}
    </>
  )
}
