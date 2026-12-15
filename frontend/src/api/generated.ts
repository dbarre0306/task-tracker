import { baseApi as api } from "./baseApi";
const injectedRtkApi = api.injectEndpoints({
  endpoints: (build) => ({
    apiTest: build.query<ApiTestApiResponse, ApiTestApiArg>({
      query: (queryArg) => ({
        url: `/api/api.test`,
        method: "POST",
        body: queryArg.apiTestRequest,
      }),
    }),
    auditList: build.query<AuditListApiResponse, AuditListApiArg>({
      query: (queryArg) => ({
        url: `/api/audit.list`,
        params: {
          cursor: queryArg.cursor,
          limit: queryArg.limit,
          team_id: queryArg.teamId,
          entity_type: queryArg.entityType,
          actor_id: queryArg.actorId,
        },
      }),
    }),
    authLogin: build.mutation<AuthLoginApiResponse, AuthLoginApiArg>({
      query: (queryArg) => ({
        url: `/api/auth.login`,
        method: "POST",
        body: queryArg.authLoginRequest,
      }),
    }),
    authLogout: build.mutation<AuthLogoutApiResponse, AuthLogoutApiArg>({
      query: (queryArg) => ({
        url: `/api/auth.logout`,
        method: "POST",
        body: queryArg.authLogoutRequest,
      }),
    }),
    authRefresh: build.mutation<AuthRefreshApiResponse, AuthRefreshApiArg>({
      query: (queryArg) => ({
        url: `/api/auth.refresh`,
        method: "POST",
        body: queryArg.authRefreshRequest,
      }),
    }),
    authRegister: build.mutation<AuthRegisterApiResponse, AuthRegisterApiArg>({
      query: (queryArg) => ({
        url: `/api/auth.register`,
        method: "POST",
        body: queryArg.authRegisterRequest,
      }),
    }),
    commentsAdd: build.mutation<CommentsAddApiResponse, CommentsAddApiArg>({
      query: (queryArg) => ({
        url: `/api/comments.add`,
        method: "POST",
        body: queryArg.commentsAddRequest,
      }),
    }),
    commentsDelete: build.mutation<
      CommentsDeleteApiResponse,
      CommentsDeleteApiArg
    >({
      query: (queryArg) => ({
        url: `/api/comments.delete`,
        method: "POST",
        body: queryArg.commentsDeleteRequest,
      }),
    }),
    commentsList: build.query<CommentsListApiResponse, CommentsListApiArg>({
      query: (queryArg) => ({
        url: `/api/comments.list`,
        params: {
          task_id: queryArg.taskId,
          limit: queryArg.limit,
        },
      }),
    }),
    dashboardGet: build.query<DashboardGetApiResponse, DashboardGetApiArg>({
      query: (queryArg) => ({
        url: `/api/dashboard.get`,
        params: {
          today: queryArg.today,
          team_id: queryArg.teamId,
          limit: queryArg.limit,
        },
      }),
    }),
    projectsCreate: build.mutation<
      ProjectsCreateApiResponse,
      ProjectsCreateApiArg
    >({
      query: (queryArg) => ({
        url: `/api/projects.create`,
        method: "POST",
        body: queryArg.projectsCreateRequest,
      }),
    }),
    projectsDelete: build.mutation<
      ProjectsDeleteApiResponse,
      ProjectsDeleteApiArg
    >({
      query: (queryArg) => ({
        url: `/api/projects.delete`,
        method: "POST",
        body: queryArg.projectsDeleteRequest,
      }),
    }),
    projectsGet: build.query<ProjectsGetApiResponse, ProjectsGetApiArg>({
      query: (queryArg) => ({
        url: `/api/projects.get`,
        params: {
          team_id: queryArg.teamId,
          key: queryArg.key,
        },
      }),
    }),
    projectsList: build.query<ProjectsListApiResponse, ProjectsListApiArg>({
      query: (queryArg) => ({
        url: `/api/projects.list`,
        params: {
          team_id: queryArg.teamId,
          search: queryArg.search,
          sort: queryArg.sort,
          dir: queryArg.dir,
          limit: queryArg.limit,
        },
      }),
    }),
    projectsRename: build.mutation<
      ProjectsRenameApiResponse,
      ProjectsRenameApiArg
    >({
      query: (queryArg) => ({
        url: `/api/projects.rename`,
        method: "POST",
        body: queryArg.projectsRenameRequest,
      }),
    }),
    tagsCreate: build.mutation<TagsCreateApiResponse, TagsCreateApiArg>({
      query: (queryArg) => ({
        url: `/api/tags.create`,
        method: "POST",
        body: queryArg.tagsCreateRequest,
      }),
    }),
    tagsDelete: build.mutation<TagsDeleteApiResponse, TagsDeleteApiArg>({
      query: (queryArg) => ({
        url: `/api/tags.delete`,
        method: "POST",
        body: queryArg.tagsDeleteRequest,
      }),
    }),
    tagsList: build.query<TagsListApiResponse, TagsListApiArg>({
      query: (queryArg) => ({
        url: `/api/tags.list`,
        params: {
          team_id: queryArg.teamId,
          search: queryArg.search,
          active: queryArg.active,
          sort: queryArg.sort,
          dir: queryArg.dir,
          limit: queryArg.limit,
        },
      }),
    }),
    tagsUpdate: build.mutation<TagsUpdateApiResponse, TagsUpdateApiArg>({
      query: (queryArg) => ({
        url: `/api/tags.update`,
        method: "POST",
        body: queryArg.tagsUpdateRequest,
      }),
    }),
    tasksBoard: build.query<TasksBoardApiResponse, TasksBoardApiArg>({
      query: (queryArg) => ({
        url: `/api/tasks.board`,
        params: {
          project_id: queryArg.projectId,
          limit_todo: queryArg.limitTodo,
          limit_in_progress: queryArg.limitInProgress,
          limit_done: queryArg.limitDone,
          limit_cancelled: queryArg.limitCancelled,
        },
      }),
    }),
    tasksCreate: build.mutation<TasksCreateApiResponse, TasksCreateApiArg>({
      query: (queryArg) => ({
        url: `/api/tasks.create`,
        method: "POST",
        body: queryArg.tasksCreateRequest,
      }),
    }),
    tasksDelete: build.mutation<TasksDeleteApiResponse, TasksDeleteApiArg>({
      query: (queryArg) => ({
        url: `/api/tasks.delete`,
        method: "POST",
        body: queryArg.tasksDeleteRequest,
      }),
    }),
    tasksGet: build.query<TasksGetApiResponse, TasksGetApiArg>({
      query: (queryArg) => ({
        url: `/api/tasks.get`,
        params: {
          task_id: queryArg.taskId,
        },
      }),
    }),
    tasksGetByKey: build.query<TasksGetByKeyApiResponse, TasksGetByKeyApiArg>({
      query: (queryArg) => ({
        url: `/api/tasks.getByKey`,
        params: {
          team_id: queryArg.teamId,
          key: queryArg.key,
        },
      }),
    }),
    tasksList: build.query<TasksListApiResponse, TasksListApiArg>({
      query: (queryArg) => ({
        url: `/api/tasks.list`,
        params: {
          project_id: queryArg.projectId,
          status: queryArg.status,
          priority: queryArg.priority,
          assignee: queryArg.assignee,
          search: queryArg.search,
          tags: queryArg.tags,
          deleted: queryArg.deleted,
          sort: queryArg.sort,
          dir: queryArg.dir,
          limit: queryArg.limit,
        },
      }),
    }),
    tasksMove: build.mutation<TasksMoveApiResponse, TasksMoveApiArg>({
      query: (queryArg) => ({
        url: `/api/tasks.move`,
        method: "POST",
        body: queryArg.tasksMoveRequest,
      }),
    }),
    tasksSetTags: build.mutation<TasksSetTagsApiResponse, TasksSetTagsApiArg>({
      query: (queryArg) => ({
        url: `/api/tasks.setTags`,
        method: "POST",
        body: queryArg.tasksSetTagsRequest,
      }),
    }),
    tasksUpdate: build.mutation<TasksUpdateApiResponse, TasksUpdateApiArg>({
      query: (queryArg) => ({
        url: `/api/tasks.update`,
        method: "POST",
        body: queryArg.tasksUpdateRequest,
      }),
    }),
    teamsAddMember: build.mutation<
      TeamsAddMemberApiResponse,
      TeamsAddMemberApiArg
    >({
      query: (queryArg) => ({
        url: `/api/teams.addMember`,
        method: "POST",
        body: queryArg.teamsAddMemberRequest,
      }),
    }),
    teamsChangeMemberRole: build.mutation<
      TeamsChangeMemberRoleApiResponse,
      TeamsChangeMemberRoleApiArg
    >({
      query: (queryArg) => ({
        url: `/api/teams.changeMemberRole`,
        method: "POST",
        body: queryArg.teamsChangeMemberRoleRequest,
      }),
    }),
    teamsCreate: build.mutation<TeamsCreateApiResponse, TeamsCreateApiArg>({
      query: (queryArg) => ({
        url: `/api/teams.create`,
        method: "POST",
        body: queryArg.teamsCreateRequest,
      }),
    }),
    teamsInfo: build.query<TeamsInfoApiResponse, TeamsInfoApiArg>({
      query: (queryArg) => ({
        url: `/api/teams.info`,
        params: {
          team_id: queryArg.teamId,
        },
      }),
    }),
    teamsList: build.query<TeamsListApiResponse, TeamsListApiArg>({
      query: (queryArg) => ({
        url: `/api/teams.list`,
        params: {
          cursor: queryArg.cursor,
          limit: queryArg.limit,
        },
      }),
    }),
    teamsListCandidates: build.query<
      TeamsListCandidatesApiResponse,
      TeamsListCandidatesApiArg
    >({
      query: (queryArg) => ({
        url: `/api/teams.listCandidates`,
        params: {
          team_id: queryArg.teamId,
          search: queryArg.search,
          limit: queryArg.limit,
        },
      }),
    }),
    teamsListMembers: build.query<
      TeamsListMembersApiResponse,
      TeamsListMembersApiArg
    >({
      query: (queryArg) => ({
        url: `/api/teams.listMembers`,
        params: {
          team_id: queryArg.teamId,
        },
      }),
    }),
    teamsRemoveMember: build.mutation<
      TeamsRemoveMemberApiResponse,
      TeamsRemoveMemberApiArg
    >({
      query: (queryArg) => ({
        url: `/api/teams.removeMember`,
        method: "POST",
        body: queryArg.teamsRemoveMemberRequest,
      }),
    }),
    teamsSetMemberWipLimit: build.mutation<
      TeamsSetMemberWipLimitApiResponse,
      TeamsSetMemberWipLimitApiArg
    >({
      query: (queryArg) => ({
        url: `/api/teams.setMemberWipLimit`,
        method: "POST",
        body: queryArg.teamsSetMemberWipLimitRequest,
      }),
    }),
    usersCreate: build.mutation<UsersCreateApiResponse, UsersCreateApiArg>({
      query: (queryArg) => ({
        url: `/api/users.create`,
        method: "POST",
        body: queryArg.usersCreateRequest,
      }),
    }),
    usersList: build.query<UsersListApiResponse, UsersListApiArg>({
      query: (queryArg) => ({
        url: `/api/users.list`,
        params: {
          search: queryArg.search,
          limit: queryArg.limit,
        },
      }),
    }),
    usersMe: build.query<UsersMeApiResponse, UsersMeApiArg>({
      query: () => ({ url: `/api/users.me` }),
    }),
    webhooksDelete: build.mutation<
      WebhooksDeleteApiResponse,
      WebhooksDeleteApiArg
    >({
      query: (queryArg) => ({
        url: `/api/webhooks.delete`,
        method: "POST",
        body: queryArg.webhooksDeleteRequest,
      }),
    }),
    webhooksDeliveries: build.query<
      WebhooksDeliveriesApiResponse,
      WebhooksDeliveriesApiArg
    >({
      query: (queryArg) => ({
        url: `/api/webhooks.deliveries`,
        params: {
          cursor: queryArg.cursor,
          limit: queryArg.limit,
          webhook_id: queryArg.webhookId,
        },
      }),
    }),
    webhooksEnable: build.mutation<
      WebhooksEnableApiResponse,
      WebhooksEnableApiArg
    >({
      query: (queryArg) => ({
        url: `/api/webhooks.enable`,
        method: "POST",
        body: queryArg.webhooksEnableRequest,
      }),
    }),
    webhooksList: build.query<WebhooksListApiResponse, WebhooksListApiArg>({
      query: (queryArg) => ({
        url: `/api/webhooks.list`,
        params: {
          team_id: queryArg.teamId,
          limit: queryArg.limit,
        },
      }),
    }),
    webhooksRegister: build.mutation<
      WebhooksRegisterApiResponse,
      WebhooksRegisterApiArg
    >({
      query: (queryArg) => ({
        url: `/api/webhooks.register`,
        method: "POST",
        body: queryArg.webhooksRegisterRequest,
      }),
    }),
    healthz: build.query<HealthzApiResponse, HealthzApiArg>({
      query: () => ({ url: `/healthz` }),
    }),
    readyz: build.query<ReadyzApiResponse, ReadyzApiArg>({
      query: () => ({ url: `/readyz` }),
    }),
  }),
  overrideExisting: false,
});
export { injectedRtkApi as generatedApi };
export type ApiTestApiResponse =
  /** status 200 Successful Response */ ApiTestResponse;
