import { Moon, Sun } from 'lucide-react'
import { useTheme } from 'next-themes'

export function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme()
  return (
    <button
      type="button"
      aria-label="Toggle theme"
      className={
        'grid size-9 shrink-0 place-items-center rounded-md text-sidebar-foreground outline-none ' +
        'transition-colors hover:bg-sidebar-accent hover:text-white focus-visible:ring-2 ' +
        'focus-visible:ring-sidebar-ring'
      }
      onClick={() => setTheme(resolvedTheme === 'dark' ? 'light' : 'dark')}
    >
      <Sun className="size-4 dark:hidden" />
      <Moon className="hidden size-4 dark:block" />
    </button>
  )
}
