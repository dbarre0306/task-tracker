import { useNavigate } from 'react-router'
import { api, useAuthLogoutMutation } from '@/api/enhanced'
import { useAppDispatch, useAppSelector } from '@/app/store'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { clearSession, selectCurrentUser } from './authSlice'

export function UserMenu() {
  const user = useAppSelector(selectCurrentUser)
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const [logout] = useAuthLogoutMutation()

  const onLogout = async () => {
    try {
      await logout({ authLogoutRequest: {} }).unwrap()
    } catch {
      // Always sign out locally, even if the request failed.
    }
    dispatch(clearSession())
    dispatch(api.util.resetApiState())
    void navigate('/login', { replace: true })
  }

  if (!user) return null
  return (
    <DropdownMenu>
      <DropdownMenuTrigger render={<Button variant="ghost" />}>{user.full_name}</DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuItem onClick={() => void onLogout()}>Log out</DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
