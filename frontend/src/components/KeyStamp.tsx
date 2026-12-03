import { cn } from '@/lib/utils'
import { tintFor } from './keyTint'

const SIZES = {
  sm: 'h-5 min-w-8 px-1.5 text-[0.7rem]',
  md: 'h-7 min-w-11 px-2 text-sm',
  lg: 'h-11 min-w-16 px-3 text-xl',
  xl: 'h-16 min-w-24 rounded-lg px-4 text-3xl',
}

interface Props {
  projectKey: string
  size?: keyof typeof SIZES
  className?: string
}

/** A project's key set as a small colored stamp, so a project is recognizable at a glance. */
export function KeyStamp({ projectKey, size = 'md', className }: Props) {
  return (
    <span
      className={cn(
        'inline-flex shrink-0 items-center justify-center rounded-md font-heading font-bold',
        'tracking-wide [font-stretch:80%]',
        SIZES[size],
        tintFor(projectKey),
        className,
      )}
    >
      {projectKey}
    </span>
  )
}
