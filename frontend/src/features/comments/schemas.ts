import { z } from 'zod'

// Mirrors the backend's comments.add rules (the server has the final say).
export const COMMENT_MAX = 10_000

export const commentSchema = z.object({
  body: z
    .string()
    .trim()
    .min(1, 'Write something first')
    .max(COMMENT_MAX, `A comment is at most ${COMMENT_MAX.toLocaleString('en')} characters`),
})
export type CommentValues = z.infer<typeof commentSchema>