export type ApiTestApiArg = {
  apiTestRequest: ApiTestRequest;
};
export type AuditListApiResponse =
  /** status 200 Successful Response */ AuditListResponse;
export type AuditListApiArg = {
  cursor?: string;
  limit?: number;
  teamId: string;
  entityType?: EntityType | null;
  actorId?: string | null;
};
export type AuthLoginApiResponse =
  /** status 200 Successful Response */ AuthLoginResponse;
export type AuthLoginApiArg = {
  authLoginRequest: AuthLoginRequest;
};
export type AuthLogoutApiResponse =
  /** status 200 Successful Response */ AuthLogoutResponse;
export type AuthLogoutApiArg = {
  authLogoutRequest: AuthLogoutRequest;
};
export type AuthRefreshApiResponse =
  /** status 200 Successful Response */ AuthRefreshResponse;
export type AuthRefreshApiArg = {
  authRefreshRequest: AuthRefreshRequest;
};
export type AuthRegisterApiResponse =
  /** status 200 Successful Response */ AuthRegisterResponse;
export type AuthRegisterApiArg = {
  authRegisterRequest: AuthRegisterRequest;
};
export type CommentsAddApiResponse =
  /** status 200 Successful Response */ CommentsAddResponse;
export type CommentsAddApiArg = {
  commentsAddRequest: CommentsAddRequest;
};
export type CommentsDeleteApiResponse =
  /** status 200 Successful Response */ CommentsDeleteResponse;
