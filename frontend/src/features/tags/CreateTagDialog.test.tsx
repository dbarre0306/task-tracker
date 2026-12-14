import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { Provider } from 'react-redux'
import { describe, expect, it, vi } from 'vitest'
import { makeStore } from '@/app/store'
import { server } from '@/test/server'
import { CreateTagDialog } from './CreateTagDialog'

const teamId = '00000000-0000-4000-8000-000000000010'
const tag = {
  id: '00000000-0000-4000-8000-000000000201',
  team_id: teamId,
  name: 'Bug',
  color: 'red',
  is_active: true,
}

function setup(onOpenChange = vi.fn()) {
  render(
    <Provider store={makeStore()}>
      <CreateTagDialog open teamId={teamId} onOpenChange={onOpenChange} />
    </Provider>,
  )
  return { onOpenChange, u: userEvent.setup() }
}

const reject = (status: number, error: string) =>
  http.post('/api/tags.create', () =>
    HttpResponse.json({ ok: false, error, message: 'x', details: null }, { status }),
  )

function spyOnCreate() {
  const spy = vi.fn()
  server.use(
    http.post('/api/tags.create', () => {
      spy()
      return HttpResponse.json({ ok: true, tag })
    }),
  )
  return spy
}

describe('CreateTagDialog', () => {
  it('starts with gray picked and offers the whole palette', async () => {
    setup()
    expect(await screen.findByRole('radio', { name: 'Gray' })).toBeChecked()
    expect(screen.getAllByRole('radio')).toHaveLength(10)
  })

  it('sends the team, trimmed name and picked color, then closes', async () => {
    let body: unknown
    server.use(
      http.post('/api/tags.create', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json({ ok: true, tag })
      }),
    )
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), '  Bug ')
    await u.click(screen.getByRole('radio', { name: 'Red' }))
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    await waitFor(() => expect(onOpenChange).toHaveBeenCalledWith(false))
    expect(body).toEqual({ team_id: teamId, name: 'Bug', color: 'red' })
  })

  it('previews the chip as the name is typed', async () => {
    const { u } = setup()
    expect(await screen.findByText('Tag name')).toBeInTheDocument()
    await u.type(screen.getByLabelText('Name'), 'Chore')
    expect(screen.getByText('Chore')).toBeInTheDocument()
  })

  it.each([
    ['', /name is required/i],
    ['x'.repeat(31), /at most 30 characters/i],
  ])('blocks the name %j client-side without a request', async (typed, message) => {
    const spy = spyOnCreate()
    const { u } = setup()
    if (typed) await u.type(await screen.findByLabelText('Name'), typed)
    await u.click(await screen.findByRole('button', { name: /^create$/i }))
    expect(await screen.findByText(message)).toBeVisible()
    expect(spy).not.toHaveBeenCalled()
  })

  it('shows a taken name next to the name field and keeps the dialog open', async () => {
    server.use(reject(409, 'tag_name_taken'))
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), 'bug')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    expect(await screen.findByText(/tag name is already taken/i)).toBeVisible()
    expect(screen.getByLabelText('Name')).toHaveAccessibleDescription(/already taken/i)
    expect(screen.getByLabelText('Name')).toHaveValue('bug')
    expect(onOpenChange).not.toHaveBeenCalled()
  })

  it('shows offensive language next to the name field and keeps the dialog open', async () => {
    server.use(
      http.post('/api/tags.create', () =>
        HttpResponse.json(
          {
            ok: false,
            error: 'invalid_arguments',
            message: 'x',
            details: {
              fields: [{ field: 'name', message: "This can't contain offensive language." }],
            },
          },
          { status: 422 },
        ),
      ),
    )
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), 'shit')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    expect(await screen.findByText(/can't contain offensive language/i)).toBeVisible()
    expect(screen.getByLabelText('Name')).toHaveAccessibleDescription(/offensive language/i)
    expect(onOpenChange).not.toHaveBeenCalled()
  })

  it('explains when the team already has all its tags', async () => {
    server.use(reject(409, 'tag_limit_reached'))
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Bug')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent(
      /already has 10 tags, inactive ones included/,
    )
    expect(onOpenChange).not.toHaveBeenCalled()
  })

  it('keeps the dialog open with a message when the server fails', async () => {
    server.use(reject(500, 'internal_error'))
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Bug')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/couldn't create the tag/i)
    expect(screen.getByRole('alert')).toHaveTextContent(/something went wrong/i)
    expect(onOpenChange).not.toHaveBeenCalled()
  })

  it('shows a rate-limit message', async () => {
    server.use(reject(429, 'ratelimited'))
    const { u } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Bug')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    expect(await screen.findByText(/too many attempts/i)).toBeInTheDocument()
  })

  it('closes on Cancel without calling the API', async () => {
    const spy = spyOnCreate()
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Bug')
    await u.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(onOpenChange).toHaveBeenCalledWith(false)
    expect(spy).not.toHaveBeenCalled()
  })
})
