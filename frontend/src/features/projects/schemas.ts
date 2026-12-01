import { z } from 'zod'

// Mirrors the backend's projects.create rules (the server has the final say).
export const NAME_MAX = 80
export const KEY_PATTERN = /^[A-Z]{2,6}$/
export const KEY_RULE = 'A project key must be two to six capital letters, for example API.'

export const createProjectSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Name is required')
    .max(NAME_MAX, `Name is at most ${NAME_MAX} characters`),
  key: z.string().min(1, 'Key is required').regex(KEY_PATTERN, KEY_RULE),
})
export type CreateProjectValues = z.infer<typeof createProjectSchema>

export const renameProjectSchema = createProjectSchema.pick({ name: true })
export type RenameProjectValues = z.infer<typeof renameProjectSchema>