export type CommentsDeleteApiArg = {
  commentsDeleteRequest: CommentsDeleteRequest;
};
export type CommentsListApiResponse =
  /** status 200 Successful Response */ CommentsListResponse;
export type CommentsListApiArg = {
  taskId: string;
  limit?: number;
};
export type DashboardGetApiResponse =
  /** status 200 Successful Response */ DashboardGetResponse;
export type DashboardGetApiArg = {
  today: string;
  teamId?: string | null;
  limit?: number;
};
export type ProjectsCreateApiResponse =
  /** status 200 Successful Response */ ProjectsCreateResponse;
export type ProjectsCreateApiArg = {
  projectsCreateRequest: ProjectsCreateRequest;
};
export type ProjectsDeleteApiResponse =
  /** status 200 Successful Response */ ProjectsDeleteResponse;
export type ProjectsDeleteApiArg = {
  projectsDeleteRequest: ProjectsDeleteRequest;
};
export type ProjectsGetApiResponse =
  /** status 200 Successful Response */ ProjectsGetResponse;
export type ProjectsGetApiArg = {
  teamId: string;
  key: string;
};
export type ProjectsListApiResponse =
  /** status 200 Successful Response */ ProjectsListResponse;
export type ProjectsListApiArg = {
  teamId: string;
  search?: string;
  sort?: ProjectSort;
  dir?: SortDirection;
  limit?: number;
};
export type ProjectsRenameApiResponse =
  /** status 200 Successful Response */ ProjectsRenameResponse;
