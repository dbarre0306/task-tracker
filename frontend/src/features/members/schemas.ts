import { z } from 'zod'

export const ROLES = ['owner', 'contributor', 'viewer'] as const

export const addMemberSchema = z.object({
  /** The picked person. */
  user_id: z.string().min(1, 'Pick someone to add'),
  role: z.enum(ROLES),
})
export type AddMemberValues = z.infer<typeof addMemberSchema>

// Mirrors the backend's teams.listCandidates search bound.
export const CANDIDATE_SEARCH_MAX = 200

// Mirrors the backend's teams.setMemberWipLimit bounds (the server has the final say).
export const WIP_LIMIT_MIN = 1
export const WIP_LIMIT_MAX = 99

/** A WIP limit as typed: a whole number in range, or empty for no limit. */
export const wipLimitSchema = z.object({
  wipLimit: z
    .string()
    .trim()
    .refine(
      (text) => text === '' || (/^\d+$/.test(text) && isWipLimitInRange(Number(text))),
      `Enter ${WIP_LIMIT_MIN}–${WIP_LIMIT_MAX}, or leave empty for no limit`,
    ),
})
export type WipLimitValues = z.infer<typeof wipLimitSchema>

function isWipLimitInRange(limit: number): boolean {
  return limit >= WIP_LIMIT_MIN && limit <= WIP_LIMIT_MAX
}

/** The limit a valid field holds: null for no limit. */
export function wipLimitFromText(text: string): number | null {
  return text.trim() === '' ? null : Number(text)
}

export function wipLimitToText(limit: number | null): string {
  return limit === null ? '' : String(limit)
}
