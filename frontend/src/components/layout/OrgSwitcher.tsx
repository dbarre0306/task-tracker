import { CheckIcon, ChevronsUpDownIcon, PlusIcon } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { useOrgsListQuery } from '@/api/enhanced'
import { useAppDispatch, useAppSelector } from '@/app/store'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { CreateOrgDialog } from '@/features/orgs/CreateOrgDialog'
import { selectCurrentOrgSlug, setCurrentOrgSlug } from '@/ui/uiSlice'
import { useCurrentPlace } from './useCurrentPlace'

/** Sidebar menu to switch between the user's organizations or create a new one. */
export function OrgSwitcher() {
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const currentSlug = useAppSelector(selectCurrentOrgSlug)
  const { data } = useOrgsListQuery({})
  const [createOpen, setCreateOpen] = useState(false)

  const orgs = data?.orgs ?? []
  // The org in the address wins; elsewhere (home, not found) show the remembered one.
  const current = useCurrentPlace().org ?? orgs.find((o) => o.slug === currentSlug)

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger
          className={
            'flex h-11 w-full items-center gap-2.5 rounded-lg border border-sidebar-border ' +
            'bg-sidebar-accent/40 px-2 text-left text-sm font-medium text-white outline-none ' +
            'transition-colors hover:bg-sidebar-accent focus-visible:ring-2 ' +
            'focus-visible:ring-sidebar-ring'
          }
        >
          <OrgMonogram name={current?.name} />
          <span className="min-w-0 flex-1 truncate">{current?.name ?? 'Select organization'}</span>
          <ChevronsUpDownIcon aria-hidden className="size-4 shrink-0 opacity-60" />
        </DropdownMenuTrigger>
        <DropdownMenuContent align="start" className="min-w-56">
          {orgs.length > 0 && (
            <>
              <DropdownMenuGroup>
                <DropdownMenuLabel>Organizations</DropdownMenuLabel>
                {orgs.map((org) => (
                  <DropdownMenuItem
                    key={org.id}
                    onClick={() => {
                      dispatch(setCurrentOrgSlug(org.slug))
                      void navigate(`/orgs/${org.slug}`)
                    }}
                  >
                    {org.name}
                    {org.slug === current?.slug && (
                      <CheckIcon aria-hidden className="ml-auto size-4" />
                    )}
                  </DropdownMenuItem>
                ))}
              </DropdownMenuGroup>
              <DropdownMenuSeparator />
            </>
          )}
          <DropdownMenuItem onClick={() => setCreateOpen(true)}>
            <PlusIcon aria-hidden className="size-4" />
            Create organization…
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <CreateOrgDialog open={createOpen} onOpenChange={setCreateOpen} />
    </>
  )
}

/** The org's first letter on a marigold tile; a dashed tile while none is chosen. */
function OrgMonogram({ name }: { name?: string }) {
  if (!name) {
    return (
      <span
        aria-hidden
        className="size-7 shrink-0 rounded-md border border-dashed border-white/30"
      />
    )
  }
  return (
    <span
      aria-hidden
      className={
        'grid size-7 shrink-0 place-items-center rounded-md bg-signal font-heading text-sm ' +
        'font-bold text-signal-foreground'
      }
    >
      {name.charAt(0).toUpperCase()}
    </span>
  )
}
