/**
 * Query-string parameters as the API reads them: a list repeats its key (`tags=a&tags=b`, which
 * FastAPI reads as a list) rather than `URLSearchParams`' comma-joined `tags=a,b`. Undefined
 * values are left out, as `fetchBaseQuery` does by default.
 */
export function toQueryString(params: Record<string, unknown>): string {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined) continue
    for (const item of Array.isArray(value) ? value : [value]) query.append(key, String(item))
  }
  return query.toString()
}
