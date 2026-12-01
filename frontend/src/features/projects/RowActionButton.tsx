import type { LucideIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'

interface Props {
  icon: LucideIcon
  /** Short tooltip text naming the action, e.g. "Rename". */
  tooltip: string
  /** Accessible name; also names the project, e.g. "Rename Website". */
  label: string
  onClick: () => void
}

/** An icon-only action for a table row, explained by a tooltip on hover or keyboard focus. */
export function RowActionButton({ icon: Icon, tooltip, label, onClick }: Props) {
  return (
    <Tooltip>
      <TooltipTrigger
        render={
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label={label}
            onClick={onClick}
            className="cursor-pointer"
          >
            <Icon aria-hidden="true" />
          </Button>
        }
      />
      <TooltipContent>{tooltip}</TooltipContent>
    </Tooltip>
  )
}