export type ProjectsRenameApiArg = {
  projectsRenameRequest: ProjectsRenameRequest;
};
export type TagsCreateApiResponse =
  /** status 200 Successful Response */ TagsCreateResponse;
export type TagsCreateApiArg = {
  tagsCreateRequest: TagsCreateRequest;
};
export type TagsDeleteApiResponse =
  /** status 200 Successful Response */ TagsDeleteResponse;
export type TagsDeleteApiArg = {
  tagsDeleteRequest: TagsDeleteRequest;
};
export type TagsListApiResponse =
  /** status 200 Successful Response */ TagsListResponse;
export type TagsListApiArg = {
  teamId: string;
  search?: string;
  active?: ActiveFilter;
  sort?: TagSort;
  dir?: SortDirection;
  limit?: number;
};
export type TagsUpdateApiResponse =
  /** status 200 Successful Response */ TagsUpdateResponse;
export type TagsUpdateApiArg = {
  tagsUpdateRequest: TagsUpdateRequest;
};
export type TasksBoardApiResponse =
  /** status 200 Successful Response */ TasksBoardResponse;
export type TasksBoardApiArg = {
  projectId: string;
  /** How many cards to send from the top of the column (default 50). */
  limitTodo?: number;
  /** How many cards to send from the top of the column (default 50). */
  limitInProgress?: number;
  /** How many cards to send from the top of the column (default 50). */
  limitDone?: number;
  /** How many cards to send from the top of the column (default 50). */
  limitCancelled?: number;
};
export type TasksCreateApiResponse =
  /** status 200 Successful Response */ TasksCreateResponse;
export type TasksCreateApiArg = {
  tasksCreateRequest: TasksCreateRequest;
};
export type TasksDeleteApiResponse =
  /** status 200 Successful Response */ TasksDeleteResponse;
export type TasksDeleteApiArg = {
  tasksDeleteRequest: TasksDeleteRequest;
};
export type TasksGetApiResponse =
  /** status 200 Successful Response */ TasksGetResponse;
export type TasksGetApiArg = {
  taskId: string;
};
export type TasksGetByKeyApiResponse =
  /** status 200 Successful Response */ TasksGetByKeyResponse;
export type TasksGetByKeyApiArg = {
  teamId: string;
  key: string;
};
export type TasksListApiResponse =
  /** status 200 Successful Response */ TasksListResponse;
export type TasksListApiArg = {
  projectId: string;
  status?: TaskStatus | null;
  priority?: Priority | null;
  assignee?: string | "unassigned" | null;
  search?: string;
  tags?: string[];
  deleted?: boolean;
  sort?: TaskSort;
  dir?: SortDirection;
  limit?: number;
};
export type TasksMoveApiResponse =
  /** status 200 Successful Response */ TasksMoveResponse;
export type TasksMoveApiArg = {
  tasksMoveRequest: TasksMoveRequest;
};
export type TasksSetTagsApiResponse =
  /** status 200 Successful Response */ TasksSetTagsResponse;
export type TasksSetTagsApiArg = {
  tasksSetTagsRequest: TasksSetTagsRequest;
};
export type TasksUpdateApiResponse =
  /** status 200 Successful Response */ TasksUpdateResponse;
export type TasksUpdateApiArg = {
  tasksUpdateRequest: TasksUpdateRequest;
};
export type TeamsAddMemberApiResponse =
  /** status 200 Successful Response */ TeamsAddMemberResponse;
export type TeamsAddMemberApiArg = {
  teamsAddMemberRequest: TeamsAddMemberRequest;
};
export type TeamsChangeMemberRoleApiResponse =
  /** status 200 Successful Response */ TeamsChangeMemberRoleResponse;
export type TeamsChangeMemberRoleApiArg = {
  teamsChangeMemberRoleRequest: TeamsChangeMemberRoleRequest;
};
export type TeamsCreateApiResponse =
  /** status 200 Successful Response */ TeamsCreateResponse;
