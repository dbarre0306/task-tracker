import { screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { server } from '@/test/server'
import { renderApp } from '@/test/render'

describe('HomePage', () => {
  it('shows "API connected" when api.test succeeds', async () => {
    renderApp()
    expect(await screen.findByText('API connected')).toBeInTheDocument()
  })

  it('shows an error when the API is unreachable', async () => {
    server.use(http.post('/api/api.test', () => HttpResponse.error()))
    renderApp()
    expect(await screen.findByText('API unreachable')).toBeInTheDocument()
  })

  it('renders the 404 page for unknown routes', async () => {
    renderApp(['/nope'])
    expect(await screen.findByText('Page not found')).toBeInTheDocument()
  })
})
