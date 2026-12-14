import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, it, vi } from 'vitest'
import { renderApp } from '@/test/render'
import { server } from '@/test/server'

async function fill(password: string, workspace = 'Blue Harbor', confirmation = password) {
  const u = userEvent.setup()
  await u.type(await screen.findByLabelText(/^name$/i), 'Ada Lovelace')
  await u.type(screen.getByLabelText(/workspace/i), workspace)
  await u.type(screen.getByLabelText('Password'), password)
  await u.type(screen.getByLabelText('Confirm password'), confirmation)
  await u.click(screen.getByRole('button', { name: /create workspace/i }))
}

function failWith(error: string) {
  server.use(
    http.post('/api/auth.register', () =>
      HttpResponse.json({ ok: false, error, message: 'x', details: null }, { status: 409 }),
    ),
  )
}

describe('RegisterPage', () => {
  it('says creating a workspace means agreeing to the Terms, read without leaving', async () => {
    const u = userEvent.setup()
    renderApp(['/register'], 'anonymous')
    await u.type(await screen.findByLabelText(/^name$/i), 'Ada Lovelace')
    expect(screen.getByText(/by creating a workspace you agree/i)).toBeInTheDocument()
    // The line's link, not the footer's: both open the same dialog.
    await u.click(screen.getAllByRole('button', { name: 'Terms' })[0])
    expect(await screen.findByRole('dialog', { name: 'Terms of use' })).toBeInTheDocument()
    await u.keyboard('{Escape}')
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(screen.getByLabelText(/^name$/i)).toHaveValue('Ada Lovelace')
  })

  it('previews the sign-in email made from the name and workspace', async () => {
    const u = userEvent.setup()
    renderApp(['/register'], 'anonymous')
    await u.type(await screen.findByLabelText(/^name$/i), 'Inès Moreau')
    await u.type(screen.getByLabelText(/workspace/i), 'Blue Harbor')
    expect(screen.getByText("You'll sign in as imoreau@blueharbor.test")).toBeInTheDocument()
  })

  it('maps workspace_taken onto the workspace field', async () => {
    failWith('workspace_taken')
    renderApp(['/register'], 'anonymous')
    await fill('longenough1')
    expect(await screen.findByText(/that workspace name is taken/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/workspace/i)).toHaveAttribute('aria-invalid', 'true')
  })

  it('maps offensive language onto the field the server names', async () => {
    server.use(
      http.post('/api/auth.register', () =>
        HttpResponse.json(
          {
            ok: false,
            error: 'invalid_arguments',
            message: 'x',
            details: {
              fields: [
                { field: 'workspace_name', message: "This can't contain offensive language." },
              ],
            },
          },
          { status: 422 },
        ),
      ),
    )
    renderApp(['/register'], 'anonymous')
    await fill('longenough1', 'Fuck Inc')
    expect(await screen.findByText(/can't contain offensive language/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/workspace/i)).toHaveAttribute('aria-invalid', 'true')
    expect(screen.getByLabelText(/^name$/i)).not.toHaveAttribute('aria-invalid', 'true')
  })

  it('maps workspace_name_invalid onto the workspace field', async () => {
    failWith('workspace_name_invalid')
    renderApp(['/register'], 'anonymous')
    await fill('longenough1', 'a-b')
    expect(await screen.findByText(/at least three letters or digits/i)).toBeInTheDocument()
  })

  it('blocks short passwords client-side without a request', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/auth.register', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    renderApp(['/register'], 'anonymous')
    await fill('short')
    expect(await screen.findByText(/at least 8 characters/i)).toBeInTheDocument()
    expect(spy).not.toHaveBeenCalled()
  })

  it('blocks a confirmation that differs without a request', async () => {
    const spy = vi.fn()
    server.use(
      http.post('/api/auth.register', () => {
        spy()
        return HttpResponse.json({ ok: true })
      }),
    )
    renderApp(['/register'], 'anonymous')
    await fill('longenough1', 'Blue Harbor', 'longenough2')
    expect(await screen.findByText(/passwords don't match/i)).toBeInTheDocument()
    expect(screen.getByLabelText('Confirm password')).toHaveAttribute('aria-invalid', 'true')
    expect(spy).not.toHaveBeenCalled()
  })

  it('shows and hides the password with the eye button', async () => {
    const u = userEvent.setup()
    renderApp(['/register'], 'anonymous')
    const password = await screen.findByLabelText('Password')
    expect(password).toHaveAttribute('type', 'password')
    const [toggle] = screen.getAllByRole('button', { name: 'Show password' })
    await u.click(toggle)
    expect(password).toHaveAttribute('type', 'text')
    expect(screen.getByLabelText('Confirm password')).toHaveAttribute('type', 'password')
    await u.click(screen.getByRole('button', { name: 'Hide password' }))
    expect(password).toHaveAttribute('type', 'password')
  })

  it('sends the workspace name and shows the made-up email on the login page', async () => {
    let sent: unknown
    server.use(
      http.post('/api/auth.register', async ({ request }) => {
        sent = await request.json()
        return HttpResponse.json({
          ok: true,
          user: {
            id: '00000000-0000-4000-8000-000000000002',
            email: 'alovelace@blueharbor.test',
            full_name: 'Ada Lovelace',
          },
        })
      }),
    )
    const { router } = renderApp(['/register'], 'anonymous')
    await fill('longenough1')
    await waitFor(() => expect(router.state.location.pathname).toBe('/login'))
    expect(sent).toEqual({
      full_name: 'Ada Lovelace',
      workspace_name: 'Blue Harbor',
      password: 'longenough1',
    })
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Sign in as alovelace@blueharbor.test',
    )
    expect(screen.getByLabelText(/email/i)).toHaveValue('alovelace@blueharbor.test')
  })

  it('redirects to / when already authenticated', async () => {
    const { router } = renderApp(['/register'])
    await waitFor(() => expect(router.state.location.pathname).toBe('/'))
  })
})
