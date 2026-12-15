import { act, screen, waitFor, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const teams = [
  { id: '00000000-0000-4000-8000-000000000010', name: 'Acme', slug: 'acme', role: 'owner' },
]

function crumbLabels() {
  const nav = screen.getByRole('navigation', { name: 'Breadcrumb' })
  return within(nav)
    .getAllByRole('listitem')
    .map((li) => li.textContent)
}

describe('Breadcrumbs', () => {
  it.each(['/people', '/'])('leaves the team out after moving from it to %s', async (to) => {
    server.use(
      http.get('/api/teams.list', () =>
        HttpResponse.json({ ok: true, teams, response_metadata: {} }),
      ),
      http.get('/api/users.list', () =>
        HttpResponse.json({ ok: true, people: [], has_more: false }),
      ),
    )
    const { router } = renderApp(['/teams/acme/projects'])
    await waitFor(() => expect(crumbLabels()).toEqual(['Blue Harbor', 'Acme', 'Projects']))
    await act(() => router.navigate(to))
    const page = to === '/' ? 'Dashboard' : 'People'
    await waitFor(() => expect(crumbLabels()).toEqual(['Blue Harbor', page]))
  })
})
