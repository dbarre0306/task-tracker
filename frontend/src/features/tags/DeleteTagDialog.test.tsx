import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { Provider } from 'react-redux'
import { describe, expect, it, vi } from 'vitest'
import type { TagListItemOut } from '@/api/generated'
import { makeStore } from '@/app/store'
import { server } from '@/test/server'
import { DeleteTagDialog } from './DeleteTagDialog'

const tag = (task_count: number): TagListItemOut => ({
  id: '00000000-0000-4000-8000-000000000201',
  team_id: '00000000-0000-4000-8000-000000000010',
  name: 'Bug',
  color: 'red',
  is_active: true,
  task_count,
})

function setup(taskCount = 3, onClose = vi.fn()) {
  render(
    <Provider store={makeStore()}>
      <DeleteTagDialog tag={tag(taskCount)} onClose={onClose} />
    </Provider>,
  )
  return { onClose, u: userEvent.setup() }
}

const reject = (status: number, error: string) =>
  http.post('/api/tags.delete', () =>
    HttpResponse.json({ ok: false, error, message: 'x', details: null }, { status }),
  )

describe('DeleteTagDialog', () => {
  it.each([
    [3, 'It will be removed from 3 tasks.'],
    [1, 'It will be removed from 1 task.'],
    [0, 'No tasks have it.'],
  ])('with %i tasks, says what deleting takes with it', async (count, consequence) => {
    const spy = vi.fn()
    server.use(
      http.post('/api/tags.delete', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    setup(count)
    const dialog = await screen.findByRole('dialog', { name: 'Delete tag Bug?' })
    expect(dialog).toHaveTextContent(`${consequence} This can't be undone.`)
    expect(spy).not.toHaveBeenCalled()
  })

  it('sends the tag on confirm, then closes', async () => {
    let body: unknown
    server.use(
      http.post('/api/tags.delete', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json({ ok: true })
      }),
    )
    const { u, onClose } = setup()
    await u.click(await screen.findByRole('button', { name: /^delete$/i }))
    await waitFor(() => expect(onClose).toHaveBeenCalled())
    expect(body).toEqual({ tag_id: tag(3).id })
  })

  it('Cancel closes without deleting', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/tags.delete', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    const { u, onClose } = setup()
    await u.click(await screen.findByRole('button', { name: /^cancel$/i }))
    expect(onClose).toHaveBeenCalled()
    expect(spy).not.toHaveBeenCalled()
  })

  it.each([
    [404, 'not_found', /no longer exists/],
    [403, 'permission_denied', /permission to delete tags/],
    [500, 'internal_error', /something went wrong/i],
  ])('explains a %i and stays open', async (status, code, message) => {
    server.use(reject(status, code))
    const { u, onClose } = setup()
    await u.click(await screen.findByRole('button', { name: /^delete$/i }))
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent(/couldn't delete the tag/i)
    expect(alert).toHaveTextContent(message)
    expect(onClose).not.toHaveBeenCalled()
  })
})
