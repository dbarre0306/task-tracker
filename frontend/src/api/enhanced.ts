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
    projectsList: { providesTags: ['Projects'] },
    projectsGet: { providesTags: ['Projects'] },
    projectsCreate: { invalidatesTags: ['Projects'] },
    projectsRename: { invalidatesTags: ['Projects'] },
    projectsDelete: { invalidatesTags: ['Projects'] },
    tasksList: { providesTags: ['Tasks'] },
    tasksGetByKey: { providesTags: ['Tasks'] },
    tasksCreate: { invalidatesTags: ['Tasks'] },
    tasksDelete: { invalidatesTags: ['Tasks'] },
    tasksUpdate: { invalidatesTags: ['Tasks'] },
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
  useProjectsListQuery,
  useProjectsGetQuery,
  useProjectsCreateMutation,
  useProjectsRenameMutation,
  useProjectsDeleteMutation,
  useTasksListQuery,
  useTasksGetByKeyQuery,
  useTasksCreateMutation,
  useTasksDeleteMutation,
  useTasksUpdateMutation,
} = api
