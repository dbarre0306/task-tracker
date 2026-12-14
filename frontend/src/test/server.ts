import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'
import type {
  ApiTestRequest,
  ApiTestResponse,
  OrgsListResponse,
  TagsListResponse,
  CommentsListResponse,
  UsersMeResponse,
} from '@/api/generated'
import { testUser, testWorkspace } from './fixtures'

// Handlers are typed from the generated API types so they stay in sync with the contract.
export const handlers = [
  http.post('/api/api.test', async ({ request }) => {
    const args = (await request.json()) as ApiTestRequest
    const body: ApiTestResponse = { ok: true, args }
    return HttpResponse.json(body)
  }),
  // Default: the test user, in the "Blue Harbor" workspace (the rail and People show its name).
  http.get('/api/users.me', () => {
    const body: UsersMeResponse = { ok: true, user: testUser, workspace: testWorkspace }
    return HttpResponse.json(body)
  }),
  // Default: the signed-in user has no organizations. Tests override with server.use(...).
  http.get('/api/orgs.list', () => {
    const body: OrgsListResponse = { ok: true, orgs: [], response_metadata: {} }
    return HttpResponse.json(body)
  }),
  // Default: the org has no tags (the task filter bar and the tag picker ask).
  http.get('/api/tags.list', () => {
    const body: TagsListResponse = { ok: true, tags: [], has_more: false }
    return HttpResponse.json(body)
  }),
  // Default: a task has no comments yet (every task sheet asks).
  http.get('/api/comments.list', () => {
    const body: CommentsListResponse = { ok: true, comments: [], has_more: false }
    return HttpResponse.json(body)
  }),
]

export const server = setupServer(...handlers)
