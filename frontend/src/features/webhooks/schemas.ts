import { z } from 'zod'
import { WEBHOOK_EVENTS } from './events'

// Mirrors webhooks.register's shape; the server decides which URLs are allowed.
export const WEBHOOK_URL_MAX = 2048

export const registerWebhookSchema = z.object({
  url: z
    .string()
    .trim()
    .min(1, 'URL is required')
    .max(WEBHOOK_URL_MAX, `URL is at most ${WEBHOOK_URL_MAX} characters`),
  events: z.array(z.enum(WEBHOOK_EVENTS)).min(1, 'Choose at least one event'),
})
export type RegisterWebhookValues = z.infer<typeof registerWebhookSchema>
