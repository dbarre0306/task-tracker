import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { Provider } from 'react-redux'
import { describe, expect, it, vi } from 'vitest'
import { makeStore } from '@/app/store'
import { server } from '@/test/server'
import { RenameProjectDialog } from './RenameProjectDialog'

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
      <RenameProjectDialog project={project} onClose={onClose} />
    </Provider>,
  )
  return { onClose, u: userEvent.setup() }
}

const reject = (status: number, error: string) =>
  http.post('/api/projects.rename', () =>
    HttpResponse.json({ ok: false, error, message: 'x', details: null }, { status }),
  )

async function renameTo(u: ReturnType<typeof userEvent.setup>, name: string) {
  const field = await screen.findByLabelText('Name')
  await u.clear(field)
  await u.type(field, name)
  await u.click(screen.getByRole('button', { name: /^rename$/i }))
}

describe('RenameProjectDialog', () => {
  it('starts with the current name and shows the key it will not change', async () => {
    setup()
    expect(await screen.findByLabelText('Name')).toHaveValue('Public API')
    expect(screen.getByRole('dialog')).toHaveTextContent('API')
  })

  it('sends the team, key and trimmed new name, then closes', async () => {
    let body: unknown
    server.use(
      http.post('/api/projects.rename', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json({ ok: true, project: { ...project, name: 'Core API' } })
      }),
    )
    const { u, onClose } = setup()
    await renameTo(u, '  Core API ')
    await waitFor(() => expect(onClose).toHaveBeenCalled())
    expect(body).toEqual({ team_id: teamId, key: 'API', name: 'Core API' })
  })

  it('blocks an empty name without a request', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/projects.rename', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    const { u } = setup()
    const field = await screen.findByLabelText('Name')
    await u.clear(field)
    await u.click(screen.getByRole('button', { name: /^rename$/i }))
    expect(await screen.findByText(/name is required/i)).toBeVisible()
    expect(spy).not.toHaveBeenCalled()
  })

  it('closes on Cancel without calling the API', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/projects.rename', () => {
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
    [403, 'permission_denied', /permission to rename/i],
    [429, 'ratelimited', /too many attempts/i],
    [500, 'internal_error', /something went wrong/i],
  ])('explains a %i %s failure and stays open with the typed name', async (status, code, text) => {
    server.use(reject(status, code))
    const { u, onClose } = setup()
    await renameTo(u, 'Core API')
    expect(await screen.findByRole('alert')).toHaveTextContent(text)
    expect(onClose).not.toHaveBeenCalled()
    expect(screen.getByLabelText('Name')).toHaveValue('Core API')
  })
})
