import { CircleHelp, LogOutIcon } from 'lucide-react'
import { Link } from 'react-router'
import { useAppSelector } from '@/app/store'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { selectCurrentUser } from '@/auth/authSlice'
import { useLogout } from '@/auth/useLogout'

function initialsOf(fullName: string): string {
  const parts = fullName.trim().split(/\s+/)
  return (
    (parts[0]?.[0] ?? '') + (parts.length > 1 ? parts[parts.length - 1][0] : '')
  ).toUpperCase()
}

/** The signed-in user at the foot of the sidebar, with Help and the sign-out action. */
export function UserMenu() {
  const user = useAppSelector(selectCurrentUser)
  const logout = useLogout()

  if (!user) return null
  return (
    <DropdownMenu>
      <DropdownMenuTrigger
        className={
          'flex h-10 min-w-0 flex-1 items-center gap-2.5 rounded-md px-1.5 text-left text-sm ' +
          'text-sidebar-foreground outline-none transition-colors hover:bg-sidebar-accent ' +
          'hover:text-white focus-visible:ring-2 focus-visible:ring-sidebar-ring'
        }
      >
        <span
          aria-hidden
          className={
            'grid size-7 shrink-0 place-items-center rounded-full bg-sidebar-accent ' +
            'text-[0.7rem] font-semibold text-white'
          }
        >
          {initialsOf(user.full_name)}
        </span>
        <span className="truncate">{user.full_name}</span>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" side="top" className="min-w-56">
        <DropdownMenuGroup>
          <DropdownMenuLabel className="truncate">{user.email}</DropdownMenuLabel>
        </DropdownMenuGroup>
        <DropdownMenuSeparator />
        <DropdownMenuItem render={<Link to="/help" />}>
          <CircleHelp aria-hidden className="size-4" />
          Help
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem onClick={() => void logout()}>
          <LogOutIcon aria-hidden className="size-4" />
          Sign out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
