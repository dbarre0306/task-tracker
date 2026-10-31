import { render } from '@testing-library/react'
import { ThemeProvider } from 'next-themes'
import { Provider } from 'react-redux'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { routes } from '@/app/router'
import { makeStore } from '@/app/store'

/** Render the real route tree with a fresh store and an in-memory router. */
export function renderApp(initialEntries: string[] = ['/']) {
  const store = makeStore()
  const router = createMemoryRouter(routes, { initialEntries })
  return {
    store,
    ...render(
      <Provider store={store}>
        <ThemeProvider attribute="class" defaultTheme="light">
          <RouterProvider router={router} />
        </ThemeProvider>
      </Provider>,
    ),
  }
}
