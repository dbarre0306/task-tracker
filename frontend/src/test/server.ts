import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'
import type { ApiTestRequest, ApiTestResponse } from '@/api/generated'

// Handlers are typed from the generated API types so they stay in sync with the contract.
export const handlers = [
  http.post('/api/api.test', async ({ request }) => {
    const args = (await request.json()) as ApiTestRequest
    const body: ApiTestResponse = { ok: true, args }
    return HttpResponse.json(body)
  }),
]

export const server = setupServer(...handlers)
