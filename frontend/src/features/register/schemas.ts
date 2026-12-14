import { z } from 'zod'

export const registerSchema = z
  .object({
    full_name: z.string().trim().min(1, 'Name is required'),
    workspace_name: z
      .string()
      .trim()
      .min(1, 'Workspace name is required')
      .max(40, 'Use at most 40 characters'),
    password: z.string().min(8, 'Password must be at least 8 characters'),
    confirm_password: z.string().min(1, 'Type the password again'),
  })
  .refine(passwordsMatch, { path: ['confirm_password'], message: "Passwords don't match" })
/** The confirmation is only checked here; the server never sees it. */
function passwordsMatch(values: { password: string; confirm_password: string }): boolean {
  return values.confirm_password === '' || values.password === values.confirm_password
}

export type RegisterValues = z.infer<typeof registerSchema>

/** Lowercase a-z and 0-9 only, accents dropped: how the server compares workspace names. */
function plainLetters(text: string): string {
  return text
    .normalize('NFKD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]/g, '')
}

/**
 * A preview of the address the server will make: first initial and last name at the workspace
 * (`dbarre@blueharbor.test`), or null until both are usable. The server's answer is the real one.
 */
export function previewEmail(fullName: string, workspaceName: string): string | null {
  const words = fullName.split(/\s+/).map(plainLetters).filter(Boolean)
  const domain = plainLetters(workspaceName).slice(0, 40)
  if (words.length === 0 || domain.length < 3) return null
  const local = words.length >= 2 ? words[0][0] + words[words.length - 1] : words[0]
  return `${local}@${domain}.test`
}
