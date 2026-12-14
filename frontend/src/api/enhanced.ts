import { moveOnBoard } from '@/features/board/boardModel'
import { generatedApi } from './generated'

// Cache tags (providesTags / invalidatesTags) and optimistic updates are layered on here as
// stories add endpoints.
export const api = generatedApi.enhanceEndpoints({
  endpoints: {
    orgsList: { providesTags: ['Orgs'] },
    // Tasks, WIP limits (Members), deleted projects and orgs all change what it shows.
    dashboardGet: { providesTags: ['Tasks', 'Members', 'Projects', 'Orgs'] },
    orgsInfo: { providesTags: ['Orgs'] },
    orgsCreate: { invalidatesTags: ['Orgs', 'People'] },
    orgsListMembers: { providesTags: ['Members'] },
    // Adding or removing a member, or creating a person, changes who can still be added.
    orgsListCandidates: { providesTags: ['Members', 'People'] },
    // Membership changes show on the People page as each person's orgs and roles.
    orgsAddMember: { invalidatesTags: ['Members', 'People'] },
    orgsChangeMemberRole: { invalidatesTags: ['Members', 'People'] },
    orgsRemoveMember: { invalidatesTags: ['Members', 'People'] },
    usersList: { providesTags: ['People'] },
    usersCreate: { invalidatesTags: ['People'] },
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
    // "Load more" pages accumulate in one cache entry per filter: the cursor is left out of the
    // key, a first page (no cursor) replaces what is there, and each later page is appended.
    auditList: {
      serializeQueryArgs: ({ queryArgs: { orgId, entityType, actorId, limit } }) => ({
        orgId,
        entityType,
        actorId,
        limit,
      }),
      merge: (cached, page, { arg }) => {
        if (!arg.cursor) return page
        cached.entries.push(...page.entries)
        cached.response_metadata = page.response_metadata
      },
      forceRefetch: ({ currentArg, previousArg }) => currentArg?.cursor !== previousArg?.cursor,
    },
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
  useAuditListQuery,
  useDashboardGetQuery,
  useAuthRegisterMutation,
  useAuthLoginMutation,
  useAuthLogoutMutation,
  useUsersMeQuery,
  useUsersListQuery,
  useUsersCreateMutation,
  useOrgsListQuery,
  useOrgsInfoQuery,
  useOrgsCreateMutation,
  useOrgsListMembersQuery,
  useOrgsListCandidatesQuery,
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
