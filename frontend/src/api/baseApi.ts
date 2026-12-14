import { createApi } from '@reduxjs/toolkit/query/react'
import { baseQueryWithReauth } from './baseQueryWithReauth'

// Empty API; endpoints are injected by the codegen output (generated.ts) and
// enhanced with cache tags in enhanced.ts.
// Requests go through baseQueryWithReauth (bearer header + single-flight refresh on 401).
export const baseApi = createApi({
  reducerPath: 'api',
  baseQuery: baseQueryWithReauth,
  tagTypes: [
    'Teams',
    'Members',
    'People',
    'Projects',
    'Tasks',
    'Tags',
    'Comments',
    'Webhooks',
    'WebhookDeliveries',
  ],
  endpoints: () => ({}),
})