export type TeamsCreateApiArg = {
  teamsCreateRequest: TeamsCreateRequest;
};
export type TeamsInfoApiResponse =
  /** status 200 Successful Response */ TeamsInfoResponse;
export type TeamsInfoApiArg = {
  teamId: string;
};
export type TeamsListApiResponse =
  /** status 200 Successful Response */ TeamsListResponse;
export type TeamsListApiArg = {
  cursor?: string;
  limit?: number;
};
export type TeamsListCandidatesApiResponse =
  /** status 200 Successful Response */ TeamsListCandidatesResponse;
export type TeamsListCandidatesApiArg = {
  teamId: string;
  search?: string;
  limit?: number;
};
export type TeamsListMembersApiResponse =
  /** status 200 Successful Response */ TeamsListMembersResponse;
export type TeamsListMembersApiArg = {
  teamId: string;
};
export type TeamsRemoveMemberApiResponse =
  /** status 200 Successful Response */ TeamsRemoveMemberResponse;
export type TeamsRemoveMemberApiArg = {
  teamsRemoveMemberRequest: TeamsRemoveMemberRequest;
};
export type TeamsSetMemberWipLimitApiResponse =
  /** status 200 Successful Response */ TeamsSetMemberWipLimitResponse;
export type TeamsSetMemberWipLimitApiArg = {
  teamsSetMemberWipLimitRequest: TeamsSetMemberWipLimitRequest;
};
export type UsersCreateApiResponse =
  /** status 200 Successful Response */ UsersCreateResponse;
export type UsersCreateApiArg = {
  usersCreateRequest: UsersCreateRequest;
};
export type UsersListApiResponse =
  /** status 200 Successful Response */ UsersListResponse;
export type UsersListApiArg = {
  search?: string;
  limit?: number;
};
export type UsersMeApiResponse =
  /** status 200 Successful Response */ UsersMeResponse;
export type UsersMeApiArg = void;
export type WebhooksDeleteApiResponse =
  /** status 200 Successful Response */ WebhooksDeleteResponse;
export type WebhooksDeleteApiArg = {
  webhooksDeleteRequest: WebhooksDeleteRequest;
};
export type WebhooksDeliveriesApiResponse =
  /** status 200 Successful Response */ WebhooksDeliveriesResponse;
export type WebhooksDeliveriesApiArg = {
  cursor?: string;
  limit?: number;
  webhookId: string;
};
export type WebhooksEnableApiResponse =
  /** status 200 Successful Response */ WebhooksEnableResponse;
export type WebhooksEnableApiArg = {
  webhooksEnableRequest: WebhooksEnableRequest;
};
export type WebhooksListApiResponse =
  /** status 200 Successful Response */ WebhooksListResponse;
export type WebhooksListApiArg = {
  teamId: string;
  limit?: number;
};
export type WebhooksRegisterApiResponse =
  /** status 200 Successful Response */ WebhooksRegisterResponse;
export type WebhooksRegisterApiArg = {
  webhooksRegisterRequest: WebhooksRegisterRequest;
};
export type HealthzApiResponse =
  /** status 200 Successful Response */ LivenessResponse;
export type HealthzApiArg = void;
export type ReadyzApiResponse =
  /** status 200 Successful Response */ ReadinessResponse;
export type ReadyzApiArg = void;
export type ApiTestResponse = {
  args: {
    [key: string]: any;
  };
  ok?: true;
};
export type ErrorResponse = {
  details?: {
    [key: string]: any;
  } | null;
  error: string;
  message: string;
  ok?: boolean;
};
export type ApiTestRequest = {
  [key: string]: any;
};
export type AuditActorOut = {
  full_name: string;
  id: string;
};
export type AuditEntryOut = {
  action: string;
  actor: AuditActorOut;
  changes: {
    [key: string]: any;
  };
  created_at: string;
  entity_id: string;
  entity_type: string;
  id: string;
};
export type ResponseMetadata = {
  next_cursor?: string;
};
export type AuditListResponse = {
  entries: AuditEntryOut[];
  ok?: true;
  response_metadata: ResponseMetadata;
};
export type EntityType =
  "team" | "membership" | "project" | "task" | "tag" | "comment" | "webhook";
