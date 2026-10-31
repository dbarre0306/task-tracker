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
export type LivenessResponse = {
  ok?: true;
};
export type ReadinessResponse = {
  ok?: true;
};
export const { useApiTestQuery, useHealthzQuery, useReadyzQuery } =
  injectedRtkApi;
