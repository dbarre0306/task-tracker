import { ChevronsUpDownIcon } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { useOrgsListQuery } from '@/api/enhanced'
import { useAppDispatch, useAppSelector } from '@/app/store'
import { Button } from '@/components/ui/button'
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

/** Header menu to switch between the user's organizations or create a new one. */
export function OrgSwitcher() {
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const currentSlug = useAppSelector(selectCurrentOrgSlug)
  const { data } = useOrgsListQuery({})
  const [createOpen, setCreateOpen] = useState(false)

  const orgs = data?.orgs ?? []
  const current = orgs.find((o) => o.slug === currentSlug)

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger render={<Button variant="ghost" />}>
          {current?.name ?? 'Select organization'}
          <ChevronsUpDownIcon aria-hidden />
        </DropdownMenuTrigger>
        <DropdownMenuContent align="start">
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
                  </DropdownMenuItem>
                ))}
              </DropdownMenuGroup>
              <DropdownMenuSeparator />
            </>
          )}
          <DropdownMenuItem onClick={() => setCreateOpen(true)}>
            Create organization…
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
      <CreateOrgDialog open={createOpen} onOpenChange={setCreateOpen} />
    </>
  )
}
