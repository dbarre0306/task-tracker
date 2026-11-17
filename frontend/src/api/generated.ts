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
    usersMe: build.query<UsersMeApiResponse, UsersMeApiArg>({
      query: (queryArg) => ({
        url: `/api/users.me`,
        method: "POST",
        body: queryArg.usersMeRequest,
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
export type UsersMeApiResponse =
  /** status 200 Successful Response */ UsersMeResponse;
export type UsersMeApiArg = {
  usersMeRequest: UsersMeRequest;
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
  email: string;
  full_name: string;
  password: string;
};
export type MembershipOut = {};
export type UsersMeResponse = {
  memberships: MembershipOut[];
  ok?: true;
  user: UserOut;
};
export type UsersMeRequest = {};
export type LivenessResponse = {
  ok?: true;
};
export type ReadinessResponse = {
  ok?: true;
};
export const {
  useApiTestQuery,
  useAuthLoginMutation,
  useAuthLogoutMutation,
  useAuthRefreshMutation,
  useAuthRegisterMutation,
  useUsersMeQuery,
  useHealthzQuery,
  useReadyzQuery,
} = injectedRtkApi;
