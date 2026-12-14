import type { ReactNode } from 'react'
import { toast } from 'sonner'

interface Options {
  /** Runs when the toast goes away, so a mark left at the point of failure can go with it. */
  onDismiss?: () => void
}

/**
 * An error toast that stays until the user closes it: a refusal is easy to miss in the few
 * seconds a success toast lasts. The title says what failed, the description why.
 */
export function errorToast(title: string, description?: ReactNode, options: Options = {}) {
  return toast.error(title, {
    description,
    duration: Infinity,
    closeButton: true,
    onDismiss: options.onDismiss,
  })
}
