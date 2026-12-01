import { z } from 'zod'

export const ROLES = ['owner', 'contributor', 'viewer'] as const

export const addMemberSchema = z.object({
  email: z.string().trim().min(1, 'Email is required').email('Enter a valid email address'),
  role: z.enum(ROLES),
})
export type AddMemberValues = z.infer<typeof addMemberSchema>
