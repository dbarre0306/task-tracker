/** Extract `{status, code, message}` from an RTK Query error without trusting its shape. */
export function apiError(err: unknown): { status?: number; code?: string; message?: string } {
  if (typeof err !== 'object' || err === null) return {}
  const e = err as { status?: unknown; data?: { error?: unknown; message?: unknown } }
  return {
    status: typeof e.status === 'number' ? e.status : undefined,
    code: typeof e.data?.error === 'string' ? e.data.error : undefined,
    message: typeof e.data?.message === 'string' ? e.data.message : undefined,
  }
}

/** The per-field problems of a 422 `invalid_arguments` error, or none for any other error. */
export function apiFieldErrors(err: unknown): { field: string; message: string }[] {
  if (typeof err !== 'object' || err === null) return []
  const fields = (err as { data?: { details?: { fields?: unknown } } }).data?.details?.fields
  if (!Array.isArray(fields)) return []
  return fields.filter(
    (f): f is { field: string; message: string } =>
      typeof f?.field === 'string' && typeof f?.message === 'string',
  )
}

/** The message a 422 `invalid_arguments` error gives for one field, if it names that field. */
export function apiFieldError(err: unknown, field: string): string | undefined {
  return apiFieldErrors(err).find((f) => f.field === field)?.message
}
