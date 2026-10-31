import { isRouteErrorResponse, useRouteError } from 'react-router'

/** Route-level `errorElement`: renders router errors and thrown exceptions. */
export function ErrorBoundary() {
  const error = useRouteError()
  const message = isRouteErrorResponse(error)
    ? `${error.status} ${error.statusText}`
    : error instanceof Error
      ? error.message
      : 'Unknown error'

  return (
    <div role="alert" className="mx-auto max-w-xl space-y-2 p-6">
      <h1 className="text-2xl font-semibold">Something went wrong</h1>
      <p className="text-muted-foreground">{message}</p>
    </div>
  )
}
