import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it, vi } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

const acme = { id: '00000000-0000-4000-8000-000000000010', name: 'Acme', slug: 'acme' }
const api = { id: '00000000-0000-4000-8000-000000000101', key: 'API', name: 'Public API' }
const ada = {
  user_id: '00000000-0000-4000-8000-000000000001',
  email: 'a@b.co',
  full_name: 'Ada Lovelace',
  role: 'owner',
}
const bob = { ...ada, user_id: '00000000-0000-4000-8000-000000000002', full_name: 'Bob' }

const task7 = (over: object = {}) => ({
  id: '00000000-0000-4000-8000-000000000207',
  project_id: api.id,
  number: 7,
  key: 'API-7',
  title: 'Fix login',
  description: '',
  status: 'todo',
  priority: 'medium',
  reporter_id: ada.user_id,
  assignee: null,
  due_date: null,
  version: 1,
  tags: [],
  ...over,
})

const updated = (over: object = {}) => ({
  ok: true,
  task: { ...task7(over), assignee_id: null, assignee: undefined },
})

/** The team, project, members and an empty list behind the sheet; `current` serves the task. */
const backend = (current: () => object, role = 'owner') => [
  http.get('/api/teams.list', () =>
    HttpResponse.json({ ok: true, teams: [{ ...acme, role }], response_metadata: {} }),
  ),
  http.get('/api/projects.get', () =>
    HttpResponse.json({ ok: true, project: { ...api, team_id: acme.id } }),
  ),
  http.get('/api/teams.listMembers', () => HttpResponse.json({ ok: true, members: [ada, bob] })),
  http.get('/api/tasks.list', () => HttpResponse.json({ ok: true, tasks: [], has_more: false })),
  http.get('/api/tasks.getByKey', () => HttpResponse.json({ ok: true, task: current() })),
]

const conflict = () =>
  HttpResponse.json(
    { ok: false, error: 'task_version_conflict', message: 'x', details: { task: {} } },
    { status: 409 },
  )

const sheetUrl = '/teams/acme/projects/API/tasks/API-7'

async function openEditor() {
  const u = userEvent.setup()
  renderApp([sheetUrl])
  const sheet = await screen.findByRole('dialog')
  await u.click(await within(sheet).findByRole('button', { name: /^edit$/i }))
  const form = await screen.findByRole('form', { name: 'Edit API-7' })
  return { u, form: within(form) }
}

