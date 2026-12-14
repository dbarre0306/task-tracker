import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { Provider } from 'react-redux'
import { describe, expect, it, vi } from 'vitest'
import { makeStore } from '@/app/store'
import { server } from '@/test/server'
import { CreateProjectDialog } from './CreateProjectDialog'

const teamId = '00000000-0000-4000-8000-000000000010'
const project = {
  id: '00000000-0000-4000-8000-000000000101',
  team_id: teamId,
  key: 'API',
  name: 'Api',
}

function setup(onOpenChange = vi.fn()) {
  render(
    <Provider store={makeStore()}>
      <CreateProjectDialog open teamId={teamId} onOpenChange={onOpenChange} />
    </Provider>,
  )
  return { onOpenChange, u: userEvent.setup() }
}

const reject = (status: number, error: string) =>
  http.post('/api/projects.create', () =>
    HttpResponse.json({ ok: false, error, message: 'x', details: null }, { status }),
  )

describe('CreateProjectDialog', () => {
  it('blocks an empty name and key client-side without a request', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/projects.create', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    const { u } = setup()
    await u.click(await screen.findByRole('button', { name: /^create$/i }))
    expect(await screen.findByText(/name is required/i)).toBeInTheDocument()
    expect(screen.getByText(/ID is required/i)).toBeInTheDocument()
    expect(spy).not.toHaveBeenCalled()
  })

  it('sends the team, trimmed name and key, then closes', async () => {
    let body: unknown
    server.use(
      http.post('/api/projects.create', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json({ ok: true, project })
      }),
    )
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), '  Api ')
    await u.type(screen.getByLabelText('ID'), 'API')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    await waitFor(() => expect(onOpenChange).toHaveBeenCalledWith(false))
    expect(body).toEqual({ team_id: teamId, name: 'Api', key: 'API' })
  })

  it('keeps the dialog open with a message when the server refuses', async () => {
    server.use(reject(500, 'internal_error'))
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Api')
    await u.type(screen.getByLabelText('ID'), 'API')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent(/something went wrong/i)
    expect(onOpenChange).not.toHaveBeenCalled()
    expect(screen.getByLabelText('Name')).toHaveValue('Api')
  })

  it('shows a taken key next to the key field and keeps what was typed', async () => {
    server.use(reject(409, 'key_taken'))
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Api')
    await u.type(screen.getByLabelText('ID'), 'api')
    await u.click(screen.getByRole('button', { name: /^create$/i }))

    expect(await screen.findByText(/ID is already taken/i)).toBeVisible()
    expect(screen.getByLabelText('ID')).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByLabelText('ID')).toHaveValue('API')
    expect(screen.getByLabelText('Name')).toHaveValue('Api')
    expect(screen.getByLabelText('ID')).toHaveAccessibleDescription(/already taken/i)
    expect(screen.getAllByRole('alert')).toHaveLength(1)
    expect(onOpenChange).not.toHaveBeenCalled()
  })

  it('clears the taken-key message when the key is edited', async () => {
    server.use(reject(409, 'key_taken'))
    const { u } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Api')
    await u.type(screen.getByLabelText('ID'), 'API')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    await screen.findByText(/ID is already taken/i)
    await u.type(screen.getByLabelText('ID'), 'X')
    await waitFor(() => expect(screen.queryByText(/ID is already taken/i)).not.toBeInTheDocument())
  })

  it('shows a rate-limit message', async () => {
    server.use(reject(429, 'ratelimited'))
    const { u } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Api')
    await u.type(screen.getByLabelText('ID'), 'API')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    expect(await screen.findByText(/too many attempts/i)).toBeInTheDocument()
  })

  it('turns the letters typed into the key into capitals', async () => {
    const { u } = setup()
    const key = await screen.findByLabelText('ID')
    await u.type(key, 'api')
    expect(key).toHaveValue('API')
  })

  it('submits the capitalised key', async () => {
    let body: { key?: string } = {}
    server.use(
      http.post('/api/projects.create', async ({ request }) => {
        body = (await request.json()) as { key: string }
        return HttpResponse.json({ ok: true, project })
      }),
    )
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Api')
    await u.type(screen.getByLabelText('ID'), 'api')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    await waitFor(() => expect(onOpenChange).toHaveBeenCalledWith(false))
    expect(body.key).toBe('API')
  })

  it('keeps the cursor in place when a letter is typed in the middle of the key', async () => {
    const { u } = setup()
    const key = await screen.findByLabelText('ID')
    await u.type(key, 'AI')
    await u.type(key, 'p', { initialSelectionStart: 1, initialSelectionEnd: 1 })
    await u.keyboard('x')
    expect(key).toHaveValue('APXI')
  })

  it.each(['A', 'ABCDEFG', 'AP1', 'A-B', 'a b'])(
    'explains the key rule for the invalid key %j without a request',
    async (typed) => {
      const spy = vi.fn()
      server.use(
        http.post('/api/projects.create', () => {
          spy()
          return HttpResponse.json({ ok: true })
        }),
      )
      const { u } = setup()
      await u.type(await screen.findByLabelText('Name'), 'Api')
      await u.type(screen.getByLabelText('ID'), typed)
      await u.click(screen.getByRole('button', { name: /^create$/i }))
      expect(await screen.findByText(/two to six capital letters, for example API/i)).toBeVisible()
      expect(screen.getByLabelText('ID')).toHaveAttribute('aria-invalid', 'true')
      expect(spy).not.toHaveBeenCalled()
    },
  )

  it('clears the key message once the key is fixed', async () => {
    const { u } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Api')
    await u.type(screen.getByLabelText('ID'), 'A')
    await u.click(screen.getByRole('button', { name: /^create$/i }))
    await screen.findByText(/two to six capital letters/i)
    await u.type(screen.getByLabelText('ID'), 'b')
    await waitFor(() =>
      expect(screen.queryByText(/two to six capital letters/i)).not.toBeInTheDocument(),
    )
  })

  it('closes on Cancel without calling the API', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/projects.create', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    const { u, onOpenChange } = setup()
    await u.type(await screen.findByLabelText('Name'), 'Api')
    await u.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(onOpenChange).toHaveBeenCalledWith(false)
    expect(spy).not.toHaveBeenCalled()
  })
})
