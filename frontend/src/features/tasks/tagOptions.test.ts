import { describe, expect, it } from 'vitest'
import type { TaskTagOut } from '@/api/generated'
import { pickerOptions } from './tagOptions'

const tag = (name: string, is_active = true): TaskTagOut => ({
  id: `id-${name}`,
  name,
  color: 'blue',
  is_active,
})

const names = (tags: TaskTagOut[]) => tags.map((t) => t.name)

describe('pickerOptions', () => {
  it("offers the team's active tags and the task's own, once each, by name ignoring case", () => {
    const bug = tag('bug')
    expect(
      names(pickerOptions([tag('UI'), bug, tag('Docs')], [bug, tag('Old', false)], '')),
    ).toEqual(['bug', 'Docs', 'Old', 'UI'])
  })

  it("narrows the task's own tags by the search too (the server narrows the rest)", () => {
    const current = [tag('Bugfix'), tag('Old', false)]
    expect(names(pickerOptions([tag('Debug')], current, ' BUG '))).toEqual(['Bugfix', 'Debug'])
  })
})
