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
    projectsDelete: { invalidatesTags: ['Projects'] },
    tagsList: { providesTags: ['Tags'] },
    tagsCreate: { invalidatesTags: ['Tags'] },
    tagsUpdate: { invalidatesTags: ['Tags'] },
    tasksList: { providesTags: ['Tasks'] },
    tasksGetByKey: { providesTags: ['Tasks'] },
    tasksCreate: { invalidatesTags: ['Tasks'] },
    tasksDelete: { invalidatesTags: ['Tasks'] },
    tasksUpdate: { invalidatesTags: ['Tasks'] },
    tasksSetTags: { invalidatesTags: ['Tasks'] },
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
  useTasksListQuery,
  useTasksGetByKeyQuery,
  useTasksCreateMutation,
  useTasksDeleteMutation,
  useTasksUpdateMutation,
  useTasksBoardQuery,
  useTasksMoveMutation,
  useTasksSetTagsMutation,
} = api