export type UserOut = {
  email: string;
  full_name: string;
  id: string;
};
export type AuthLoginResponse = {
  access_token: string;
  ok?: true;
  user: UserOut;
};
export type AuthLoginRequest = {
  email: string;
  password: string;
};
export type AuthLogoutResponse = {
  ok?: true;
};
export type AuthLogoutRequest = {};
export type AuthRefreshResponse = {
  access_token: string;
  ok?: true;
};
export type AuthRefreshRequest = {};
export type AuthRegisterResponse = {
  ok?: true;
  user: UserOut;
};
export type AuthRegisterRequest = {
  full_name: string;
  password: string;
  workspace_name: string;
};
export type CommentOut = {
  author_id: string;
  body: string;
  created_at: string;
  id: string;
  task_id: string;
};
export type CommentsAddResponse = {
  comment: CommentOut;
  ok?: true;
};
export type CommentsAddRequest = {
  body: string;
  task_id: string;
};
export type CommentsDeleteResponse = {
  ok?: true;
};
export type CommentsDeleteRequest = {
  comment_id: string;
};
export type CommentAuthorOut = {
  id: string;
  name: string;
};
export type CommentListItemOut = {
  author: CommentAuthorOut;
  body: string;
  created_at: string;
  id: string;
  task_id: string;
};
export type CommentsListResponse = {
  comments: CommentListItemOut[];
  has_more: boolean;
  ok?: true;
};
export type DueDayOut = {
  count: number;
  day: string;
};
export type DashboardAssigneeOut = {
  id: string;
  name: string;
};
export type Priority = "low" | "medium" | "high" | "urgent";
export type DashboardProjectOut = {
  key: string;
  name: string;
};
export type TaskStatus = "todo" | "in_progress" | "done" | "cancelled";
export type DashboardTeamOut = {
  id: string;
  name: string;
  slug: string;
};
export type DashboardTaskOut = {
  assignee: DashboardAssigneeOut | null;
  due_date: string | null;
  id: string;
  key: string;
  priority: Priority;
  project: DashboardProjectOut;
  status: TaskStatus;
  team: DashboardTeamOut;
  title: string;
};
export type DashboardTaskListOut = {
  tasks: DashboardTaskOut[];
  total: number;
};
export type TeamWipOut = {
  in_progress: number;
  team: DashboardTeamOut;
  wip_limit: number | null;
};
export type MyWorkOut = {
  due_days: DueDayOut[];
  due_soon: DashboardTaskListOut;
  in_progress: DashboardTaskListOut;
  overdue: DashboardTaskListOut;
  up_next: DashboardTaskListOut;
  wip: TeamWipOut[];
};
export type UnassignedLoadOut = {
  in_progress: number;
  open: number;
  overdue: number;
  team: DashboardTeamOut;
};
export type MemberLoadOut = {
  in_progress: number;
  is_active: boolean;
  open: number;
  overdue: number;
  team: DashboardTeamOut;
  user: DashboardAssigneeOut;
  wip_limit: number | null;
};
export type OwnedTeamsOut = {
  overdue: DashboardTaskListOut;
  pressing: DashboardTaskListOut;
  teams: DashboardTeamOut[];
  unassigned: UnassignedLoadOut[];
  workload: MemberLoadOut[];
};
export type DashboardGetResponse = {
  mine: MyWorkOut;
  ok?: true;
  owned: OwnedTeamsOut | null;
};
export type ProjectOut = {
  id: string;
  key: string;
  name: string;
  team_id: string;
};
export type ProjectsCreateResponse = {
  ok?: true;
  project: ProjectOut;
};
export type ProjectsCreateRequest = {
  key: string;
  name: string;
  team_id: string;
};
export type ProjectsDeleteResponse = {
  ok?: true;
};
export type ProjectsDeleteRequest = {
  key: string;
  team_id: string;
};
export type ProjectsGetResponse = {
  ok?: true;
  project: ProjectOut;
};
export type ProjectsListResponse = {
  has_more: boolean;
  ok?: true;
  projects: ProjectOut[];
};
export type ProjectSort = "key" | "name";
export type SortDirection = "asc" | "desc";
export type ProjectsRenameResponse = {
  ok?: true;
  project: ProjectOut;
};
export type ProjectsRenameRequest = {
  key: string;
  name: string;
  team_id: string;
};
export type TagColor =
  | "gray"
  | "red"
  | "orange"
  | "amber"
  | "green"
  | "teal"
  | "blue"
  | "indigo"
  | "purple"
  | "pink";
