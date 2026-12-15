/** What happens to someone's open tasks when they leave the team or become a viewer. */
export function unassignNote(openTasks: number): string {
  return openTasks === 1
    ? 'Their open task will become unassigned.'
    : `Their ${openTasks} open tasks will become unassigned.`
}
