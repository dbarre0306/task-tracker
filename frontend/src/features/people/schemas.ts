import { z } from 'zod'

// Mirror the backend's users.create and users.list bounds (the server has the final say).
export const FULL_NAME_MAX = 100
export const PEOPLE_SEARCH_MAX = 200
export const MAX_PEOPLE_PER_WORKSPACE = 50

export const createPersonSchema = z.object({
  fullName: z
    .string()
    .trim()
    .min(1, 'Name is required')
    .max(FULL_NAME_MAX, `At most ${FULL_NAME_MAX} characters`),
})
export type CreatePersonValues = z.infer<typeof createPersonSchema>
