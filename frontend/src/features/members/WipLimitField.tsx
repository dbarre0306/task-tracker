import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Input } from '@/components/ui/input'
import { wipLimitFromText, wipLimitSchema, wipLimitToText, type WipLimitValues } from './schemas'

interface Props {
  memberName: string
  wipLimit: number | null
  /** Saves the new limit (null for none); resolves false when the server refused it. */
  onSave: (wipLimit: number | null) => Promise<boolean>
}

/**
 * A member's WIP limit, edited in place: saved on Enter or when the field loses focus, put back
 * on Escape. Empty means no limit.
 */
export function WipLimitField({ memberName, wipLimit, onSave }: Props) {
  const { register, handleSubmit, reset, formState } = useForm<WipLimitValues>({
    resolver: zodResolver(wipLimitSchema),
    values: { wipLimit: wipLimitToText(wipLimit) },
  })
  const error = formState.errors.wipLimit?.message
  const errorId = `wip-limit-error-${memberName.replace(/\W+/g, '-')}`

  const save = async ({ wipLimit: text }: WipLimitValues) => {
    const next = wipLimitFromText(text)
    if (next === wipLimit) return
    if (!(await onSave(next))) reset({ wipLimit: wipLimitToText(wipLimit) })
  }
  const field = register('wipLimit', { onBlur: () => void handleSubmit(save)() })

  return (
    <form onSubmit={(e) => void handleSubmit(save)(e)} noValidate className="space-y-1">
      <Input
        {...field}
        inputMode="numeric"
        placeholder="No limit"
        aria-label={`WIP limit for ${memberName}`}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? errorId : undefined}
        onKeyDown={(e) => {
          if (e.key === 'Escape') reset({ wipLimit: wipLimitToText(wipLimit) })
        }}
        className="h-8 w-24"
      />
      {error && (
        <p id={errorId} className="max-w-48 text-xs text-destructive">
          {error}
        </p>
      )}
    </form>
  )
}
