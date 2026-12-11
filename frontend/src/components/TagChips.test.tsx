import { render, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { TaskTagOut } from '@/api/generated'
import { TagChips } from './TagChips'

let nextId = 0
const tag = (name: string, is_active = true): TaskTagOut => ({
  id: `00000000-0000-4000-8000-${String(++nextId).padStart(12, '0')}`,
  name,
  color: 'blue',
  is_active,
})

const chips = () =>
  within(screen.getByRole('list', { name: 'Tags' }))
    .getAllByRole('listitem')
    .map((li) => li.textContent)

describe('TagChips', () => {
  it('shows nothing for a task without tags', () => {
    const { container } = render(<TagChips tags={[]} />)
    expect(container).toBeEmptyDOMElement()
  })

  it('shows each tag in the order given', () => {
    render(<TagChips tags={[tag('Bug'), tag('UI')]} />)
    expect(chips()).toEqual(['Bug', 'UI'])
  })

  it('folds tags past the third into a count that names them', () => {
    render(<TagChips tags={['A', 'B', 'C', 'D', 'E'].map((n) => tag(n))} />)
    expect(chips()).toEqual(['A', 'B', 'C', '+2and D, E'])
    expect(screen.getByTitle('D, E')).toHaveTextContent('+2')
  })

  it('marks an inactive tag for screen readers and on hover', () => {
    render(<TagChips tags={[tag('Old', false)]} />)
    expect(chips()).toEqual(['Old (inactive)'])
    expect(screen.getByTitle('Old (inactive)')).toBeInTheDocument()
  })
})
