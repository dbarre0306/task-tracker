import type { UserOut, WorkspaceOut } from '@/api/generated'

/** The signed-in user `renderApp` starts with. */
export const testUser: UserOut = {
  id: '00000000-0000-4000-8000-000000000001',
  email: 'a@b.co',
  full_name: 'Ada Lovelace',
}

/** The test user's workspace, as the default `users.me` handler returns it. */
export const testWorkspace: WorkspaceOut = {
  id: '00000000-0000-4000-8000-0000000000aa',
  name: 'Blue Harbor',
}
