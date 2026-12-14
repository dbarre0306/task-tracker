import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { Provider } from 'react-redux'
import { describe, expect, it, vi } from 'vitest'
import type { TagOut } from '@/api/generated'
import { makeStore } from '@/app/store'
import { server } from '@/test/server'
import { EditTagDialog } from './EditTagDialog'

const tag: TagOut = {
  id: '00000000-0000-4000-8000-000000000201',
  team_id: '00000000-0000-4000-8000-000000000010',
  name: 'Bug',
  color: 'red',
  is_active: true,
}

function setup(onClose = vi.fn()) {
  render(
    <Provider store={makeStore()}>
      <EditTagDialog tag={tag} onClose={onClose} />
    </Provider>,
  )
  return { onClose, u: userEvent.setup() }
}

/** Answers tags.update and records each body. */
function captureUpdates() {
  const bodies: unknown[] = []
  server.use(
    http.post('/api/tags.update', async ({ request }) => {
      const body = (await request.json()) as Record<string, unknown>
      bodies.push(body)
      return HttpResponse.json({ ok: true, tag: { ...tag, ...body, id: tag.id } })
    }),
  )
  return bodies
}

const reject = (status: number, error: string) =>
  http.post('/api/tags.update', () =>
    HttpResponse.json({ ok: false, error, message: 'x', details: null }, { status }),
  )

const save = () => screen.getByRole('button', { name: /^save$/i })

describe('EditTagDialog', () => {
  it('starts from the tag as it is', async () => {
    setup()
    expect(await screen.findByLabelText('Name')).toHaveValue('Bug')
    expect(screen.getByRole('radio', { name: 'Red' })).toBeChecked()
    expect(screen.getByRole('switch', { name: 'Active' })).toBeChecked()
  })

  it('sends only what changed, then closes', async () => {
    const bodies = captureUpdates()
    const { u, onClose } = setup()
    const name = await screen.findByLabelText('Name')
    await u.clear(name)
    await u.type(name, ' Defect ')
    await u.click(screen.getByRole('switch', { name: 'Active' }))
    await u.click(save())
    await waitFor(() => expect(onClose).toHaveBeenCalled())
    expect(bodies).toEqual([{ tag_id: tag.id, name: 'Defect', is_active: false }])
  })

  it('sends just the color when only the color changes', async () => {
    const bodies = captureUpdates()
    const { u, onClose } = setup()
    await u.click(await screen.findByRole('radio', { name: 'Blue' }))
    await u.click(save())
    await waitFor(() => expect(onClose).toHaveBeenCalled())
    expect(bodies).toEqual([{ tag_id: tag.id, color: 'blue' }])
  })

  it('closes without a request when nothing changed', async () => {
    const bodies = captureUpdates()
    const { u, onClose } = setup()
    await u.click(await screen.findByRole('button', { name: /^save$/i }))
    await waitFor(() => expect(onClose).toHaveBeenCalled())
    expect(bodies).toEqual([])
  })

  it('shows a taken name next to the name field and stays open', async () => {
    server.use(reject(409, 'tag_name_taken'))
    const { u, onClose } = setup()
    const name = await screen.findByLabelText('Name')
    await u.clear(name)
    await u.type(name, 'Chore')
    await u.click(save())
    expect(await screen.findByText(/tag name is already taken/i)).toBeVisible()
    expect(name).toHaveAccessibleDescription(/already taken/i)
    expect(onClose).not.toHaveBeenCalled()
  })

  it('explains a tag that is no longer there', async () => {
    server.use(reject(404, 'not_found'))
    const { u } = setup()
    await u.click(await screen.findByRole('radio', { name: 'Blue' }))
    await u.click(save())
    expect(await screen.findByRole('alert')).toHaveTextContent(/no longer there/i)
  })

  it('blocks a blank name without a request', async () => {
    const bodies = captureUpdates()
    const { u } = setup()
    await u.clear(await screen.findByLabelText('Name'))
    await u.click(save())
    expect(await screen.findByText(/name is required/i)).toBeVisible()
    expect(bodies).toEqual([])
  })

  it('closes on Cancel without calling the API', async () => {
    const bodies = captureUpdates()
    const { u, onClose } = setup()
    await u.click(await screen.findByRole('radio', { name: 'Blue' }))
    await u.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(onClose).toHaveBeenCalled()
    expect(bodies).toEqual([])
  })
})
