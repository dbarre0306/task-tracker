import { render } from '@testing-library/react'
import { ThemeProvider } from 'next-themes'
import { Provider } from 'react-redux'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { routes } from '@/app/router'
import { makeStore } from '@/app/store'
import { clearSession, setSession } from '@/features/auth/authSlice'

export const testUser = {
  id: '00000000-0000-4000-8000-000000000001',
  email: 'a@b.co',
  full_name: 'Ada Lovelace',
}

/**
 * Render the real route tree with a fresh store and an in-memory router.
 * `auth` presets the session: 'authenticated' (default), 'anonymous', or 'unknown' (untouched).
 */
export function renderApp(
  initialEntries: string[] = ['/'],
  auth: 'authenticated' | 'anonymous' | 'unknown' = 'authenticated',
) {
  const store = makeStore()
  if (auth === 'authenticated') store.dispatch(setSession({ accessToken: 't', user: testUser }))
  if (auth === 'anonymous') store.dispatch(clearSession())
  const router = createMemoryRouter(routes, { initialEntries })
  return {
    store,
    router,
    ...render(
      <Provider store={store}>
        <ThemeProvider attribute="class" defaultTheme="light">
          <RouterProvider router={router} />
        </ThemeProvider>
      </Provider>,
    ),
  }
}
