import { Outlet } from 'react-router'
import { Toaster } from '@/components/ui/sonner'
import { ThemeToggle } from './ThemeToggle'

export function AppShell() {
  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="flex h-14 items-center justify-between border-b px-6">
        <span className="font-semibold">Task Tracker</span>
        <ThemeToggle />
      </header>
      <main className="mx-auto max-w-5xl p-6">
        <Outlet />
      </main>
      <Toaster />
    </div>
  )
}
