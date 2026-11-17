import type { ConfigFile } from '@rtk-query/codegen-openapi'

// GET methods are queries by verb. The remaining POST read methods would codegen as mutations,
// so they are marked as queries by operation id (tasksList, orgsInfo, tasksLookupByKey, ...).
const config: ConfigFile = {
  schemaFile: '../backend/openapi.json',
  apiFile: './src/api/baseApi.ts',
  apiImport: 'baseApi',
  outputFile: './src/api/generated.ts',
  exportName: 'generatedApi',
  hooks: true,
  endpointOverrides: [
    { pattern: /(List|Info|LookupByKey|Deliveries)$|^apiTest$/, type: 'query' },
  ],
}

export default config
