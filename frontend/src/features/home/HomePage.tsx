import { CheckCircle2, XCircle } from 'lucide-react'
import { useApiTestQuery } from '@/api/enhanced'
import { Skeleton } from '@/components/ui/skeleton'

export function HomePage() {
  const { data, isLoading, isError } = useApiTestQuery({ apiTestRequest: { ping: 'pong' } })

  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold tracking-tight">Team Task Tracker</h1>
      {isLoading ? (
        <Skeleton className="h-6 w-40" />
      ) : isError || !data?.ok ? (
        <p role="alert" className="flex items-center gap-2 text-destructive">
          <XCircle className="size-5" /> API unreachable
        </p>
      ) : (
        <p role="status" className="flex items-center gap-2 text-green-600 dark:text-green-400">
          <CheckCircle2 className="size-5" /> API connected
        </p>
      )}
    </section>
  )
}
