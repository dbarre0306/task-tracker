import { UserPlus } from 'lucide-react'
import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm, type UseFormRegisterReturn } from 'react-hook-form'
import { toast } from 'sonner'
import { useTeamsAddMemberMutation, useTeamsListCandidatesQuery } from '@/api/enhanced'
import { apiError } from '@/api/errors'
import type { CandidateOut } from '@/api/generated'
import { SearchBox } from '@/components/SearchBox'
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
import { Skeleton } from '@/components/ui/skeleton'
import { cn } from '@/lib/utils'
import { addMemberSchema, CANDIDATE_SEARCH_MAX, ROLES, type AddMemberValues } from './schemas'

interface DialogProps {
  teamId: string
  teamName: string
}

/** Owner-only dialog: pick someone of the workspace who is not in the team, and their role. */
export function AddMemberDialog({ teamId, teamName }: DialogProps) {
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
            Pick someone from your workspace to add to {teamName}.
          </DialogDescription>
        </DialogHeader>
        {/* Rendered inside the content so its form state resets each time the dialog opens. */}
        <AddMemberForm teamId={teamId} onDone={() => setOpen(false)} />
      </DialogContent>
    </Dialog>
  )
}

interface FormProps {
  teamId: string
  onDone: () => void
}

function AddMemberForm({ teamId, onDone }: FormProps) {
  const [search, setSearch] = useState('')
  const [addMember, { isLoading }] = useTeamsAddMemberMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<AddMemberValues>({
    resolver: zodResolver(addMemberSchema),
    defaultValues: { user_id: '', role: 'contributor' },
  })

  const onSubmit = async (values: AddMemberValues) => {
    setFormError(null)
    try {
      const { member } = await addMember({
        teamsAddMemberRequest: { team_id: teamId, ...values },
      }).unwrap()
      onDone()
      toast.success(`Added ${member.full_name}`)
    } catch (err) {
      setFormError(addMemberMessage(apiError(err)))
    }
  }

  const pickError = errors.user_id?.message
  return (
    <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-4">
      <fieldset
        className="flex min-w-0 flex-col gap-2"
        aria-describedby={pickError ? 'member-pick-error' : undefined}
      >
        <legend className="mb-2 text-sm font-medium">Person</legend>
        <SearchBox
          search={search}
          onSearch={setSearch}
          label="Search people"
          placeholder="Search by name or email"
          maxLength={CANDIDATE_SEARCH_MAX}
          className="w-full"
        />
        <CandidateList teamId={teamId} search={search} radio={register('user_id')} />
        {pickError && (
          <p id="member-pick-error" role="alert" className="text-sm text-destructive">
            {pickError}
          </p>
        )}
      </fieldset>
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

interface ListProps {
  teamId: string
  search: string
  /** react-hook-form's `register('user_id')`, spread onto each radio. */
  radio: UseFormRegisterReturn<'user_id'>
}

/** The workspace's people who are not in the team yet, matching the search, as radios. */
function CandidateList({ teamId, search, radio }: ListProps) {
  const { data, isLoading, isError } = useTeamsListCandidatesQuery({ teamId, search })

  if (isLoading) return <Skeleton className="h-24 w-full" />
  if (isError || !data) {
    return (
      <p role="alert" className="text-sm text-destructive">
        Could not load people.
      </p>
    )
  }
  if (data.candidates.length === 0) {
    return (
      <p className="py-3 text-sm text-muted-foreground">
        {search
          ? `No one outside this team matches “${search}”.`
          : 'Everyone in your workspace is already a member.'}
      </p>
    )
  }
  return (
    <>
      <div className="max-h-64 overflow-y-auto rounded-lg border p-1">
        {data.candidates.map((candidate) => (
          <CandidateOption key={candidate.user_id} candidate={candidate} radio={radio} />
        ))}
      </div>
      {data.has_more && (
        <p className="text-sm text-muted-foreground">
          Showing the first {data.candidates.length}. Search to find someone else.
        </p>
      )}
    </>
  )
}

function CandidateOption({
  candidate,
  radio,
}: {
  candidate: CandidateOut
  radio: UseFormRegisterReturn<'user_id'>
}) {
  return (
    <label
      className={cn(
        'flex cursor-pointer items-center gap-3 rounded-md px-2 py-1.5 text-sm',
        'hover:bg-muted has-checked:bg-muted',
      )}
    >
      <input type="radio" value={candidate.user_id} className="accent-primary" {...radio} />
      <span className="flex min-w-0 flex-col">
        <span className="truncate font-medium">{candidate.full_name}</span>
        <span className="truncate text-muted-foreground">{candidate.email}</span>
      </span>
    </label>
  )
}

function addMemberMessage({ status, code }: { status?: number; code?: string }): string {
  if (code === 'already_member') return 'That person is already a member.'
  if (code === 'user_not_found') return 'That person can no longer be added.'
  if (status === 429 || code === 'ratelimited') return 'Too many attempts. Try again in a minute.'
  return 'Something went wrong. Please try again.'
}