export type TagOut = {
  color: TagColor;
  id: string;
  is_active: boolean;
  name: string;
  team_id: string;
};
export type TagsCreateResponse = {
  ok?: true;
  tag: TagOut;
};
export type TagsCreateRequest = {
  color: TagColor;
  name: string;
  team_id: string;
};
export type TagsDeleteResponse = {
  ok?: true;
};
export type TagsDeleteRequest = {
  tag_id: string;
};
export type TagListItemOut = {
  color: TagColor;
  id: string;
  is_active: boolean;
  name: string;
  task_count: number;
  team_id: string;
};
export type TagsListResponse = {
  has_more: boolean;
  ok?: true;
  tags: TagListItemOut[];
};
export type ActiveFilter = "all" | "active" | "inactive";
export type TagSort = "name" | "active";
export type TagsUpdateResponse = {
  ok?: true;
  tag: TagOut;
};
export type TagsUpdateRequest = {
  color?: TagColor | null;
  is_active?: boolean | null;
  name?: string | null;
  tag_id: string;
};
export type BoardColumnOut = {
  /** Done or cancelled tasks that have left the board (by age). */
  older: number;
  status: TaskStatus;
  /** Tasks in the column, including those past its limit. */
  total: number;
};
export type BoardAssigneeOut = {
  id: string;
  name: string;
};
export type TaskTagOut = {
  color: TagColor;
  id: string;
  is_active: boolean;
  name: string;
};
export type BoardCardOut = {
  assignee: BoardAssigneeOut | null;
  due_date: string | null;
  /** When it was done or cancelled. */
  finished_at: string | null;
  id: string;
  key: string;
  number: number;
  /** 0 at the top; null when done or cancelled. */
  position: number | null;
  priority: Priority;
  status: TaskStatus;
  tags: TaskTagOut[];
  title: string;
};
export type TasksBoardResponse = {
  columns: BoardColumnOut[];
  finished_shown_days: number;
  ok?: true;
  tasks: BoardCardOut[];
};
export type TaskOut = {
  assignee_id: string | null;
  description: string;
  due_date: string | null;
  id: string;
  key: string;
  number: number;
  priority: Priority;
  project_id: string;
  reporter_id: string;
  status: TaskStatus;
  title: string;
  version: number;
};
export type TasksCreateResponse = {
  ok?: true;
  task: TaskOut;
};
export type TasksCreateRequest = {
  assignee_id?: string | null;
  description?: string;
  due_date?: string | null;
  priority?: Priority;
  project_id: string;
  title: string;
};
export type TasksDeleteResponse = {
  ok?: true;
};
export type TasksDeleteRequest = {
  task_id: string;
};
export type AssigneeOut = {
  id: string;
  name: string;
};
export type TaskDetailOut = {
  assignee: AssigneeOut | null;
  description: string;
  due_date: string | null;
  id: string;
  key: string;
  number: number;
  priority: Priority;
  project_id: string;
  reporter_id: string;
  status: TaskStatus;
  tags: TaskTagOut[];
  title: string;
  version: number;
};
export type TasksGetResponse = {
  ok?: true;
  task: TaskDetailOut;
};
export type TasksGetByKeyResponse = {
  ok?: true;
  task: TaskDetailOut;
};
export type TaskListItemOut = {
  assignee: AssigneeOut | null;
  deleted_at: string | null;
  description: string;
  due_date: string | null;
  id: string;
  key: string;
  number: number;
  priority: Priority;
  project_id: string;
  reporter_id: string;
  status: TaskStatus;
  tags: TaskTagOut[];
  title: string;
};
export type TasksListResponse = {
  has_more: boolean;
  ok?: true;
  tasks: TaskListItemOut[];
};
export type TaskSort =
  "key" | "title" | "assignee" | "status" | "priority" | "due_date";
export type TaskOut2 = {
  assignee_id: string | null;
  description: string;
  due_date: string | null;
  id: string;
  key: string;
  number: number;
  /** 0 at the top; null when done or cancelled. */
  position: number | null;
  priority: Priority;
  project_id: string;
  reporter_id: string;
  status: TaskStatus;
  title: string;
  version: number;
};
export type TasksMoveResponse = {
  ok?: true;
  task: TaskOut2;
};
export type TasksMoveRequest = {
  /** Where in the column, 0 at the top. */
  position: number;
  status: TaskStatus;
  task_id: string;
};
export type TaskOut3 = {
  assignee_id: string | null;
  description: string;
  due_date: string | null;
  id: string;
  key: string;
  number: number;
  priority: Priority;
  project_id: string;
  reporter_id: string;
  status: TaskStatus;
  /** Sorted, so equal sets compare equal. */
  tag_ids: string[];
  title: string;
  version: number;
};
export type TasksSetTagsResponse = {
  ok?: true;
  task: TaskOut3;
};
export type TasksSetTagsRequest = {
  tag_ids: string[];
  task_id: string;
};
export type TaskOut4 = {
  assignee_id: string | null;
  description: string;
  due_date: string | null;
  id: string;
  key: string;
  number: number;
  priority: Priority;
  project_id: string;
  reporter_id: string;
  status: TaskStatus;
  title: string;
  version: number;
};
export type TasksUpdateResponse = {
  ok?: true;
  task: TaskOut4;
};
export type TasksUpdateRequest = {
  assignee_id?: string | null;
  description?: string | null;
  due_date?: string | null;
  priority?: Priority | null;
  status?: TaskStatus | null;
  task_id: string;
  title?: string | null;
  /** The version of the task the edit is based on. */
  version: number;
};
export type Role = "owner" | "contributor" | "viewer";
export type MemberOut = {
  email: string;
  full_name: string;
  role: Role;
  user_id: string;
  wip_limit: number | null;
};
export type TeamsAddMemberResponse = {
  member: MemberOut;
  ok?: true;
};
export type TeamsAddMemberRequest = {
  role: Role;
  team_id: string;
  user_id: string;
};
export type TeamsChangeMemberRoleResponse = {
  member: MemberOut;
  ok?: true;
  unassigned_tasks: number;
};
export type TeamsChangeMemberRoleRequest = {
  role: Role;
  team_id: string;
  user_id: string;
};
export type TeamOut = {
  id: string;
  name: string;
  role: Role;
  slug: string;
};
export type TeamsCreateResponse = {
  ok?: true;
  team: TeamOut;
};
export type TeamsCreateRequest = {
  name: string;
  slug: string;
};
export type TeamInfo = {
  id: string;
  name: string;
  slug: string;
};
export type TeamsInfoResponse = {
  ok?: true;
  team: TeamInfo;
};
export type TeamsListResponse = {
  ok?: true;
  response_metadata: ResponseMetadata;
  teams: TeamOut[];
};
export type CandidateOut = {
  email: string;
  full_name: string;
  user_id: string;
};
export type TeamsListCandidatesResponse = {
  candidates: CandidateOut[];
  has_more: boolean;
  ok?: true;
};
export type TeamMemberOut = {
  email: string;
  full_name: string;
  open_tasks: number;
  role: Role;
  user_id: string;
  wip_limit: number | null;
};
export type TeamsListMembersResponse = {
  members: TeamMemberOut[];
  ok?: true;
};
export type TeamsRemoveMemberResponse = {
  ok?: true;
  unassigned_tasks: number;
};
export type TeamsRemoveMemberRequest = {
  team_id: string;
  user_id: string;
};
export type TeamsSetMemberWipLimitResponse = {
  member: MemberOut;
  ok?: true;
};
export type TeamsSetMemberWipLimitRequest = {
  team_id: string;
  user_id: string;
  /** The most tasks the member may have in progress at once; null for no limit. */
  wip_limit: number | null;
};
export type UsersCreateResponse = {
  ok?: true;
  user: UserOut;
};
export type UsersCreateRequest = {
  full_name: string;
};
export type PersonTeamOut = {
  name: string;
  role: Role;
  slug: string;
  team_id: string;
};
export type PersonOut = {
  email: string;
  full_name: string;
  teams: PersonTeamOut[];
  user_id: string;
};
export type UsersListResponse = {
  has_more: boolean;
  ok?: true;
  people: PersonOut[];
  people_count: number;
  people_limit: number;
};
export type WorkspaceOut = {
  id: string;
  name: string;
};
export type UsersMeResponse = {
  ok?: true;
  user: UserOut;
  workspace: WorkspaceOut;
};
export type WebhooksDeleteResponse = {
  ok?: true;
};
export type WebhooksDeleteRequest = {
  webhook_id: string;
};
export type DeliveryStatus = "pending" | "in_flight" | "succeeded" | "failed";
export type DeliveryOut = {
  attempts: number;
  created_at: string;
  event: string;
  id: string;
  last_error: string | null;
  next_attempt_at: string;
  status: DeliveryStatus;
  updated_at: string;
};
export type WebhooksDeliveriesResponse = {
  deliveries: DeliveryOut[];
  ok?: true;
  response_metadata: ResponseMetadata;
};
export type WebhooksEnableResponse = {
  ok?: true;
};
export type WebhooksEnableRequest = {
  webhook_id: string;
};
export type WebhookEvent =
  | "task.created"
  | "task.updated"
  | "task.deleted"
  | "tag.deleted"
  | "comment.created";
