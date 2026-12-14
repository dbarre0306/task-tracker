import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it } from 'vitest'
import type { TagListItemOut } from '@/api/generated'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const teamId = '00000000-0000-4000-8000-000000000010'

const team = (role: string) => ({ id: teamId, name: 'Acme', slug: 'acme', role })

const teamsAs = (role: string) =>
  http.get('/api/teams.list', () =>
    HttpResponse.json({ ok: true, teams: [team(role)], response_metadata: {} }),
  )

let nextId = 0
const tag = (
  name: string,
  is_active = true,
  color: TagListItemOut['color'] = 'red',
  task_count = 0,
): TagListItemOut => ({
  id: `00000000-0000-4000-8000-${String(++nextId).padStart(12, '0')}`,
  team_id: teamId,
  name,
  color,
  is_active,
  task_count,
})

/** Answers tags.list with `tags` and records each request's query string. */
function tagsList(tags: TagListItemOut[], hasMore = false) {
  const requests: URLSearchParams[] = []
  server.use(
    http.get('/api/tags.list', ({ request }) => {
      requests.push(new URL(request.url).searchParams)
      return HttpResponse.json({ ok: true, tags, has_more: hasMore })
    }),
  )
  return requests
}

const last = (requests: URLSearchParams[]) => Object.fromEntries(requests.at(-1)!)

