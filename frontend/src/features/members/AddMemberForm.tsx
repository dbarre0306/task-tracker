import { UserPlus } from 'lucide-react'
import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { toast } from 'sonner'
import { useOrgsAddMemberMutation } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import { FormField } from '@/components/forms/FormField'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Label } from '@/components/ui/label'
import { addMemberSchema, ROLES, type AddMemberValues } from './schemas'

interface DialogProps {
  orgId: string
  orgName: string
}

/** Owner-only dialog: add an existing user to the org by email, with the role they get. */
export function AddMemberDialog({ orgId, orgName }: DialogProps) {
  const [open, setOpen] = useState(false)
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <Button size="lg" onClick={() => setOpen(true)}>
        <UserPlus aria-hidden />
        Add member
      </Button>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add member</DialogTitle>
          <DialogDescription>
            Add an existing user to {orgName} by the email address of their account.
          </DialogDescription>
        </DialogHeader>
        {/* Rendered inside the content so its form state resets each time the dialog opens. */}
        <AddMemberForm orgId={orgId} onDone={() => setOpen(false)} />
      </DialogContent>
    </Dialog>
  )
}

interface FormProps {
  orgId: string
  onDone: () => void
}

function AddMemberForm({ orgId, onDone }: FormProps) {
  const [addMember, { isLoading }] = useOrgsAddMemberMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<AddMemberValues>({
    resolver: zodResolver(addMemberSchema),
    defaultValues: { email: '', role: 'contributor' },
  })

  const onSubmit = async (values: AddMemberValues) => {
    setFormError(null)
    try {
      const { member } = await addMember({
        orgsAddMemberRequest: { org_id: orgId, ...values },
      }).unwrap()
      onDone()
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
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-4">
      <div>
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
      {formError && (
        <p role="alert" className="text-sm text-destructive">
          {formError}
        </p>
      )}
      <DialogFooter>
        <Button type="button" variant="outline" onClick={onDone}>
          Cancel
        </Button>
        <Button type="submit" disabled={isLoading}>
          {isLoading ? 'Adding…' : 'Add'}
        </Button>
      </DialogFooter>
    </form>
  )
}
