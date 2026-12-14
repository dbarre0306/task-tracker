import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { TermsLink } from './TermsLink'

describe('TermsLink', () => {
  it('opens the terms in a dialog that its Close button closes', async () => {
    const u = userEvent.setup()
    render(<TermsLink />)
    await u.click(screen.getByRole('button', { name: 'Terms' }))
    const dialog = await screen.findByRole('dialog', { name: 'Terms of use' })
    expect(dialog).toHaveTextContent(/your data may be reset/i)
    // The footer's Close, not the corner icon's (both are named Close).
    const buttons = screen.getAllByRole('button', { name: 'Close' })
    await u.click(buttons[buttons.length - 1])
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
  })
})
