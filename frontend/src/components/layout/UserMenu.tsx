import { useAppSelector } from '@/app/store'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { selectCurrentUser } from '@/features/auth/authSlice'
import { useLogout } from '@/features/auth/useLogout'

export function UserMenu() {
  const user = useAppSelector(selectCurrentUser)
  const logout = useLogout()

  if (!user) return null
  return (
    <DropdownMenu>
      <DropdownMenuTrigger render={<Button variant="ghost" />}>{user.full_name}</DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuItem onClick={() => void logout()}>Log out</DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
