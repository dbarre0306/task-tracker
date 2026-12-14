/** The sections, in order; each id is the anchor that links (and error messages) point to. */
export const HELP_SECTIONS = [
  { id: 'getting-around', title: 'Getting around' },
  { id: 'teams-and-roles', title: 'Teams and roles' },
  { id: 'projects-and-tasks', title: 'Projects and tasks' },
  { id: 'board', title: 'The board' },
  { id: 'wip-limits', title: 'Work-in-progress limits' },
  { id: 'tags', title: 'Tags' },
  { id: 'comments', title: 'Comments' },
  { id: 'people', title: 'People' },
  { id: 'webhooks-and-audit-log', title: 'For owners: webhooks and the audit log' },
  { id: 'limits', title: 'Limits at a glance' },
] as const

export type SectionId = (typeof HELP_SECTIONS)[number]['id']