describe('TagsPage', () => {
  it('lists the tags with a check for active and a dash for inactive', async () => {
    server.use(teamsAs('viewer'))
    tagsList([tag('Bug'), tag('Legacy', false)])
    renderApp(['/teams/acme/tags'])

    const rows = await screen.findAllByRole('row')
    expect(rows).toHaveLength(3)
    expect(within(rows[1]).getByText('Bug')).toBeInTheDocument()
    expect(within(rows[1]).getByText('Active')).toBeInTheDocument()
    expect(within(rows[2]).getByText('Legacy')).toBeInTheDocument()
    expect(within(rows[2]).getByText('Inactive')).toBeInTheDocument()
  })

  it('asks for all tags by name, A to Z, by default', async () => {
    server.use(teamsAs('owner'))
    const requests = tagsList([])
    renderApp(['/teams/acme/tags'])

    expect(await screen.findByText('No tags yet.')).toBeInTheDocument()
    expect(last(requests)).toEqual({
      team_id: teamId,
      active: 'all',
      sort: 'name',
      dir: 'asc',
      limit: '25',
    })
  })

  it('filters by state from the switch and keeps it in the address', async () => {
    server.use(teamsAs('owner'))
    const requests = tagsList([])
    const { router } = renderApp(['/teams/acme/tags'])
    await screen.findByText('No tags yet.')

    await userEvent.click(screen.getByRole('radio', { name: 'Inactive' }))

    await waitFor(() => expect(last(requests).active).toBe('inactive'))
    expect(router.state.location.search).toBe('?state=inactive')
    expect(await screen.findByText('No inactive tags.')).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: 'Inactive' })).toBeChecked()
  })

  it('sorts by the active column when its header is clicked', async () => {
    server.use(teamsAs('owner'))
    const requests = tagsList([tag('Bug')])
    renderApp(['/teams/acme/tags'])
    await screen.findByText('Bug')

    await userEvent.click(screen.getByRole('button', { name: /active/i }))

    await waitFor(() => expect(last(requests)).toMatchObject({ sort: 'active', dir: 'asc' }))
  })

  it('searches by name', async () => {
    server.use(teamsAs('owner'))
    const requests = tagsList([])
    renderApp(['/teams/acme/tags?search=bug'])

    expect(await screen.findByText('No tags match this search.')).toBeInTheDocument()
    expect(last(requests).search).toBe('bug')
    expect(screen.getByRole('searchbox', { name: 'Search tags' })).toHaveValue('bug')
  })

  it('loads more rows when the server says more follow', async () => {
    server.use(teamsAs('owner'))
    const requests = tagsList([tag('Bug')], true)
    renderApp(['/teams/acme/tags'])

    await userEvent.click(await screen.findByRole('button', { name: 'Load more' }))

    await waitFor(() => expect(last(requests).limit).toBe('50'))
  })

  it('lets an owner open the create-tag dialog', async () => {
    server.use(teamsAs('owner'))
    tagsList([])
    renderApp(['/teams/acme/tags'])
    expect(await screen.findByRole('heading', { name: 'Tags' })).toBeInTheDocument()
    expect(screen.getByText(/shared by every project in acme/i)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /create tag/i }))
    expect(await screen.findByRole('dialog', { name: /create tag/i })).toBeInTheDocument()
  })

  it('refreshes the list after a tag is created', async () => {
    server.use(teamsAs('owner'))
    const requests = tagsList([])
    server.use(
      http.post('/api/tags.create', () => HttpResponse.json({ ok: true, tag: tag('Bug') })),
    )
    renderApp(['/teams/acme/tags'])
    await screen.findByText('No tags yet.')
    const before = requests.length

    await userEvent.click(screen.getByRole('button', { name: /create tag/i }))
    await userEvent.type(await screen.findByLabelText('Name'), 'Bug')
    await userEvent.click(screen.getByRole('button', { name: /^create$/i }))

    await waitFor(() => expect(requests.length).toBeGreaterThan(before))
  })

  it('lets an owner edit a tag from its row and refreshes the list', async () => {
    server.use(teamsAs('owner'))
    const requests = tagsList([tag('Bug')])
    server.use(
      http.post('/api/tags.update', () =>
        HttpResponse.json({ ok: true, tag: { ...tag('Bug'), is_active: false } }),
      ),
    )
    renderApp(['/teams/acme/tags'])
    await userEvent.click(await screen.findByRole('button', { name: 'Edit Bug' }))
    expect(await screen.findByRole('dialog', { name: /edit tag/i })).toBeInTheDocument()
    const before = requests.length

    await userEvent.click(screen.getByRole('switch', { name: 'Active' }))
    await userEvent.click(screen.getByRole('button', { name: /^save$/i }))

    await waitFor(() => expect(requests.length).toBeGreaterThan(before))
  })

  it.each(['contributor', 'viewer'])('offers a %s no edit or delete buttons', async (role) => {
    server.use(teamsAs(role))
    tagsList([tag('Bug')])
    renderApp(['/teams/acme/tags'])
    expect(await screen.findByText('Bug')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Edit Bug' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Delete Bug' })).not.toBeInTheDocument()
  })

  it('shows how many tasks have each tag', async () => {
    server.use(teamsAs('viewer'))
    tagsList([tag('Bug', true, 'red', 14), tag('Docs')])
    renderApp(['/teams/acme/tags'])

    const rows = await screen.findAllByRole('row')
    expect(within(rows[0]).getByRole('columnheader', { name: 'Tasks' })).toBeInTheDocument()
    expect(within(rows[1]).getByText('14')).toBeInTheDocument()
    expect(within(rows[2]).getByText('0')).toBeInTheDocument()
  })

  it('lets an owner delete a tag from its row after confirming, and refreshes', async () => {
    server.use(teamsAs('owner'))
    const bug = tag('Bug', true, 'red', 2)
    const requests = tagsList([bug])
    const sent: unknown[] = []
    server.use(
      http.post('/api/tags.delete', async ({ request }) => {
        sent.push(await request.json())
        return HttpResponse.json({ ok: true })
      }),
    )
    renderApp(['/teams/acme/tags'])
    await userEvent.click(await screen.findByRole('button', { name: 'Delete Bug' }))
    const dialog = await screen.findByRole('dialog', { name: /delete tag bug/i })
    expect(dialog).toHaveTextContent(/removed from 2 tasks/)
    const before = requests.length

    await userEvent.click(within(dialog).getByRole('button', { name: /^delete$/i }))

    await waitFor(() => expect(sent).toEqual([{ tag_id: bug.id }]))
    await waitFor(() => expect(requests.length).toBeGreaterThan(before))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })

  it.each(['contributor', 'viewer'])('does not offer a %s the create-tag button', async (role) => {
    server.use(teamsAs(role))
    tagsList([])
    renderApp(['/teams/acme/tags'])
    expect(await screen.findByRole('heading', { name: 'Tags' })).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /create tag/i })).not.toBeInTheDocument()
  })

  describe('the cap on tags', () => {
    const tags = (n: number) => Array.from({ length: n }, (_, i) => tag(`Tag ${i}`, i > 0))

    it('tells an owner how many of the tags are used', async () => {
      server.use(teamsAs('owner'))
      tagsList(tags(3))
      renderApp(['/teams/acme/tags'])

      expect(await screen.findByText(/3 of 10 tags used/)).toBeVisible()
      expect(screen.getByRole('button', { name: /create tag/i })).toBeEnabled()
    })

    it('stops an owner creating more once the team has them all, inactive ones too', async () => {
      server.use(teamsAs('owner'))
      tagsList(tags(10))
      renderApp(['/teams/acme/tags'])

      expect(await screen.findByText(/10 of 10 tags used/)).toBeVisible()
      const create = screen.getByRole('button', { name: /create tag/i })
      expect(create).toBeDisabled()
      expect(create).toHaveAccessibleDescription(/has all 10 of its tags, inactive ones included/)
    })

    it('counts whatever the table is filtered to', async () => {
      server.use(teamsAs('owner'))
      const requests = tagsList(tags(10))
      renderApp(['/teams/acme/tags?state=active&search=x'])

      expect(await screen.findByText(/10 of 10 tags used/)).toBeVisible()
      expect(requests.map((r) => Object.fromEntries(r))).toContainEqual({
        team_id: teamId,
        limit: '100',
      })
    })

    it('shows a viewer no count', async () => {
      server.use(teamsAs('viewer'))
      tagsList(tags(10))
      renderApp(['/teams/acme/tags'])

      expect(await screen.findByText('Tag 0')).toBeVisible()
      expect(screen.queryByText(/tags used/)).not.toBeInTheDocument()
    })
  })

  it('shows not-found for a team the user is not in', async () => {
    server.use(teamsAs('owner'))
    renderApp(['/teams/nope/tags'])
    expect(await screen.findByText(/page not found/i)).toBeInTheDocument()
  })

  it.each(['owner', 'viewer'])('is reachable from the rail for a %s', async (role) => {
    server.use(teamsAs(role))
    renderApp(['/teams/acme/tags'])
    const rail = await screen.findByRole('navigation', { name: 'Team' })
    expect(within(rail).getByRole('link', { name: 'Tags' })).toHaveAttribute(
      'href',
      '/teams/acme/tags',
    )
  })
})
