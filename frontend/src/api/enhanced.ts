import { moveOnBoard } from '@/features/board/boardModel'
import { generatedApi } from './generated'

// Cache tags (providesTags / invalidatesTags) and optimistic updates are layered on here as
// stories add endpoints.
export const api = generatedApi.enhanceEndpoints({
  endpoints: {
    orgsList: { providesTags: ['Orgs'] },
    orgsInfo: { providesTags: ['Orgs'] },
    orgsCreate: { invalidatesTags: ['Orgs'] },
    orgsListMembers: { providesTags: ['Members'] },
    orgsAddMember: { invalidatesTags: ['Members'] },
    orgsChangeMemberRole: { invalidatesTags: ['Members'] },
    orgsRemoveMember: { invalidatesTags: ['Members'] },
    orgsSetMemberWipLimit: { invalidatesTags: ['Members'] },
    projectsList: { providesTags: ['Projects'] },
    projectsGet: { providesTags: ['Projects'] },
    projectsCreate: { invalidatesTags: ['Projects'] },
    projectsRename: { invalidatesTags: ['Projects'] },
    // A project's tasks stop counting toward its tags' task counts.
    projectsDelete: { invalidatesTags: ['Projects', 'Tags'] },
    tagsList: { providesTags: ['Tags'] },
    tagsCreate: { invalidatesTags: ['Tags'] },
    tagsUpdate: { invalidatesTags: ['Tags'] },
    // A deleted tag is gone from every task too.
    tagsDelete: { invalidatesTags: ['Tags', 'Tasks'] },
    commentsList: { providesTags: ['Comments'] },
    commentsAdd: { invalidatesTags: ['Comments'] },
    commentsDelete: { invalidatesTags: ['Comments'] },
    webhooksList: { providesTags: ['Webhooks'] },
    webhooksRegister: { invalidatesTags: ['Webhooks'] },
    webhooksDelete: { invalidatesTags: ['Webhooks'] },
    webhooksDeliveries: { providesTags: ['WebhookDeliveries'] },
    webhooksEnable: { invalidatesTags: ['Webhooks', 'WebhookDeliveries'] },
    tasksList: { providesTags: ['Tasks'] },
    tasksGetByKey: { providesTags: ['Tasks'] },
    tasksCreate: { invalidatesTags: ['Tasks'] },
    tasksDelete: { invalidatesTags: ['Tasks', 'Tags'] },
    tasksUpdate: { invalidatesTags: ['Tasks'] },
    tasksSetTags: { invalidatesTags: ['Tasks', 'Tags'] },
    tasksBoard: { providesTags: ['Tasks'] },
    tasksMove: {
      invalidatesTags: ['Tasks'],
      // Move the card on every cached board at once, and put it back if the server refuses.
      async onQueryStarted({ tasksMoveRequest: move }, { dispatch, getState, queryFulfilled }) {
        const patches = generatedApi.util
          .selectCachedArgsForQuery(getState(), 'tasksBoard')
          .map((args) =>
            dispatch(
              generatedApi.util.updateQueryData('tasksBoard', args, (board) => {
                Object.assign(board, moveOnBoard(board, move.task_id, move.status, move.position))
              }),
            ),
          )
        try {
          await queryFulfilled
        } catch {
          patches.forEach((p) => p.undo())
        }
      },
    },
  },
})

export const {
  useApiTestQuery,
  useAuthRegisterMutation,
  useAuthLoginMutation,
  useAuthLogoutMutation,
  useUsersMeQuery,
  useOrgsListQuery,
  useOrgsInfoQuery,
  useOrgsCreateMutation,
  useOrgsListMembersQuery,
  useOrgsAddMemberMutation,
  useOrgsChangeMemberRoleMutation,
  useOrgsRemoveMemberMutation,
  useOrgsSetMemberWipLimitMutation,
  useProjectsListQuery,
  useProjectsGetQuery,
  useProjectsCreateMutation,
  useProjectsRenameMutation,
  useProjectsDeleteMutation,
  useTagsListQuery,
  useTagsCreateMutation,
  useTagsUpdateMutation,
  useTagsDeleteMutation,
  useTasksListQuery,
  useTasksGetByKeyQuery,
  useTasksCreateMutation,
  useTasksDeleteMutation,
  useTasksUpdateMutation,
  useTasksBoardQuery,
  useTasksMoveMutation,
  useTasksSetTagsMutation,
  useCommentsListQuery,
  useCommentsAddMutation,
  useCommentsDeleteMutation,
  useWebhooksListQuery,
  useWebhooksRegisterMutation,
  useWebhooksDeleteMutation,
  useWebhooksDeliveriesQuery,
  useWebhooksEnableMutation,
} = api
