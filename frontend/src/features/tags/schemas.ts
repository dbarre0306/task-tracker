import { z } from 'zod'
import { TAG_COLORS } from '@/components/tagColors'

// Mirrors the backend's tags.create rules (the server has the final say).
export const TAG_NAME_MAX = 30
/** The most tags a team may have, inactive ones included (`tag_limit_reached` past it). */
export const MAX_TAGS_PER_TEAM = 10

export const createTagSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Name is required')
    .max(TAG_NAME_MAX, `Name is at most ${TAG_NAME_MAX} characters`),
  color: z.enum(TAG_COLORS),
})
export type CreateTagValues = z.infer<typeof createTagSchema>

export const editTagSchema = createTagSchema.extend({ is_active: z.boolean() })
export type EditTagValues = z.infer<typeof editTagSchema>
