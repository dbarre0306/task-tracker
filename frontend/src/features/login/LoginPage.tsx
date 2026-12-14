import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, Navigate, useLocation, useNavigate } from 'react-router'
import { useAuthLoginMutation } from '@/api/enhanced'
import { useAppDispatch, useAppSelector } from '@/app/store'
import { FormField } from '@/components/forms/FormField'
import { PasswordField } from '@/components/forms/PasswordField'
import { Button } from '@/components/ui/button'
import { AuthLayout } from '@/components/layout/AuthLayout'
import { selectAuthStatus, setSession } from '@/auth/authSlice'
import { apiError } from '@/api/errors'
import { loginSchema, type LoginValues } from './schemas'

export function LoginPage() {
  const status = useAppSelector(selectAuthStatus)
  const dispatch = useAppDispatch()
  const navigate = useNavigate()
  const location = useLocation()
  const [login, { isLoading }] = useAuthLoginMutation()
  const [formError, setFormError] = useState<string | null>(null)
  // Set by the register page: the address the server made from the visitor's name and workspace.
  const registeredEmail = (location.state as { registeredEmail?: string } | null)?.registeredEmail
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: registeredEmail ?? '' },
  })

  // Same target for the post-login navigate and the already-authenticated redirect, so the
  // redirect triggered by setSession can't win the race and drop `from`.
  const from = (
    location.state as {
      from?: { pathname: string; search?: string; hash?: string } | string
    } | null
  )?.from
  const target =
    (typeof from === 'string'
      ? from
      : from
        ? `${from.pathname}${from.search ?? ''}${from.hash ?? ''}`
        : undefined) ?? '/'

  if (status === 'authenticated') return <Navigate to={target} replace />

  const onSubmit = async (values: LoginValues) => {
    setFormError(null)
    try {
      const res = await login({ authLoginRequest: values }).unwrap()
      dispatch(setSession({ accessToken: res.access_token, user: res.user }))
      void navigate(target, { replace: true })
    } catch (err) {
      const { status: httpStatus, code } = apiError(err)
      if (httpStatus === 429 || code === 'ratelimited') {
        setFormError('Too many attempts. Try again in a minute.')
      } else if (code === 'invalid_credentials') {
        setFormError('Invalid email or password.')
      } else {
        setFormError('Something went wrong. Please try again.')
      }
    }
  }

  return (
    <AuthLayout title="Sign in" description="Welcome back to Task Tracker.">
      <form onSubmit={handleSubmit(onSubmit)} noValidate className="flex flex-col gap-5">
        {registeredEmail && (
          <div role="status" className="rounded-md border bg-muted/50 p-3 text-sm">
            <p>
              Your workspace is ready. Sign in as{' '}
              <span className="font-medium break-all">{registeredEmail}</span>.
            </p>
            <p className="mt-1 text-muted-foreground">
              Your colleagues sign in with the same password, so you can try the app as a
              contributor or a viewer. Their emails are on each team&apos;s Members page.
            </p>
          </div>
        )}
        {formError && (
          <p role="alert" className="text-sm text-destructive">
            {formError}
          </p>
        )}
        <FormField
          id="email"
          label="Email"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register('email')}
        />
        <PasswordField
          id="password"
          label="Password"
          autoComplete="current-password"
          error={errors.password?.message}
          {...register('password')}
        />
        <Button type="submit" size="lg" className="mt-1" disabled={isLoading}>
          {isLoading ? 'Signing in…' : 'Sign in'}
        </Button>
        <p className="text-center text-sm text-muted-foreground">
          No account?{' '}
          <Link to="/register" className="font-medium text-foreground underline underline-offset-4">
            Register
          </Link>
        </p>
      </form>
    </AuthLayout>
  )
}
