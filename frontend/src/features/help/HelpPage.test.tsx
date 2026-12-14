import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, onTestFinished, vi } from 'vitest'
import { renderApp } from '@/test/render'
import { HELP_SECTIONS } from './sections'

describe('HelpPage', () => {
  it('lists every section in its contents, each with a heading at its anchor', async () => {
    renderApp(['/help'])
    const contents = await screen.findByRole('navigation', { name: 'On this page' })
    for (const { id, title } of HELP_SECTIONS) {
      expect(within(contents).getByRole('link', { name: title })).toBeInTheDocument()
      const section = document.getElementById(id)
      expect(section).not.toBeNull()
      expect(within(section!).getByRole('heading', { level: 2, name: title })).toBeInTheDocument()
    }
  })

  it('has an anchor for every section other pages link to', async () => {
    renderApp(['/help'])
    await screen.findByRole('heading', { level: 1, name: 'Help' })
    // WipLimitHelpLink points here.
    expect(document.getElementById('wip-limits')).not.toBeNull()
  })

  it('scrolls to the section in the address', async () => {
    const scroll = vi.fn()
    const original = Element.prototype.scrollIntoView
    Element.prototype.scrollIntoView = scroll
    onTestFinished(() => {
      Element.prototype.scrollIntoView = original
    })
    renderApp(['/help#wip-limits'])
    await waitFor(() => expect(scroll).toHaveBeenCalled())
    expect(scroll.mock.contexts.at(-1)).toBe(document.getElementById('wip-limits'))
  })

  it('shows viewers may comment but not edit tasks', async () => {
    renderApp(['/help'])
    const row = (await screen.findByRole('rowheader', { name: /comment on tasks/i })).closest('tr')!
    expect(within(row).getAllByText('Yes')).toHaveLength(3)
    const edit = screen.getByRole('rowheader', { name: /create and edit tasks/i }).closest('tr')!
    expect(within(edit).getByText('No')).toBeInTheDocument()
  })

  it('opens from the user menu', async () => {
    const u = userEvent.setup()
    const { router } = renderApp(['/'])
    await u.click(await screen.findByRole('button', { name: 'Ada Lovelace' }))
    await u.click(await screen.findByRole('menuitem', { name: 'Help' }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/help'))
  })
})
