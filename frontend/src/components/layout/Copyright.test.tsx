import { render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Copyright } from './Copyright'

describe('Copyright', () => {
  afterEach(() => vi.useRealTimers())

  it("shows this year, the author's name linking to their website, and the Terms", () => {
    vi.useFakeTimers({ now: new Date('2031-05-01T12:00:00Z') })
    render(<Copyright />)
    expect(screen.getByText(/© 2031/)).toBeInTheDocument()
    const link = screen.getByRole('link', { name: 'Donald A. Barre' })
    expect(link).toHaveAttribute('href', 'https://donaldbarre.com')
    expect(link).toHaveAttribute('target', '_blank')
    expect(screen.getByRole('button', { name: 'Terms' })).toBeInTheDocument()
  })
})
