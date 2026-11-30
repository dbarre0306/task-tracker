import { z } from 'zod'
import { SLUG_MAX } from './slug'

// Mirrors the backend's orgs.create validation.
export const SLUG_PATTERN = /^[a-z0-9]+(?:-[a-z0-9]+)*$/

export const createOrgSchema = z.object({
  name: z.string().trim().min(1, 'Name is required').max(80, 'Name is at most 80 characters'),
  slug: z
    .string()
    .min(3, 'Slug must be at least 3 characters')
    .max(SLUG_MAX, `Slug is at most ${SLUG_MAX} characters`)
    .regex(SLUG_PATTERN, 'Use lowercase letters, digits and single hyphens'),
})
export type CreateOrgValues = z.infer<typeof createOrgSchema>