describe('editing a task in its sheet', () => {
  it('sends only the changed fields with the version it was opened at, then shows the result', async () => {
    let current = task7()
    let body: unknown
    server.use(
      ...backend(() => current),
      http.post('/api/tasks.update', async ({ request }) => {
        body = await request.json()
        current = task7({ title: 'Fix logout', status: 'in_progress', version: 2 })
        return HttpResponse.json(updated({ title: 'Fix logout', version: 2 }))
      }),
    )
    const { u, form } = await openEditor()
    await u.clear(form.getByLabelText('Title'))
    await u.type(form.getByLabelText('Title'), 'Fix logout')
    await u.selectOptions(form.getByLabelText('Status'), 'in_progress')
    await u.click(form.getByRole('button', { name: /^save$/i }))

    await waitFor(() =>
      expect(body).toEqual({
        task_id: task7().id,
        version: 1,
        title: 'Fix logout',
        status: 'in_progress',
      }),
    )
    const sheet = await screen.findByRole('dialog')
    expect(await within(sheet).findByText('Fix logout')).toBeInTheDocument()
    expect(sheet).toHaveTextContent('In progress')
    expect(screen.queryByRole('form', { name: 'Edit API-7' })).not.toBeInTheDocument()
  })

  it('sends null to clear the assignee and the due date', async () => {
    let body: unknown
    server.use(
      ...backend(() =>
        task7({ assignee: { id: bob.user_id, name: 'Bob' }, due_date: '2027-01-31' }),
      ),
      http.post('/api/tasks.update', async ({ request }) => {
        body = await request.json()
        return HttpResponse.json(updated({ version: 2 }))
      }),
    )
    const { u, form } = await openEditor()
    expect(form.getByLabelText('Assignee')).toHaveValue(bob.user_id)
    await u.selectOptions(form.getByLabelText('Assignee'), '')
    await u.clear(form.getByLabelText('Due date'))
    await u.click(form.getByRole('button', { name: /^save$/i }))

    await waitFor(() =>
      expect(body).toEqual({ task_id: task7().id, version: 1, assignee_id: null, due_date: null }),
    )
  })

  it('Cancel leaves edit mode without calling the API', async () => {
    const spy = vi.fn()
    server.use(
      ...backend(() => task7()),
      http.post('/api/tasks.update', () => {
        spy()
        return HttpResponse.json(updated())
      }),
    )
    const { u, form } = await openEditor()
    await u.type(form.getByLabelText('Title'), ' (draft)')
    await u.click(form.getByRole('button', { name: /^cancel$/i }))

    await waitFor(() =>
      expect(screen.queryByRole('form', { name: 'Edit API-7' })).not.toBeInTheDocument(),
    )
    expect(screen.getByRole('dialog')).toHaveTextContent('Fix login')
    expect(spy).not.toHaveBeenCalled()
  })

  it('shows the error for an assignee who may not work on tasks', async () => {
    server.use(
      ...backend(() => task7()),
      http.post('/api/tasks.update', () =>
        HttpResponse.json({ ok: false, error: 'invalid_assignee', message: 'x' }, { status: 409 }),
      ),
    )
    const { u, form } = await openEditor()
    await u.selectOptions(form.getByLabelText('Assignee'), bob.user_id)
    await u.click(form.getByRole('button', { name: /^save$/i }))

    expect(await form.findByText(/choose a contributor or owner/i)).toBeInTheDocument()
  })

  it('explains a refused start over the WIP limit in the form and keeps the edit', async () => {
    server.use(
      ...backend(() => task7()),
      http.post('/api/tasks.update', () =>
        HttpResponse.json(
          {
            ok: false,
            error: 'wip_limit_exceeded',
            message: 'x',
            details: { wip_limit: 3, in_progress: 3 },
          },
          { status: 409 },
        ),
      ),
    )
    const { u, form } = await openEditor()
    await u.selectOptions(form.getByLabelText('Status'), 'in_progress')
    await u.click(form.getByRole('button', { name: /^save$/i }))

    const note = await form.findByRole('alert')
    expect(note).toHaveTextContent('Over the WIP limit')
    expect(note).toHaveTextContent(/already has 3 tasks in progress, their WIP limit/)
    expect(within(note).getByRole('link', { name: 'How WIP limits work' })).toHaveAttribute(
      'href',
      '/help#wip-limits',
    )
    // Status and Assignee, the fields that can fix it, point at the note.
    expect(form.getByLabelText('Status')).toHaveAccessibleDescription(/already has 3 tasks/)
    expect(form.getByLabelText('Assignee')).toHaveAccessibleDescription(/already has 3 tasks/)
    expect(form.getByLabelText('Status')).toHaveValue('in_progress')
  })

  it('has no Edit button for a viewer', async () => {
    server.use(...backend(() => task7(), 'viewer'))
    renderApp([sheetUrl])
    const sheet = await screen.findByRole('dialog')
    expect(await within(sheet).findByText('Fix login')).toBeInTheDocument()
    expect(within(sheet).queryByRole('button', { name: /^edit$/i })).not.toBeInTheDocument()
  })

  describe('when someone else saved the task after it was opened', () => {
    /** Bob renamed the task and took it while the user was editing. */
    const theirs = task7({
      title: 'Fix login on mobile',
      assignee: { id: bob.user_id, name: 'Bob' },
      version: 2,
    })

    async function hitConflict(onRetry?: (body: unknown) => void) {
      let current = task7()
      const attempts: unknown[] = []
      server.use(
        ...backend(() => current),
        http.post('/api/tasks.update', async ({ request }) => {
          const body = await request.json()
          attempts.push(body)
          if (attempts.length === 1) {
            current = theirs
            return conflict()
          }
          onRetry?.(body)
          return HttpResponse.json(updated({ title: 'Fix sign-in', version: 3 }))
        }),
      )
      const { u, form } = await openEditor()
      await u.clear(form.getByLabelText('Title'))
      await u.type(form.getByLabelText('Title'), 'Fix sign-in')
      await u.click(form.getByRole('button', { name: /^save$/i }))
      const dialog = await screen.findByRole('alertdialog')
      return { u, dialog: within(dialog), attempts }
    }

    it("shows their values next to the user's", async () => {
      const { dialog } = await hitConflict()

      expect(dialog.getByText(/someone else changed this task/i)).toBeInTheDocument()
      const title = dialog.getByRole('row', { name: /^Title/ })
      expect(title).toHaveTextContent('Fix login on mobile')
      expect(title).toHaveTextContent('Fix sign-in')
      const assignee = dialog.getByRole('row', { name: /^Assignee/ })
      expect(assignee).toHaveTextContent('Bob')
      expect(assignee).toHaveTextContent('Unassigned')
      expect(dialog.queryByRole('row', { name: /^Status/ })).not.toBeInTheDocument()
    })

    it('Reload and discard shows their version and sends nothing more', async () => {
      const { u, dialog, attempts } = await hitConflict()

      await u.click(dialog.getByRole('button', { name: /reload and discard my changes/i }))

      await waitFor(() => expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument())
      expect(screen.queryByRole('form', { name: 'Edit API-7' })).not.toBeInTheDocument()
      expect(screen.getByRole('dialog')).toHaveTextContent('Fix login on mobile')
      expect(attempts).toHaveLength(1)
    })

    it("Overwrite saves the user's changes over their version", async () => {
      const retried = vi.fn()
      const { u, dialog } = await hitConflict(retried)

      await u.click(dialog.getByRole('button', { name: /^overwrite$/i }))

      await waitFor(() =>
        expect(retried).toHaveBeenCalledWith({
          task_id: task7().id,
          version: 2,
          title: 'Fix sign-in',
        }),
      )
      await waitFor(() =>
        expect(screen.queryByRole('form', { name: 'Edit API-7' })).not.toBeInTheDocument(),
      )
    })

    it('Cancel goes back to the form with the changes kept', async () => {
      const { u, dialog, attempts } = await hitConflict()

      await u.click(dialog.getByRole('button', { name: /^cancel$/i }))

      await waitFor(() => expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument())
      const form = within(screen.getByRole('form', { name: 'Edit API-7' }))
      expect(form.getByLabelText('Title')).toHaveValue('Fix sign-in')
      expect(attempts).toHaveLength(1)
    })
  })
})

