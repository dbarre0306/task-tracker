import type { ComponentProps, ReactNode } from 'react'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { cn } from '@/lib/utils'

interface FormFieldProps extends Omit<ComponentProps<typeof Input>, 'id'> {
  id: string
  label: string
  error?: string
  /** Help shown under the field while it has no error. */
  hint?: string
  /** A small control drawn inside the input's right edge (e.g. a show-password toggle). */
  endAdornment?: ReactNode
}

/** Labelled input with an accessible inline error; spread react-hook-form's `register(...)` onto it. */
export function FormField({
  id,
  label,
  error,
  hint,
  endAdornment,
  className,
  ...inputProps
}: FormFieldProps) {
  const described = error ? `${id}-error` : hint ? `${id}-hint` : undefined
  const input = (
    <Input
      id={id}
      aria-invalid={!!error}
      aria-describedby={described}
      className={cn(endAdornment ? 'pr-10' : undefined, className)}
      {...inputProps}
    />
  )
  return (
    <div className="flex flex-col gap-2">
      <Label htmlFor={id}>{label}</Label>
      {endAdornment ? (
        <div className="relative">
          {input}
          <div className="absolute inset-y-0 right-0.5 flex items-center">{endAdornment}</div>
        </div>
      ) : (
        input
      )}
      {error ? (
        <p id={`${id}-error`} role="alert" className="text-sm text-destructive">
          {error}
        </p>
      ) : (
        hint && (
          <p id={`${id}-hint`} className="text-sm text-muted-foreground">
            {hint}
          </p>
        )
      )}
    </div>
  )
}
