import { z } from 'zod'

export const registerSchema = z.object({
  full_name: z.string().trim().min(1, 'Name is required'),
  email: z.string().min(1, 'Email is required').pipe(z.email('Enter a valid email')),
  password: z.string().min(8, 'Password must be at least 8 characters'),
})
export type RegisterValues = z.infer<typeof registerSchema>