describe("a task's tags in its sheet", () => {
  const bug = { id: 'tag-bug', name: 'Bug', color: 'red', is_active: true }
  const docs = { id: 'tag-docs', name: 'Docs', color: 'blue', is_active: true }
  const old = { id: 'tag-old', name: 'Old', color: 'gray', is_active: false }

  /** The sheet's backend plus the team's active tags, and a tasks.setTags that updates the task. */
  function tagBackend(start: object[], role = 'owner') {
    let current = task7({ tags: start })
    const sent: unknown[] = []
    server.use(
      http.get('/api/tags.list', () =>
        HttpResponse.json({ ok: true, tags: [bug, docs], has_more: false }),
      ),
      http.post('/api/tasks.setTags', async ({ request }) => {
        const body = (await request.json()) as { tag_ids: string[] }
        sent.push(body)
        const tags = [bug, docs, old].filter((t) => body.tag_ids.includes(t.id))
        current = task7({ tags, version: current.version + 1 })
        return HttpResponse.json({ ok: true, task: { ...current, tag_ids: body.tag_ids } })
      }),
      ...backend(() => current, role),
    )
    return sent
  }

  const chipsIn = (el: HTMLElement) =>
    within(el)
      .queryAllByText(/^(Bug|Docs|Old)$/)
      .map((c) => c.textContent)

  async function openPicker() {
    const u = userEvent.setup()
    renderApp([sheetUrl])
    const sheet = await screen.findByRole('dialog')
    await u.click(await within(sheet).findByRole('button', { name: 'Edit tags' }))
    // Docs is only in the team's list, so seeing it means the list has loaded.
    await within(sheet).findByRole('checkbox', { name: /Docs/ })
    return { u, sheet }
  }

  it('shows the tags, and a viewer cannot change them', async () => {
    tagBackend([bug], 'viewer')
    renderApp([sheetUrl])
    const sheet = await screen.findByRole('dialog')
    expect(await within(sheet).findByText('Bug')).toBeInTheDocument()
    expect(within(sheet).queryByRole('button', { name: 'Edit tags' })).not.toBeInTheDocument()
  })

  it('says when a task has no tags', async () => {
    tagBackend([])
    renderApp([sheetUrl])
    expect(await within(await screen.findByRole('dialog')).findByText('No tags')).toBeVisible()
  })

  const box = (sheet: HTMLElement, name: string) =>
    within(sheet).getByRole('checkbox', { name: new RegExp(name) })
  const save = (sheet: HTMLElement) => within(sheet).getByRole('button', { name: 'Save' })

  it('saves the ticks and unticks together on Save, then closes the picker', async () => {
    const sent = tagBackend([bug])
    const { u, sheet } = await openPicker()
    expect(box(sheet, 'Bug')).toBeChecked()
    expect(save(sheet)).toBeDisabled()

    await u.click(box(sheet, 'Docs'))
    await u.click(box(sheet, 'Bug'))
    expect(sent).toEqual([])
    await u.click(save(sheet))

    await waitFor(() => expect(within(sheet).queryByRole('checkbox')).not.toBeInTheDocument())
    expect(sent).toEqual([{ task_id: task7().id, tag_ids: ['tag-docs'] }])
    expect(chipsIn(sheet)).toEqual(['Docs'])
  })

  it('has nothing to save once the ticks are back as they were', async () => {
    tagBackend([bug])
    const { u, sheet } = await openPicker()
    await u.click(box(sheet, 'Docs'))
    expect(save(sheet)).toBeEnabled()
    await u.click(box(sheet, 'Docs'))
    expect(save(sheet)).toBeDisabled()
  })

  it('marks an inactive tag, crosses it out when unticked, and lets it be ticked again', async () => {
    const sent = tagBackend([old, bug])
    const { u, sheet } = await openPicker()
    const picker = within(within(sheet).getByRole('group'))
    expect(box(sheet, 'Old')).toBeChecked()
    expect(picker.getByText('(inactive)', { ignore: '.sr-only' })).toBeVisible()

    await u.click(box(sheet, 'Old'))
    expect(picker.getByText('Old')).toHaveClass('line-through')
    expect(box(sheet, 'Old')).toHaveAccessibleName(/will be removed/)

    await u.click(box(sheet, 'Old'))
    expect(box(sheet, 'Old')).toBeChecked()
    expect(picker.getByText('Old')).not.toHaveClass('line-through')

    await u.click(box(sheet, 'Old'))
    await u.click(save(sheet))
    await waitFor(() => expect(sent).toEqual([{ task_id: task7().id, tag_ids: ['tag-bug'] }]))
    await waitFor(() => expect(chipsIn(sheet)).toEqual(['Bug']))
  })

  it('Cancel drops the changes', async () => {
    const sent = tagBackend([bug])
    const { u, sheet } = await openPicker()
    await u.click(box(sheet, 'Bug'))
    await u.click(within(sheet).getByRole('button', { name: 'Cancel' }))

    expect(within(sheet).queryByRole('checkbox')).not.toBeInTheDocument()
    expect(chipsIn(sheet)).toEqual(['Bug'])
    expect(sent).toEqual([])
  })

  it('explains a refused change and keeps the picks to try again', async () => {
    tagBackend([bug])
    server.use(
      http.post('/api/tasks.setTags', () =>
        HttpResponse.json(
          { ok: false, error: 'tag_inactive', message: 'x', details: { tag_ids: ['tag-docs'] } },
          { status: 409 },
        ),
      ),
    )
    const { u, sheet } = await openPicker()

    await u.click(box(sheet, 'Docs'))
    await u.click(save(sheet))

    expect(await within(sheet).findByRole('alert')).toHaveTextContent(/made inactive/)
    expect(box(sheet, 'Docs')).toBeChecked()
    expect(box(sheet, 'Bug')).toBeChecked()
  })

  it('holds Edit while the tags save, so the form starts from the new version', async () => {
    tagBackend([])
    let release!: () => void
    const answered = new Promise<void>((resolve) => (release = resolve))
    server.use(
      http.post('/api/tasks.setTags', async () => {
        await answered
        return HttpResponse.json({ ok: true, task: { ...task7(), tag_ids: ['tag-bug'] } })
      }),
    )
    const { u, sheet } = await openPicker()

    await u.click(box(sheet, 'Bug'))
    await u.click(save(sheet))

    await waitFor(() =>
      expect(within(sheet).getByRole('button', { name: /^edit$/i })).toBeDisabled(),
    )
    release()
    await waitFor(() =>
      expect(within(sheet).getByRole('button', { name: /^edit$/i })).toBeEnabled(),
    )
  })
})
