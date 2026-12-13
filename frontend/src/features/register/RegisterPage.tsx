import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm, useWatch } from 'react-hook-form'
import { Link, Navigate, useNavigate } from 'react-router'
import { useAuthRegisterMutation } from '@/api/enhanced'
import { useAppSelector } from '@/app/store'
import { FormField } from '@/components/forms/FormField'
import { Button } from '@/components/ui/button'
import { AuthLayout } from '@/components/layout/AuthLayout'
import { selectAuthStatus } from '@/auth/authSlice'
import { apiError } from '@/api/errors'
import { previewEmail, registerSchema, type RegisterValues } from './schemas'

export function RegisterPage() {
  const status = useAppSelector(selectAuthStatus)
  const navigate = useNavigate()
  const [registerUser, { isLoading }] = useAuthRegisterMutation()
  const [formError, setFormError] = useState<string | null>(null)
  const {
    register,
    handleSubmit,
    setError,
    control,
    formState: { errors },
  } = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) })
  const [fullName, workspaceName] = useWatch({ control, name: ['full_name', 'workspace_name'] })
  const email = previewEmail(fullName ?? '', workspaceName ?? '')

  if (status === 'authenticated') return <Navigate to="/" replace />

  const onSubmit = async (values: RegisterValues) => {
    setFormError(null)
    try {
      const { user } = await registerUser({ authRegisterRequest: values }).unwrap()
      // The login page shows the address the server made and fills it in.
      void navigate('/login', { state: { registeredEmail: user.email } })
    } catch (err) {
      const { status: httpStatus, code } = apiError(err)
      if (code === 'workspace_taken') {
        setError('workspace_name', { message: 'That workspace name is taken' })
      } else if (code === 'workspace_name_invalid') {
        setError('workspace_name', { message: 'Use at least three letters or digits' })
      } else if (httpStatus === 429 || code === 'ratelimited') {
        setFormError('Too many attempts. Try again in a minute.')
      } else {
        setFormError('Something went wrong. Please try again.')
      }
    }
  }

  return (
    <AuthLayout
      title="Create your workspace"
      description={
        'Your own copy of two sample organizations, with colleagues and tasks to try things on.'
      }
    >
      <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-5">
        {formError && (
          <p role="alert" className="text-sm text-destructive">
            {formError}
          </p>
        )}
        <FormField
          id="full_name"
          label="Full name"
          autoComplete="name"
          error={errors.full_name?.message}
          {...register('full_name')}
        />
        <FormField
          id="workspace_name"
          label="Workspace"
          autoComplete="off"
          placeholder="Blue Harbor"
          error={errors.workspace_name?.message}
          hint={
            email
              ? `You'll sign in as ${email}`
              : 'Your sign-in email is made from your name and the workspace.'
          }
          {...register('workspace_name')}
        />
        <FormField
          id="password"
          label="Password"
          type="password"
          autoComplete="new-password"
          error={errors.password?.message}
          {...register('password')}
        />
        <Button type="submit" size="lg" className="mt-1" disabled={isLoading}>
          {isLoading ? 'Creating your workspace…' : 'Create workspace'}
        </Button>
        <p className="text-center text-sm text-muted-foreground">
          Already registered?{' '}
          <Link to="/login" className="font-medium text-foreground underline underline-offset-4">
            Log in
          </Link>
        </p>
      </form>
    </AuthLayout>
  )
}
