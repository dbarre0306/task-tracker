import { z } from 'zod'

// Mirrors the backend's projects.create name rule. The key's format rule comes with the
// key-tidying task; for now only presence is checked and the server has the final say.
export const NAME_MAX = 80

export const createProjectSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'Name is required')
    .max(NAME_MAX, `Name is at most ${NAME_MAX} characters`),
  key: z.string().trim().min(1, 'Key is required'),
})
export type CreateProjectValues = z.infer<typeof createProjectSchema>
