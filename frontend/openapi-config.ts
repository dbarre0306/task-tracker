import type { ConfigFile } from '@rtk-query/codegen-openapi'

// Every RPC method is a POST, so codegen would make them all mutations. Read methods are
// marked as queries by operation id (tasksList, orgsInfo, tasksLookupByKey, ...).
const config: ConfigFile = {
  schemaFile: '../backend/openapi.json',
  apiFile: './src/api/baseApi.ts',
  apiImport: 'baseApi',
  outputFile: './src/api/generated.ts',
  exportName: 'generatedApi',
  hooks: true,
  endpointOverrides: [
    { pattern: /(List|Info|LookupByKey|Deliveries)$|^(usersMe|apiTest)$/, type: 'query' },
  ],
}

export default config
