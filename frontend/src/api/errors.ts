/** Extract `{status, code}` from an RTK Query error without trusting its shape. */
export function apiError(err: unknown): { status?: number; code?: string } {
  if (typeof err !== 'object' || err === null) return {}
  const e = err as { status?: unknown; data?: { error?: unknown } }
  return {
    status: typeof e.status === 'number' ? e.status : undefined,
    code: typeof e.data?.error === 'string' ? e.data.error : undefined,
  }
}
