import { MenuIcon } from 'lucide-react'
import { type MouseEvent, useEffect, useState, useSyncExternalStore } from 'react'
import { Outlet } from 'react-router'
import { useAppDispatch } from '@/app/store'
import { Sheet, SheetContent, SheetTitle } from '@/components/ui/sheet'
import { Toaster } from '@/components/ui/sonner'
import { Breadcrumbs } from './Breadcrumbs'
import { Copyright } from './Copyright'
import { Sidebar } from './Sidebar'
import { useCurrentPlace } from './useCurrentPlace'
import { setCurrentTeamSlug } from '@/ui/uiSlice'

export function AppShell() {
  useRememberTeam()
  return (
    <div className="min-h-screen bg-background text-foreground lg:grid lg:grid-cols-[15rem_1fr]">
      {/* Mounted only on wide screens' layout; narrow screens open the same rail in a sheet. */}
      <aside className="sticky top-0 hidden h-screen lg:block">
        <WideSidebar />
      </aside>
      <div className="min-w-0">
        <header
          className={
            'sticky top-0 z-30 flex h-14 items-center gap-3 border-b bg-background/85 px-4 ' +
            'backdrop-blur sm:px-8'
          }
        >
          <MobileNav />
          <Breadcrumbs />
        </header>
        <main className="mx-auto max-w-7xl px-4 py-8 sm:px-8 sm:py-10">
          <Outlet />
        </main>
        <footer className="mx-auto max-w-7xl px-4 pb-8 sm:px-8">
          <Copyright />
        </footer>
      </div>
      <Toaster />
    </div>
  )
}

/** Remember the team the user is in (once known to be theirs), whichever page of it is open. */
function useRememberTeam() {
  const dispatch = useAppDispatch()
  const { team } = useCurrentPlace()
  useEffect(() => {
    if (team) dispatch(setCurrentTeamSlug(team.slug))
  }, [team, dispatch])
}

/**
 * The rail is rendered once: either in the aside (wide screens) or in the mobile sheet, so
 * its links and menus never appear twice on the page.
 */
function WideSidebar() {
  return useIsNarrow() ? null : <Sidebar />
}

/** Below Tailwind's `lg`, where the rail moves into a sheet. */
const NARROW = '(max-width: 63.99rem)'

function subscribeNarrow(onChange: () => void) {
  const list = window.matchMedia(NARROW)
  list.addEventListener('change', onChange)
  return () => list.removeEventListener('change', onChange)
}

function useIsNarrow(): boolean {
  return useSyncExternalStore(subscribeNarrow, () => window.matchMedia(NARROW).matches)
}

function MobileNav() {
  const [open, setOpen] = useState(false)
  const narrow = useIsNarrow()
  // Widening the window while the sheet is open would show the rail twice.
  if (open && !narrow) setOpen(false)
  // Following a link in the rail closes it.
  const closeOnLink = (e: MouseEvent) => {
    if ((e.target as HTMLElement).closest('a')) setOpen(false)
  }
  return (
    <Sheet open={open} onOpenChange={setOpen}>
      <button
        type="button"
        aria-label="Open navigation"
        className={
          'grid size-9 shrink-0 place-items-center rounded-md outline-none hover:bg-accent ' +
          'focus-visible:ring-3 focus-visible:ring-ring/50 lg:hidden'
        }
        onClick={() => setOpen(true)}
      >
        <MenuIcon aria-hidden className="size-5" />
      </button>
      <SheetContent
        side="left"
        className="w-72 bg-sidebar p-0 text-sidebar-foreground ring-0"
        onClick={closeOnLink}
      >
        <SheetTitle className="sr-only">Navigation</SheetTitle>
        <Sidebar />
      </SheetContent>
    </Sheet>
  )
}
