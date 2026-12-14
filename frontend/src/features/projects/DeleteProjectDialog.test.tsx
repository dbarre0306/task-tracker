import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { Provider } from 'react-redux'
import { describe, expect, it, vi } from 'vitest'
import { makeStore } from '@/app/store'
import { server } from '@/test/server'
import { DeleteProjectDialog } from './DeleteProjectDialog'

const teamId = '00000000-0000-4000-8000-000000000010'
const project = {
  id: '00000000-0000-4000-8000-000000000101',
  team_id: teamId,
  key: 'API',
  name: 'Public API',
}

function setup(onClose = vi.fn()) {
  render(
    <Provider store={makeStore()}>
      <DeleteProjectDialog project={project} onClose={onClose} />
    </Provider>,
  )
  return { onClose, u: userEvent.setup() }
}

const reject = (status: number, error: string) =>
  http.post('/api/projects.delete', () =>
    HttpResponse.json({ ok: false, error, message: 'x', details: null }, { status }),
  )

describe('DeleteProjectDialog', () => {
  it('asks which project is about to be deleted before doing anything', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/projects.delete', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    setup()
    expect(await screen.findByRole('dialog')).toHaveTextContent(/delete public api \(API\)\?/i)
    expect(screen.getByRole('dialog')).toHaveTextContent(
      'Deleted projects are removed from the list. They are not permanently deleted and can be ' +
        'recovered later if needed.',
    )
    expect(spy).not.toHaveBeenCalled()
  })

  it('sends the team and key on confirm, then closes', async () => {
    let body: unknown
    server.use(
      http.post('/api/projects.delete', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json({ ok: true })
      }),
    )
    const { u, onClose } = setup()
    await u.click(await screen.findByRole('button', { name: /^delete$/i }))
    await waitFor(() => expect(onClose).toHaveBeenCalled())
    expect(body).toEqual({ team_id: teamId, key: 'API' })
  })

  it('closes on Cancel without calling the API', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/projects.delete', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    const { u, onClose } = setup()
    await u.click(await screen.findByRole('button', { name: 'Cancel' }))
    expect(onClose).toHaveBeenCalled()
    expect(spy).not.toHaveBeenCalled()
  })

  it.each([
    [404, 'not_found', /no longer exists/i],
    [403, 'permission_denied', /permission to delete/i],
    [429, 'ratelimited', /too many attempts/i],
    [500, 'internal_error', /something went wrong/i],
  ])('explains a %i %s failure and stays open', async (status, code, text) => {
    server.use(reject(status, code))
    const { u, onClose } = setup()
    await u.click(await screen.findByRole('button', { name: /^delete$/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent(text)
    expect(onClose).not.toHaveBeenCalled()
  })
})