export type WebhookListItemOut = {
  consecutive_failures: number;
  created_at: string;
  disabled_at: string | null;
  disabled_reason: string | null;
  events: WebhookEvent[];
  id: string;
  is_active: boolean;
  url: string;
};
export type WebhooksListResponse = {
  has_more: boolean;
  ok?: true;
  webhooks: WebhookListItemOut[];
};
export type WebhookOut = {
  created_at: string;
  disabled_at: string | null;
  disabled_reason: string | null;
  events: WebhookEvent[];
  id: string;
  is_active: boolean;
  team_id: string;
  url: string;
};
export type WebhooksRegisterResponse = {
  ok?: true;
  secret: string;
  webhook: WebhookOut;
};
export type WebhooksRegisterRequest = {
  events: WebhookEvent[];
  team_id: string;
  url: string;
};
export type LivenessResponse = {
  ok?: true;
};
export type ReadinessResponse = {
  ok?: true;
};
export const {
  useApiTestQuery,
  useAuditListQuery,
  useAuthLoginMutation,
  useAuthLogoutMutation,
  useAuthRefreshMutation,
  useAuthRegisterMutation,
  useCommentsAddMutation,
  useCommentsDeleteMutation,
  useCommentsListQuery,
  useDashboardGetQuery,
  useProjectsCreateMutation,
  useProjectsDeleteMutation,
  useProjectsGetQuery,
  useProjectsListQuery,
  useProjectsRenameMutation,
  useTagsCreateMutation,
  useTagsDeleteMutation,
  useTagsListQuery,
  useTagsUpdateMutation,
  useTasksBoardQuery,
  useTasksCreateMutation,
  useTasksDeleteMutation,
  useTasksGetQuery,
  useTasksGetByKeyQuery,
  useTasksListQuery,
  useTasksMoveMutation,
  useTasksSetTagsMutation,
  useTasksUpdateMutation,
  useTeamsAddMemberMutation,
  useTeamsChangeMemberRoleMutation,
  useTeamsCreateMutation,
  useTeamsInfoQuery,
  useTeamsListQuery,
  useTeamsListCandidatesQuery,
  useTeamsListMembersQuery,
  useTeamsRemoveMemberMutation,
  useTeamsSetMemberWipLimitMutation,
  useUsersCreateMutation,
  useUsersListQuery,
  useUsersMeQuery,
  useWebhooksDeleteMutation,
  useWebhooksDeliveriesQuery,
  useWebhooksEnableMutation,
  useWebhooksListQuery,
  useWebhooksRegisterMutation,
  useHealthzQuery,
  useReadyzQuery,
} = injectedRtkApi;
