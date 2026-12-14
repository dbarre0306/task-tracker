import type { ReactNode } from 'react'
import { KeyStamp } from '@/components/KeyStamp'
import { Copyright } from './Copyright'
import { Brand } from './Sidebar'

interface Props {
  title: string
  description: string
  children: ReactNode
}

/** Sign in and register: the slate rail's colors on the left, the form on paper on the right. */
export function AuthLayout({ title, description, children }: Props) {
  return (
    <div className="grid min-h-screen bg-background lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <aside
        className={
          'hidden flex-col justify-between bg-sidebar p-10 text-sidebar-foreground lg:flex'
        }
      >
        <Brand />
        <div aria-hidden className="space-y-3">
          <div className="flex gap-3">
            <KeyStamp projectKey="WEB" size="xl" />
            <KeyStamp projectKey="OPS" size="xl" />
          </div>
          <div className="flex gap-3 pl-14">
            <KeyStamp projectKey="DOCS" size="xl" />
            <KeyStamp projectKey="HR" size="xl" />
          </div>
          <div className="flex gap-3 pl-6">
            <KeyStamp projectKey="IOS" size="xl" />
          </div>
        </div>
        <p
          className={
            'max-w-xs font-heading text-2xl leading-snug font-medium text-white ' +
            '[font-stretch:90%]'
          }
        >
          Projects, their tasks and who is on them, in one place.
        </p>
      </aside>
      <main className="flex items-center justify-center px-4 py-12 sm:px-8">
        <div className="w-full max-w-sm">
          <div className="mb-8 lg:hidden">
            <span className="inline-flex rounded-lg bg-sidebar px-3 py-2">
              <Brand />
            </span>
          </div>
          <h1 className="font-heading text-3xl font-semibold tracking-tight [font-stretch:92%]">
            {title}
          </h1>
          <p className="mt-1 mb-8 text-muted-foreground">{description}</p>
          {children}
          <Copyright className="mt-12" />
        </div>
      </main>
    </div>
  )
}
