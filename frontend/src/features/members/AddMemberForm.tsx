import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { useOrgsAddMemberMutation } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import { FormField } from '@/components/forms/FormField'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { addMemberSchema, ROLES, type AddMemberValues } from './schemas'

/** Owner-only form: add an existing user to the org by email, with the role they get. */
export function AddMemberForm({ orgId }: { orgId: string }) {
  const [addMember, { isLoading }] = useOrgsAddMemberMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors },
  } = useForm<AddMemberValues>({
    resolver: zodResolver(addMemberSchema),
    defaultValues: { email: '', role: 'member' },
  })

  const onSubmit = async (values: AddMemberValues) => {
    setFormError(null)
    try {
      const { member } = await addMember({
        orgsAddMemberRequest: { org_id: orgId, ...values },
      }).unwrap()
      reset()
      toast.success(`Added ${member.full_name}`)
    } catch (err) {
      const { status, code } = apiError(err)
      if (code === 'user_not_found') {
        setError('email', { message: 'No account exists for that email address' })
      } else if (code === 'already_member') {
        setError('email', { message: 'That person is already a member' })
      } else if (status === 429 || code === 'ratelimited') {
        setFormError('Too many attempts. Try again in a minute.')
      } else {
        setFormError('Something went wrong. Please try again.')
      }
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-wrap items-start gap-4">
      <div className="min-w-64 flex-1">
        <FormField
          id="member-email"
          label="Email"
          type="email"
          autoComplete="off"
          error={errors.email?.message}
          {...register('email')}
        />
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="member-role">Role</Label>
        <select
          id="member-role"
          className="h-8 rounded-lg border border-input bg-background px-2.5 text-sm"
          {...register('role')}
        >
          {ROLES.map((role) => (
            <option key={role} value={role}>
              {role}
            </option>
          ))}
        </select>
      </div>
      <Button type="submit" disabled={isLoading} className="mt-6">
        {isLoading ? 'Adding…' : 'Add member'}
      </Button>
      {formError && (
        <p role="alert" className="w-full text-sm text-destructive">
          {formError}
        </p>
      )}
    </form>
  )
}
