import { Link } from 'react-router'
import { PageHeader } from '@/components/layout/PageHeader'
import { Button } from '@/components/ui/button'

export function NotFoundPage() {
  return (
    <section className="space-y-6">
      <PageHeader
        title="Page not found"
        description="Nothing lives at this address. It may have been deleted, or the link is wrong."
      />
      <Button variant="outline" render={<Link to="/" />}>
        Back home
      </Button>
    </section>
  )
}
