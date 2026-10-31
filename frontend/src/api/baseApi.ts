import { createApi, fetchBaseQuery } from '@reduxjs/toolkit/query/react'

// Empty API; endpoints are injected by the codegen output (generated.ts) and
// enhanced with cache tags in enhanced.ts. Re-auth wrapper arrives with S1.
export const baseApi = createApi({
  reducerPath: 'api',
  baseQuery: fetchBaseQuery({ baseUrl: `${window.location.origin}/`, credentials: 'same-origin' }),
  tagTypes: [],
  endpoints: () => ({}),
})
