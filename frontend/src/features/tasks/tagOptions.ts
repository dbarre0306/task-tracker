import type { TaskTagOut } from '@/api/generated'

/** The tags the picker offers: the team's active ones that match, plus the task's own (even
 * inactive ones, so they can be removed), by name. */
export function pickerOptions(
  active: TaskTagOut[],
  current: TaskTagOut[],
  search: string,
): TaskTagOut[] {
  const needle = search.trim().toLowerCase()
  const matches = (t: TaskTagOut) => t.name.toLowerCase().includes(needle)
  const byId = new Map([...active, ...current.filter(matches)].map((t) => [t.id, t]))
  return [...byId.values()].sort((a, b) =>
    a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }),
  )
}
