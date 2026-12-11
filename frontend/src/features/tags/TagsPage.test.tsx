import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const org = (role: string) => ({
  id: '00000000-0000-4000-8000-000000000010',
  name: 'Acme',
  slug: 'acme',
  role,
})

const orgsAs = (role: string) =>
  http.get('/api/orgs.list', () =>
    HttpResponse.json({ ok: true, orgs: [org(role)], response_metadata: {} }),
  )

describe('TagsPage', () => {
  it.each(['owner', 'contributor'])('lets a %s open the new-tag dialog', async (role) => {
    server.use(orgsAs(role))
    renderApp(['/orgs/acme/tags'])
    expect(await screen.findByRole('heading', { name: 'Tags' })).toBeInTheDocument()
    expect(screen.getByText(/shared by every project in acme/i)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /new tag/i }))
    expect(await screen.findByRole('dialog', { name: /new tag/i })).toBeInTheDocument()
  })

  it('does not offer a viewer the new-tag button', async () => {
    server.use(orgsAs('viewer'))
    renderApp(['/orgs/acme/tags'])
    expect(await screen.findByRole('heading', { name: 'Tags' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /new tag/i })).not.toBeInTheDocument()
  })

  it('shows not-found for an org the user is not in', async () => {
    server.use(orgsAs('owner'))
    renderApp(['/orgs/nope/tags'])
    expect(await screen.findByText(/page not found/i)).toBeInTheDocument()
  })

  it.each(['owner', 'viewer'])(
    'is reachable from the rail and the org page for a %s',
    async (role) => {
      server.use(orgsAs(role))
      renderApp(['/orgs/acme'])
      const rail = await screen.findByRole('navigation', { name: 'Organization' })
      expect(within(rail).getByRole('link', { name: 'Tags' })).toHaveAttribute(
        'href',
        '/orgs/acme/tags',
      )
      expect(
        screen.getByRole('link', { name: /label tasks across every project/i }),
      ).toHaveAttribute('href', '/orgs/acme/tags')
    },
  )
})
