import { generatedApi } from './generated'

// Cache tags (providesTags / invalidatesTags) and optimistic updates are layered on here as
// stories add endpoints. Nothing to enhance for the skeleton's api.test.
export const api = generatedApi.enhanceEndpoints({})

export const {
  useApiTestQuery,
  useAuthRegisterMutation,
  useAuthLoginMutation,
  useAuthLogoutMutation,
  useUsersMeQuery,
} = api
