import { screen, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'

describe('RequireAuth', () => {
  it('redirects anonymous users to /login', async () => {
    const { router } = renderApp(['/'], 'anonymous')
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
    expect(router.state.location.state).toMatchObject({ from: { pathname: '/' } })
  })

  it('shows a skeleton while status is unknown', () => {
    const { router } = renderApp(['/'], 'unknown')
    expect(screen.getByTestId('auth-skeleton')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/')
    expect(screen.queryByText('Task Tracker')).not.toBeInTheDocument()
  })

  it('renders the shell when authenticated', async () => {
    renderApp(['/'])
    // The rail is headed by the workspace's name.
    expect(await screen.findByText('Blue Harbor')).toBeInTheDocument()
  })
})
