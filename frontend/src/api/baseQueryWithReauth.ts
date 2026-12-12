import type {
  BaseQueryApi,
  BaseQueryFn,
  FetchArgs,
  FetchBaseQueryError,
} from '@reduxjs/toolkit/query'
import { fetchBaseQuery } from '@reduxjs/toolkit/query/react'
import { Mutex } from 'async-mutex'
import { type AuthState, clearSession, selectAccessToken, setAccessToken } from '@/auth/authSlice'
import { toQueryString } from './queryString'

const REFRESH_URL = '/api/auth.refresh'
const NO_REAUTH_URLS = new Set([
  REFRESH_URL,
  '/api/auth.login',
  '/api/auth.logout',
  '/api/auth.register',
])
const REAUTH_CODES = new Set(['token_expired', 'invalid_auth'])

const stateAuth = (getState: () => unknown) => getState() as { auth: AuthState }

const rawBaseQuery = fetchBaseQuery({
  baseUrl: `${window.location.origin}/`,
  credentials: 'same-origin',
  paramsSerializer: toQueryString,
  prepareHeaders: (headers, { getState }) => {
    const token = selectAccessToken(stateAuth(getState))
    if (token) headers.set('Authorization', `Bearer ${token}`)
    return headers
  },
})

const mutex = new Mutex()

const urlOf = (args: string | FetchArgs) => (typeof args === 'string' ? args : args.url)

function needsReauth(args: string | FetchArgs, error: FetchBaseQueryError | undefined) {
  if (!error || error.status !== 401 || NO_REAUTH_URLS.has(urlOf(args))) return false
  const code = (error.data as { error?: string } | undefined)?.error
  return code !== undefined && REAUTH_CODES.has(code)
}

/**
 * Refresh the access token through the raw base query, under the shared mutex.
 * If the token changed while we waited for the lock (someone else refreshed),
 * skip the call. Returns the current token, or null (and clears the session) when the refresh fails.
 */
export async function refreshAccessToken(
  api: Pick<BaseQueryApi, 'getState' | 'dispatch'> & Partial<BaseQueryApi>,
  tokenUsed: string | null,
  extraOptions: object = {},
): Promise<string | null> {
  const release = await mutex.acquire()
  try {
    const current = selectAccessToken(stateAuth(api.getState))
    // Token changed while we waited: another request already refreshed (or the session was cleared).
    if (current !== tokenUsed) return current
    const refreshed = await rawBaseQuery(
      { url: REFRESH_URL, method: 'POST', body: {} },
      { ...api, signal: new AbortController().signal } as BaseQueryApi,
      extraOptions,
    )
    const data = refreshed.data as { access_token?: string } | undefined
    const newToken = data?.access_token
    if (!newToken) {
      api.dispatch(clearSession())
      return null
    }
    api.dispatch(setAccessToken(newToken))
    return newToken
  } finally {
    release()
  }
}

export const baseQueryWithReauth: BaseQueryFn<
  string | FetchArgs,
  unknown,
  FetchBaseQueryError
> = async (args, api, extraOptions) => {
  // Let any in-flight refresh finish so we send the freshest token.
  await mutex.waitForUnlock()
  const tokenUsed = selectAccessToken(stateAuth(api.getState))
  let result = await rawBaseQuery(args, api, extraOptions)

  if (needsReauth(args, result.error)) {
    if (!(await refreshAccessToken(api, tokenUsed, extraOptions))) return result
    result = await rawBaseQuery(args, api, extraOptions)
  }
  return result
}
